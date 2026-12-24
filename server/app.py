import logging
import os
import secrets
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, Form, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from . import auth
from .models import (
    CategoryIn, DrinkIn, Login, OrderIn, OrderKey, PaymentIn, ShopIn, SoldOutIn, StatusIn, ToppingIn,
)
from .rules import BANGKOK, RuleError, closed_reason, price_lines, promptpay_payload, sales_report
from .store import SLIP_OPEN, CodeTaken, MemoryStore, PostgresStore, StoreError

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
log = logging.getLogger("rainbow")

ON_VERCEL = bool(os.getenv("VERCEL"))
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # ตัด I O 0 1 ที่อ่านสับสน
MAX_IMAGE_BYTES = 1024 * 1024  # หน้าเว็บย่อรูปก่อนส่งแล้ว
MAX_WAITING_PER_PHONE = 3
MAX_REPORT_DAYS = 31
ALLOWED_FROM = {
    "making": ["pending"],
    "ready": ["making"],
    "done": ["ready"],
    "cancelled": ["pending", "making", "ready"],
}


@lru_cache
def get_store():
    url = os.getenv("DATABASE_URL")
    if url:
        return PostgresStore(url)
    if ON_VERCEL:
        raise HTTPException(503, "ยังไม่ได้ตั้ง DATABASE_URL บนเซิร์ฟเวอร์")
    log.warning("ไม่มี DATABASE_URL ใช้ข้อมูลชั่วคราวในหน่วยความจำ")
    return MemoryStore()


def get_now() -> datetime:
    return datetime.now(BANGKOK)


Store = Annotated[MemoryStore | PostgresStore, Depends(get_store)]
Now = Annotated[datetime, Depends(get_now)]

app = FastAPI(title="Rainbow Drink API", docs_url="/api/docs", openapi_url="/api/openapi.json")


def invalid_message(error) -> str:
    first = error.errors()[0]
    if first["type"] == "value_error":
        return first["msg"].removeprefix("Value error, ")
    return "ข้อมูลไม่ครบหรือไม่ถูกต้อง ตรวจแล้วลองอีกครั้ง"


@app.exception_handler(RequestValidationError)
def invalid_input(_: Request, error: RequestValidationError):
    return JSONResponse({"detail": invalid_message(error)}, 422)


@app.exception_handler(RuleError)
def rule_broken(_: Request, error: RuleError):
    return JSONResponse({"detail": str(error)}, 409)


@app.exception_handler(StoreError)
def database_failed(_: Request, error: StoreError):
    log.error("database error: %s", error)
    return JSONResponse({"detail": "เชื่อมต่อฐานข้อมูลไม่ได้ ลองใหม่อีกครั้ง"}, 502)


def image_type(content: bytes) -> str | None:
    """ดูจากเนื้อไฟล์จริง ไม่เชื่อชนิดที่เบราว์เซอร์แจ้งมา"""
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_upload(file: UploadFile) -> tuple[bytes, str]:
    content = file.file.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "รูปใหญ่เกิน 1 MB ย่อขนาดแล้วลองใหม่")
    mime = image_type(content)
    if mime is None:
        raise HTTPException(415, "ใช้ได้เฉพาะรูป JPG, PNG หรือ WebP")
    return content, mime


# ---------- ลูกค้า ----------

@app.get("/api/shop")
def read_shop(store: Store, now: Now):
    shop = store.get_shop()
    reason = closed_reason(shop, now)
    shop["promptpay"] = bool(shop["promptpay"])  # เลขจริงอยู่ใน QR ของออเดอร์เท่านั้น
    return {
        "shop": shop,
        "closed_reason": reason,
        "categories": store.list_items("categories"),
        "drinks": [d for d in store.list_items("drinks") if d["active"]],
        "toppings": [t for t in store.list_items("toppings") if t["active"]],
    }


def public_order(store, order: dict) -> dict:
    fields = (
        "code", "queue_no", "order_day", "customer_name", "note", "items", "total",
        "payment", "payment_status", "status", "created_at",
    )
    result = {f: order[f] for f in fields} | {"ahead": 0, "promptpay_payload": None}
    live = order["status"] in ("pending", "making")
    if live:
        same_day = store.orders_between(order["order_day"], order["order_day"])
        result["ahead"] = sum(
            o["status"] in ("pending", "making") and o["queue_no"] < order["queue_no"] for o in same_day
        )
    owes = order["payment"] == "promptpay" and order["payment_status"] in ("unpaid", "rejected")
    if owes and order["status"] not in ("done", "cancelled"):
        target = store.get_shop()["promptpay"]
        result["promptpay_payload"] = promptpay_payload(target, order["total"]) if target else None
    return result


@app.post("/api/orders", status_code=201)
def create_order(body: OrderIn, store: Store, now: Now):
    # เน็ตหลุดแล้วกดซ้ำ ต้องได้ออเดอร์เดิม แม้ร้านเพิ่งปิดหรือเมนูเพิ่งหมด
    repeated = store.find_request(body.request_id)
    if repeated:
        return public_order(store, repeated)

    shop = store.get_shop()
    reason = closed_reason(shop, now)
    if reason:
        raise HTTPException(409, f"ยังสั่งไม่ได้ {reason}")
    if body.payment == "promptpay" and not shop["promptpay"]:
        raise HTTPException(409, "ร้านยังไม่เปิดรับพร้อมเพย์ เลือกจ่ายที่ร้านแทน")

    lines = [line.model_dump() for line in body.lines]
    items, total = price_lines(lines, store.list_items("drinks"), store.list_items("toppings"))
    if total != body.expected_total:
        raise HTTPException(409, f"ราคาเพิ่งเปลี่ยน ยอดใหม่คือ {total:,} บาท ตรวจตะกร้าแล้วกดสั่งอีกครั้ง")

    today = now.astimezone(BANGKOK).date()
    waiting = [o for o in store.orders_between(today, today) if o["phone"] == body.phone and o["status"] == "pending"]
    if len(waiting) >= MAX_WAITING_PER_PHONE:
        raise HTTPException(429, "เบอร์นี้มีออเดอร์รอร้านรับอยู่ 3 รายการแล้ว รอสักครู่หรือโทรหาร้าน")

    data = body.model_dump(include={"request_id", "customer_name", "phone", "note", "payment"})
    for _ in range(3):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        try:
            order = store.add_order({**data, "items": items, "total": total, "order_day": today, "code": code})
            return public_order(store, order)
        except CodeTaken:
            continue
    raise HTTPException(503, "ระบบออกรหัสไม่ได้ กดสั่งอีกครั้ง")


def find_or_404(store, key: OrderKey) -> dict:
    order = store.find_order(key.code, key.phone)
    if order is None:
        raise HTTPException(404, "ไม่พบออเดอร์นี้ ตรวจรหัสและเบอร์โทรอีกครั้ง")
    return order


@app.post("/api/orders/lookup")
def lookup_order(body: OrderKey, store: Store):
    return public_order(store, find_or_404(store, body))


@app.post("/api/orders/cancel")
def cancel_order(body: OrderKey, store: Store):
    updated = store.set_status(find_or_404(store, body)["id"], "cancelled", ["pending"], unsettled_only=True)
    if updated is None:
        raise HTTPException(409, "ร้านรับออเดอร์หรือได้รับสลิปแล้ว ถ้าต้องการยกเลิก กรุณาโทรหาร้าน")
    return public_order(store, updated)


@app.post("/api/orders/slip")
def send_slip(store: Store, file: UploadFile, code: Annotated[str, Form()], phone: Annotated[str, Form()]):
    try:
        key = OrderKey(code=code, phone=phone)
    except ValidationError as error:
        raise HTTPException(422, invalid_message(error)) from error
    order = find_or_404(store, key)
    if order["payment"] != "promptpay":
        raise HTTPException(409, "ออเดอร์นี้เลือกจ่ายที่ร้าน ไม่ต้องส่งสลิป")
    updated = store.save_slip(order["id"], *read_upload(file))
    if updated is None:
        raise HTTPException(409, "ออเดอร์นี้ยืนยันเงินแล้วหรือถูกยกเลิก ส่งสลิปเพิ่มไม่ได้")
    return public_order(store, updated)


@app.get("/api/images/{image_id}")
def read_image(image_id: str, store: Store):
    image = store.get_image(image_id)
    if image is None:
        raise HTTPException(404, "ไม่พบรูปนี้")
    # รูปใหม่ได้รหัสใหม่เสมอ จึงให้เบราว์เซอร์และ Vercel จำไว้ได้นาน
    headers = {
        "Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(bytes(image["content"]), media_type=image["mime"], headers=headers)


# ---------- ร้านค้า ----------

@app.post("/api/admin/login", status_code=204)
def login(body: Login, request: Request, response: Response):
    client = request.headers.get("x-real-ip") or (request.client.host if request.client else "")
    token = auth.login(body.password, client)
    response.set_cookie(
        auth.COOKIE, token, max_age=auth.MAX_AGE, httponly=True, secure=ON_VERCEL, samesite="strict", path="/api"
    )


@app.post("/api/admin/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(auth.COOKIE, path="/api")


admin = APIRouter(prefix="/api/admin", dependencies=[Depends(auth.require_shop)])


@admin.get("/catalog")
def read_catalog(store: Store):
    tables = {name: store.list_items(name) for name in ("categories", "drinks", "toppings")}
    return {"shop": store.get_shop(), **tables}


@admin.get("/orders")
def read_orders(store: Store, date: date):
    return [{k: v for k, v in o.items() if k != "request_id"} for o in store.orders_between(date, date)]


@admin.patch("/orders/{order_id}/status", status_code=204)
def change_status(order_id: int, body: StatusIn, store: Store):
    if store.set_status(order_id, body.status, ALLOWED_FROM[body.status]) is None:
        raise HTTPException(409, "เปลี่ยนสถานะไม่ได้ ออเดอร์เปลี่ยนไปแล้วหรือยังไม่ได้ยืนยันเงิน")


@admin.patch("/orders/{order_id}/payment", status_code=204)
def change_payment(order_id: int, body: PaymentIn, store: Store):
    allowed = SLIP_OPEN if body.payment_status == "paid" else ["review"]
    if store.set_payment(order_id, body.payment_status, allowed) is None:
        raise HTTPException(409, "การชำระเงินของออเดอร์นี้เปลี่ยนไปแล้ว")


@admin.get("/orders/{order_id}/slip")
def read_slip(order_id: int, store: Store):
    slip = store.get_slip(order_id)
    if slip is None:
        raise HTTPException(404, "ออเดอร์นี้ยังไม่มีสลิป")
    headers = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    return Response(bytes(slip["content"]), media_type=slip["mime"], headers=headers)


@admin.get("/report")
def read_report(store: Store, now: Now, days: int = 7):
    last = now.astimezone(BANGKOK).date()
    first = last - timedelta(days=min(max(days, 1), MAX_REPORT_DAYS) - 1)
    return sales_report(store.orders_between(first, last), first, last)


@admin.put("/shop")
def save_shop(body: ShopIn, store: Store):
    return store.update_shop(body.model_dump())


def save_item(store, table: str, item_id: int, data: dict) -> dict:
    updated = store.update_item(table, item_id, data)
    if updated is None:
        raise HTTPException(404, "ไม่พบรายการนี้")
    return updated


def drink_data(store, body: DrinkIn) -> dict:
    if all(c["id"] != body.category_id for c in store.list_items("categories")):
        raise HTTPException(422, "เลือกหมวดของเมนูก่อน")
    return body.model_dump()


@admin.post("/categories", status_code=201)
def add_category(body: CategoryIn, store: Store):
    return store.add_item("categories", body.model_dump())


@admin.put("/categories/{item_id}")
def save_category(item_id: int, body: CategoryIn, store: Store):
    return save_item(store, "categories", item_id, body.model_dump())


@admin.post("/drinks", status_code=201)
def add_drink(body: DrinkIn, store: Store):
    return store.add_item("drinks", drink_data(store, body))


@admin.put("/drinks/{item_id}")
def save_drink(item_id: int, body: DrinkIn, store: Store):
    return save_item(store, "drinks", item_id, drink_data(store, body))


@admin.patch("/drinks/{item_id}")
def mark_drink(item_id: int, body: SoldOutIn, store: Store):
    return save_item(store, "drinks", item_id, body.model_dump())


@admin.post("/toppings", status_code=201)
def add_topping(body: ToppingIn, store: Store):
    return store.add_item("toppings", body.model_dump())


@admin.put("/toppings/{item_id}")
def save_topping(item_id: int, body: ToppingIn, store: Store):
    return save_item(store, "toppings", item_id, body.model_dump())


@admin.patch("/toppings/{item_id}")
def mark_topping(item_id: int, body: SoldOutIn, store: Store):
    return save_item(store, "toppings", item_id, body.model_dump())


@admin.post("/images", status_code=201)
def upload_image(file: UploadFile, store: Store):
    return {"url": f"/api/images/{store.save_image(*read_upload(file))}"}


app.include_router(admin)
