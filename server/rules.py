"""กติกาของร้าน: เวลาเปิด ราคา QR พร้อมเพย์ และยอดขาย (ไม่แตะฐานข้อมูล)"""
from collections import Counter
from datetime import date, datetime, timedelta, timezone

BANGKOK = timezone(timedelta(hours=7))
SIZES = {"regular": "แก้วปกติ", "large": "แก้วใหญ่"}
ICE = {"normal": "น้ำแข็งปกติ", "less": "น้ำแข็งน้อย", "none": "ไม่ใส่น้ำแข็ง"}


class RuleError(Exception):
    """สั่งไม่ได้ ข้อความใช้แสดงให้ลูกค้าอ่าน"""


def closed_reason(shop: dict, now: datetime) -> str | None:
    now = now.astimezone(BANGKOK)
    if not shop["accepting"]:
        return "ร้านพักรับออเดอร์ชั่วคราว"
    if now.weekday() in shop["closed_weekdays"]:
        return "วันนี้ร้านหยุด"
    if not shop["open_time"] <= now.strftime("%H:%M") < shop["close_time"]:
        return f"ร้านเปิดรับออเดอร์ {shop['open_time']}–{shop['close_time']} น."
    return None


def price_lines(lines: list[dict], drinks: list[dict], toppings: list[dict]) -> tuple[list[dict], int]:
    drinks_by_id = {d["id"]: d for d in drinks if d["active"]}
    toppings_by_id = {t["id"]: t for t in toppings if t["active"]}
    items = []
    for line in lines:
        drink = drinks_by_id.get(line["drink_id"])
        if drink is None:
            raise RuleError("มีเมนูที่ร้านเลิกขายแล้วในตะกร้า ลบออกแล้วสั่งใหม่")
        if drink["sold_out"]:
            raise RuleError(f"{drink['name']} หมดแล้ว ลบออกจากตะกร้าแล้วสั่งใหม่")
        large = line["size"] == "large"
        if large and drink["large_extra"] is None:
            raise RuleError(f"{drink['name']} ไม่มีแก้วใหญ่")
        chosen = []
        for topping_id in line["topping_ids"]:
            topping = toppings_by_id.get(topping_id)
            if topping is None or topping["sold_out"]:
                raise RuleError(f"ท็อปปิง{topping['name'] if topping else 'ที่เลือก'}หมดแล้ว แก้ตะกร้าแล้วสั่งใหม่")
            chosen.append(topping)
        unit = drink["price"] + (drink["large_extra"] if large else 0) + sum(t["price"] for t in chosen)
        options = [SIZES[line["size"]], f"หวาน {line['sweetness']}%"]
        if drink["ice_options"]:
            options.append(ICE[line["ice"]])
        items.append({
            "drink_id": drink["id"], "name": drink["name"], "options": options,
            "toppings": [t["name"] for t in chosen], "quantity": line["quantity"],
            "unit_price": unit, "amount": unit * line["quantity"],
        })
    return items, sum(i["amount"] for i in items)


def _field(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def promptpay_payload(target: str, amount: int) -> str:
    """ข้อความใน QR พร้อมเพย์แบบระบุยอด (EMVCo) target คือเบอร์มือถือ 10 หลักหรือเลขประจำตัว 13 หลัก"""
    account = _field("02", target) if len(target) == 13 else _field("01", "0066" + target[1:])
    body = (
        _field("00", "01") + _field("01", "12")
        + _field("29", _field("00", "A000000677010111") + account)
        + _field("58", "TH") + _field("53", "764") + _field("54", f"{amount:.2f}") + "6304"
    )
    crc = 0xFFFF
    for byte in body.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{body}{crc:04X}"


def sales_report(orders: list[dict], first: date, last: date) -> dict:
    sold = [o for o in orders if o["payment_status"] == "paid" and o["status"] != "cancelled"]
    revenue, count, cups = Counter(), Counter(), Counter()
    for order in sold:
        revenue[order["order_day"]] += order["total"]
        count[order["order_day"]] += 1
        for item in order["items"]:
            cups[item["name"]] += item["quantity"]
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    return {
        "days": [{"date": d, "total": revenue[d], "orders": count[d]} for d in days],
        "total": sum(revenue.values()), "orders": len(sold), "cups": sum(cups.values()),
        "best": [{"name": name, "quantity": n} for name, n in cups.most_common(5)],
    }
