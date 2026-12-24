import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import auth
from server.app import app, get_now, get_store
from server.rules import BANGKOK, promptpay_payload
from server.store import MemoryStore

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=BANGKOK)  # วันจันทร์
ENV = {"ADMIN_PASSWORD": "test-password", "SESSION_SECRET": "s" * 32}
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.store = self.make_store()
        self.now = NOW
        app.dependency_overrides = {get_store: lambda: self.store, get_now: lambda: self.now}
        self.addCleanup(app.dependency_overrides.clear)
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        auth._failures.clear()
        self.client = TestClient(app)

    def make_store(self):
        return MemoryStore()

    def order(self, total=55, line=None, **changes):
        body = {
            "request_id": uuid.uuid4().hex, "customer_name": "ฟ้า", "phone": "081-234 5678",
            "payment": "cash", "expected_total": total,
            "lines": [{"drink_id": 1, "quantity": 1, **(line or {})}], **changes,
        }
        return self.client.post("/api/orders", json=body)

    def sign_in(self):
        self.assertEqual(self.client.post("/api/admin/login", json={"password": "test-password"}).status_code, 204)

    def status(self, order_id, status):
        return self.client.patch(f"/api/admin/orders/{order_id}/status", json={"status": status}).status_code

    def payment(self, order_id, status):
        return self.client.patch(f"/api/admin/orders/{order_id}/payment", json={"payment_status": status}).status_code

    def slip(self, order, content=PNG):
        data = {"code": order["code"], "phone": "0812345678"}
        return self.client.post("/api/orders/slip", data=data, files={"file": ("s.png", content)})


class CustomerTest(ApiTest):
    def test_price_comes_from_server(self):
        line = {"size": "large", "topping_ids": [1, 5], "quantity": 2, "sweetness": 50, "ice": "less"}
        order = self.order((55 + 10 + 10 + 20) * 2, line)
        self.assertEqual(order.status_code, 201, order.text)
        item = order.json()["items"][0]
        self.assertEqual((item["unit_price"], item["amount"]), (95, 190))
        self.assertEqual(item["options"], ["แก้วใหญ่", "หวาน 50%", "น้ำแข็งน้อย"])
        self.assertNotIn("phone", order.json())
        wrong = self.order(1)
        self.assertEqual(wrong.status_code, 409)
        self.assertIn("55", wrong.json()["detail"])

    def test_bad_lines_are_refused(self):
        for line in ({"quantity": 0}, {"quantity": -1}, {"sweetness": 33}, {"topping_ids": [1, 1]}):
            self.assertEqual(self.order(line=line).status_code, 422, line)
        self.assertEqual(self.order(line={"drink_id": 999}).status_code, 409)
        self.assertEqual(self.order(lines=[]).status_code, 422)
        self.assertEqual(self.order(phone="12345").status_code, 422)

    def test_same_request_gives_one_order(self):
        key = uuid.uuid4().hex
        first = self.order(request_id=key).json()
        self.now = NOW.replace(hour=23)
        self.assertEqual(self.order(request_id=key).json()["code"], first["code"])
        self.assertEqual(len(self.store.orders_between(NOW.date(), NOW.date())), 1)

    def test_queue_numbers_are_unique_and_restart_daily(self):
        with ThreadPoolExecutor(8) as pool:
            made = list(pool.map(lambda i: self.order(phone=f"08100000{i:02d}").json(), range(12)))
        self.assertEqual(sorted(o["queue_no"] for o in made), list(range(1, 13)))
        self.now = NOW + timedelta(days=1)
        self.assertEqual(self.order().json()["queue_no"], 1)

    def test_closed_shop(self):
        shop = self.store.get_shop()
        for hour, minute, ok in ((8, 59, False), (9, 0, True), (19, 59, True), (20, 0, False)):
            self.now = NOW.replace(hour=hour, minute=minute)
            self.assertEqual(self.order(phone=f"08100000{hour}").status_code == 201, ok, (hour, minute))
        self.now = NOW
        for change in ({"accepting": False}, {"closed_weekdays": [0]}):
            self.store.update_shop({**shop, **change})
            self.assertEqual(self.order().status_code, 409)
            self.assertTrue(self.client.get("/api/shop").json()["closed_reason"])

    def test_lookup_needs_phone_and_cancel_only_before_accept(self):
        order = self.order().json()
        key = {"code": order["code"].lower(), "phone": "0812345678"}
        self.assertEqual(self.client.post("/api/orders/lookup", json=key).json()["code"], order["code"])
        self.assertEqual(self.client.post("/api/orders/lookup", json={**key, "phone": "0899999999"}).status_code, 404)
        self.sign_in()
        self.assertEqual(self.status(1, "making"), 204)
        self.assertEqual(self.client.post("/api/orders/cancel", json=key).status_code, 409)
        second = self.order().json()
        key["code"] = second["code"]
        self.assertEqual(self.client.post("/api/orders/cancel", json=key).json()["status"], "cancelled")

    def test_waiting_limit_per_phone(self):
        codes = [self.order().status_code for _ in range(4)]
        self.assertEqual(codes, [201, 201, 201, 429])

    def test_ahead_counts_only_unfinished(self):
        self.order(phone="0810000001")
        self.order(phone="0810000002")
        self.assertEqual(self.order().json()["ahead"], 2)


class PromptPayTest(ApiTest):
    def test_known_payload(self):
        # ตัวอย่างอ้างอิงของไลบรารี promptpay-qr
        body = "00020101021229370016A000000677010111011300660000000005802TH530376454044.226304E469"
        self.assertEqual(promptpay_payload("0000000000", 4.22), body)

    def test_pay_reject_resend_confirm(self):
        self.assertEqual(self.order(payment="promptpay").status_code, 409)
        self.store.update_shop({**self.store.get_shop(), "promptpay": "0812345678"})
        self.assertIs(self.client.get("/api/shop").json()["shop"]["promptpay"], True)
        order = self.order(payment="promptpay").json()
        self.assertIn("540555.00", order["promptpay_payload"])
        self.assertEqual(self.slip(order, b"not an image").status_code, 415)
        self.assertEqual(self.slip(order, PNG + b"0" * 1024 * 1024).status_code, 413)
        self.assertEqual(self.slip(order).json()["payment_status"], "review")
        key = {"code": order["code"], "phone": "0812345678"}
        self.assertEqual(self.client.post("/api/orders/cancel", json=key).status_code, 409)

        self.assertEqual(self.client.get("/api/admin/orders/1/slip").status_code, 401)
        self.sign_in()
        self.assertEqual(self.client.get("/api/admin/orders/1/slip").content, PNG)
        self.assertEqual([self.status(1, s) for s in ("making", "ready", "done")], [204, 204, 409])
        self.assertEqual(self.payment(1, "rejected"), 204)
        self.assertEqual(self.slip(order).json()["payment_status"], "review")
        self.assertEqual(self.payment(1, "paid"), 204)
        self.assertEqual(self.slip(order).status_code, 409)
        self.assertEqual(self.status(1, "done"), 204)


class ShopTest(ApiTest):
    def test_everything_needs_login(self):
        for method, path in (
            ("GET", "catalog"), ("GET", "orders?date=2027-01-04"), ("GET", "report"), ("PUT", "shop"),
            ("PATCH", "orders/1/status"), ("PATCH", "drinks/1"), ("POST", "images"),
        ):
            self.assertEqual(self.client.request(method, f"/api/admin/{path}").status_code, 401, path)
        self.assertEqual(self.client.post("/api/admin/login", json={"password": "x"}).status_code, 401)

    def test_status_cannot_skip_and_cash_is_paid_on_pickup(self):
        self.order()
        self.sign_in()
        self.assertEqual(self.status(1, "done"), 409)
        self.assertEqual([self.status(1, s) for s in ("making", "ready", "done")], [204] * 3)
        self.assertEqual(self.status(1, "cancelled"), 409)
        row = self.client.get("/api/admin/orders?date=2027-01-04").json()[0]
        self.assertEqual((row["payment_status"], row["phone"]), ("paid", "0812345678"))

    def test_sold_out_stops_orders(self):
        self.sign_in()
        self.client.patch("/api/admin/drinks/1", json={"sold_out": True})
        self.assertEqual(self.order().status_code, 409)
        self.client.patch("/api/admin/drinks/1", json={"sold_out": False})
        self.client.patch("/api/admin/toppings/1", json={"sold_out": True})
        self.assertEqual(self.order(65, {"topping_ids": [1]}).status_code, 409)
        self.assertEqual(self.order().status_code, 201)

    def test_edit_menu_keeps_old_order_price(self):
        self.order()
        self.sign_in()
        drink = self.client.get("/api/admin/catalog").json()["drinks"][0]
        drink_id = drink.pop("id")
        saved = self.client.put(f"/api/admin/drinks/{drink_id}", json={**drink, "price": 70, "large_extra": None})
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(self.client.get("/api/admin/orders?date=2027-01-04").json()[0]["total"], 55)
        self.assertEqual(self.order(80, {"size": "large"}).status_code, 409)
        self.assertEqual(self.client.post("/api/admin/drinks", json={**drink, "category_id": 99}).status_code, 422)
        self.assertEqual(self.client.post("/api/admin/drinks", json={**drink, "name": "ใหม่"}).status_code, 201)

    def test_report_counts_only_money_received(self):
        for _ in range(3):
            self.order(110, {"quantity": 2})
        self.sign_in()
        self.payment(1, "paid")
        self.payment(2, "paid")
        self.status(2, "cancelled")
        report = self.client.get("/api/admin/report?days=7").json()
        self.assertEqual((report["total"], report["orders"], report["cups"]), (110, 1, 2))
        self.assertEqual(len(report["days"]), 7)
        self.assertEqual(report["days"][-1], {"date": "2027-01-04", "total": 110, "orders": 1})
        self.assertEqual(report["best"], [{"name": "สตรอว์เบอร์รีนมสด", "quantity": 2}])

    def test_shop_settings_and_image(self):
        self.sign_in()
        shop = self.client.get("/api/admin/catalog").json()["shop"]
        self.assertEqual(self.client.put("/api/admin/shop", json={**shop, "promptpay": "123"}).status_code, 422)
        self.assertEqual(self.client.put("/api/admin/shop", json={**shop, "close_time": "08:00"}).status_code, 422)
        saved = self.client.put("/api/admin/shop", json={**shop, "promptpay": "081-234-5678"}).json()
        self.assertEqual(saved["promptpay"], "0812345678")
        url = self.client.post("/api/admin/images", files={"file": ("a.png", PNG)}).json()["url"]
        self.assertEqual(self.client.get(url).content, PNG)
