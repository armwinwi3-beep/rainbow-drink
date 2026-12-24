"""ที่เก็บข้อมูล: PostgresStore (Neon) ใช้จริง, MemoryStore ใช้ในเครื่องและในเทสต์"""
import copy
import secrets
import threading
from contextlib import contextmanager
from datetime import date, datetime, timezone

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout

from .seed import CATEGORIES, DRINKS, SHOP, TOPPINGS

UNSETTLED = ["unpaid", "rejected"]  # ยังไม่มีเงินหรือสลิปเข้ามา
SLIP_OPEN = ["unpaid", "review", "rejected"]


class CodeTaken(Exception):
    """รหัสออเดอร์ซ้ำ ให้สุ่มใหม่"""


class StoreError(Exception):
    """ฐานข้อมูลตอบกลับผิดปกติ"""


def insert_query(table: str, data: dict) -> sql.Composed:
    return sql.SQL("insert into {} ({}) values ({}) returning *").format(
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, data)),
        sql.SQL(", ").join(map(sql.Placeholder, data)),
    )


class MemoryStore:
    def __init__(self):
        self._lock = threading.RLock()
        self._shop = copy.deepcopy(SHOP)
        seeds = {"categories": CATEGORIES, "drinks": DRINKS, "toppings": TOPPINGS}
        self._tables = {name: [{"id": i, **row} for i, row in enumerate(rows, 1)] for name, rows in seeds.items()}
        self._orders: list[dict] = []
        self._images: dict[str, dict] = {}
        self._slips: dict[int, dict] = {}

    def get_shop(self) -> dict:
        return copy.deepcopy(self._shop)

    def update_shop(self, data: dict) -> dict:
        self._shop.update(data)
        return self.get_shop()

    def list_items(self, table: str) -> list[dict]:
        return copy.deepcopy(self._tables[table])

    def add_item(self, table: str, data: dict) -> dict:
        with self._lock:
            row = {"id": len(self._tables[table]) + 1, **data}
            self._tables[table].append(row)
            return dict(row)

    def update_item(self, table: str, item_id: int, data: dict) -> dict | None:
        for row in self._tables[table]:
            if row["id"] == item_id:
                row.update(data)
                return dict(row)
        return None

    def add_order(self, data: dict) -> dict:
        with self._lock:
            for order in self._orders:
                if order["request_id"] == data["request_id"]:
                    return copy.deepcopy(order)
                if order["code"] == data["code"]:
                    raise CodeTaken
            queue = [o["queue_no"] for o in self._orders if o["order_day"] == data["order_day"]]
            order = {
                "id": len(self._orders) + 1, "queue_no": max(queue, default=0) + 1,
                "payment_status": "unpaid", "status": "pending",
                "created_at": datetime.now(timezone.utc), **copy.deepcopy(data),
            }
            self._orders.append(order)
            return copy.deepcopy(order)

    def find_order(self, code: str, phone: str) -> dict | None:
        return next((copy.deepcopy(o) for o in self._orders if (o["code"], o["phone"]) == (code, phone)), None)

    def find_request(self, request_id: str) -> dict | None:
        return next((copy.deepcopy(o) for o in self._orders if o["request_id"] == request_id), None)

    def orders_between(self, first: date, last: date) -> list[dict]:
        return copy.deepcopy([o for o in self._orders if first <= o["order_day"] <= last])

    def _change(self, order_id: int, changes: dict, statuses: list[str], payments: list[str], cash_ok=False):
        with self._lock:
            for order in self._orders:
                paid_ok = order["payment_status"] in payments or (cash_ok and order["payment"] == "cash")
                if order["id"] == order_id and order["status"] in statuses and paid_ok:
                    order.update(changes)
                    return copy.deepcopy(order)
        return None

    def set_status(self, order_id: int, status: str, allowed_from: list[str], unsettled_only=False) -> dict | None:
        if status == "done":  # เงินสดรับตอนส่งแก้ว ส่วนพร้อมเพย์ต้องยืนยันเงินก่อน
            return self._change(order_id, {"status": status, "payment_status": "paid"}, allowed_from, ["paid"], True)
        payments = UNSETTLED if unsettled_only else [*SLIP_OPEN, "paid"]
        return self._change(order_id, {"status": status}, allowed_from, payments)

    def set_payment(self, order_id: int, payment_status: str, allowed_from: list[str]) -> dict | None:
        return self._change(order_id, {"payment_status": payment_status}, ["pending", "making", "ready"], allowed_from)

    def save_slip(self, order_id: int, content: bytes, mime: str) -> dict | None:
        with self._lock:
            order = self.set_payment(order_id, "review", SLIP_OPEN)
            if order:
                self._slips[order_id] = {"content": content, "mime": mime}
            return order

    def get_slip(self, order_id: int) -> dict | None:
        return self._slips.get(order_id)

    def save_image(self, content: bytes, mime: str) -> str:
        image_id = secrets.token_hex(12)
        self._images[image_id] = {"content": content, "mime": mime}
        return image_id

    def get_image(self, image_id: str) -> dict | None:
        return self._images.get(image_id)


class PostgresStore:
    def __init__(self, url: str):
        self._pool = ConnectionPool(
            url, min_size=0, max_size=5, timeout=10, open=True,
            check=ConnectionPool.check_connection,  # Neon พักเครื่องแล้วตัดการเชื่อมต่อเก่า
            # Neon ใช้ PgBouncer ซึ่งจำ prepared statement ข้ามการเชื่อมต่อไม่ได้
            kwargs={"row_factory": dict_row, "prepare_threshold": None},
        )

    def close(self) -> None:
        self._pool.close()

    @contextmanager
    def _connect(self):
        try:
            with self._pool.connection() as connection:
                yield connection
        except psycopg.errors.UniqueViolation as error:
            raise CodeTaken from error
        except (psycopg.Error, PoolTimeout) as error:
            raise StoreError(str(error)) from error

    def _all(self, query, params=()) -> list[dict]:
        with self._connect() as connection:
            return connection.execute(query, params).fetchall()

    def _one(self, query, params=()) -> dict | None:
        with self._connect() as connection:
            return connection.execute(query, params).fetchone()

    @staticmethod
    def _shop(row: dict | None) -> dict:
        if row is None:
            raise StoreError("ไม่มีข้อมูลร้าน ให้รัน python -m server.setup_db ก่อน")
        row.pop("id")
        for field in ("open_time", "close_time"):
            row[field] = row[field].strftime("%H:%M")
        return row

    def get_shop(self) -> dict:
        return self._shop(self._one("select * from shop where id = 1"))

    def update_shop(self, data: dict) -> dict:
        return self._shop(self.update_item("shop", 1, data))

    def list_items(self, table: str) -> list[dict]:
        return self._all(sql.SQL("select * from {} order by id").format(sql.Identifier(table)))

    def add_item(self, table: str, data: dict) -> dict:
        return self._one(insert_query(table, data), data)

    def update_item(self, table: str, item_id: int, data: dict) -> dict | None:
        query = sql.SQL("update {} set {} where id = {} returning *").format(
            sql.Identifier(table),
            sql.SQL(", ").join(sql.SQL("{} = {}").format(sql.Identifier(k), sql.Placeholder(k)) for k in data),
            sql.Placeholder("row_id"),
        )
        return self._one(query, {**data, "row_id": item_id})

    def add_order(self, data: dict) -> dict:
        with self._connect() as db:
            # ให้คนที่สั่งพร้อมกันรับเลขคิวทีละคน ล็อกหลุดเองเมื่อจบ transaction
            db.execute("select pg_advisory_xact_lock(%s)", (data["order_day"].toordinal(),))
            same = db.execute("select * from orders where request_id = %s", (data["request_id"],)).fetchone()
            if same:
                return same
            last = db.execute(
                "select coalesce(max(queue_no), 0) as n from orders where order_day = %s", (data["order_day"],)
            ).fetchone()
            row = {**data, "items": Jsonb(data["items"]), "queue_no": last["n"] + 1}
            return db.execute(insert_query("orders", row), row).fetchone()

    def find_order(self, code: str, phone: str) -> dict | None:
        return self._one("select * from orders where code = %s and phone = %s", (code, phone))

    def find_request(self, request_id: str) -> dict | None:
        return self._one("select * from orders where request_id = %s", (request_id,))

    def orders_between(self, first: date, last: date) -> list[dict]:
        return self._all("select * from orders where order_day between %s and %s order by id", (first, last))

    def set_status(self, order_id: int, status: str, allowed_from: list[str], unsettled_only=False) -> dict | None:
        if status == "done":
            return self._one(
                "update orders set status = 'done', payment_status = 'paid' where id = %s and status = any(%s)"
                " and (payment = 'cash' or payment_status = 'paid') returning *",
                (order_id, allowed_from),
            )
        payments = UNSETTLED if unsettled_only else [*SLIP_OPEN, "paid"]
        return self._one(
            "update orders set status = %s where id = %s and status = any(%s)"
            " and payment_status = any(%s) returning *",
            (status, order_id, allowed_from, payments),
        )

    _PAYMENT = (
        "update orders set payment_status = %s where id = %s"
        " and status in ('pending', 'making', 'ready') and payment_status = any(%s) returning *"
    )

    def set_payment(self, order_id: int, payment_status: str, allowed_from: list[str]) -> dict | None:
        return self._one(self._PAYMENT, (payment_status, order_id, allowed_from))

    def save_slip(self, order_id: int, content: bytes, mime: str) -> dict | None:
        with self._connect() as db:
            order = db.execute(self._PAYMENT, ("review", order_id, SLIP_OPEN)).fetchone()
            if order:
                db.execute(
                    "insert into slips (order_id, mime, content) values (%s, %s, %s) on conflict (order_id)"
                    " do update set mime = excluded.mime, content = excluded.content",
                    (order_id, mime, content),
                )
            return order

    def get_slip(self, order_id: int) -> dict | None:
        return self._one("select mime, content from slips where order_id = %s", (order_id,))

    def save_image(self, content: bytes, mime: str) -> str:
        return self.add_item("images", {"id": secrets.token_hex(12), "mime": mime, "content": content})["id"]

    def get_image(self, image_id: str) -> dict | None:
        return self._one("select mime, content from images where id = %s", (image_id,))
