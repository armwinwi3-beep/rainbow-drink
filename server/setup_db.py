"""ตั้งฐานข้อมูลครั้งแรก: python -m server.setup_db (ไม่แตะฐานข้อมูลที่ตั้งไว้แล้ว)"""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from .seed import CATEGORIES, DRINKS, SHOP, TOPPINGS
from .store import insert_query

ROOT = Path(__file__).resolve().parent.parent


def setup(url: str) -> bool:
    with psycopg.connect(url, prepare_threshold=None) as db:
        if db.execute("select to_regclass('orders')").fetchone()[0]:
            return False
        db.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        db.execute(insert_query("shop", SHOP), SHOP)
        for table, rows in (("categories", CATEGORIES), ("drinks", DRINKS), ("toppings", TOPPINGS)):
            for row in rows:
                db.execute(insert_query(table, row), row)
    return True


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("ใส่ DATABASE_URL ใน .env ก่อน")
    print("สร้างตารางและข้อมูลตัวอย่างแล้ว" if setup(url) else "ฐานข้อมูลนี้ตั้งไว้แล้ว ไม่ได้แก้อะไร")
