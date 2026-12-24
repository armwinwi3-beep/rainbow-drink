"""เข้าสู่ระบบหน้าร้านด้วยรหัสผ่านเดียว เก็บสถานะในคุกกี้ที่เซ็นด้วย HMAC"""
import hashlib
import hmac
import os
import time

from fastapi import HTTPException, Request

COOKIE = "rainbow_shop"
MAX_AGE = 12 * 60 * 60
_failures: dict[str, list[float]] = {}


def _config() -> tuple[str, str]:
    password, secret = os.getenv("ADMIN_PASSWORD", ""), os.getenv("SESSION_SECRET", "")
    if not password or len(secret) < 32:
        raise HTTPException(503, "ยังไม่ได้ตั้ง ADMIN_PASSWORD และ SESSION_SECRET บนเซิร์ฟเวอร์")
    return password, secret


def _sign(expires: str, password: str, secret: str) -> str:
    # ผูกกับรหัสผ่านด้วย เปลี่ยนรหัสแล้วคุกกี้เก่าใช้ไม่ได้ทันที
    return hmac.new(f"{secret}:{password}".encode(), expires.encode(), hashlib.sha256).hexdigest()


def login(password: str, client: str) -> str:
    expected, secret = _config()
    now = time.time()
    recent = [t for t in _failures.get(client, []) if now - t < 60]
    if len(recent) >= 5:
        raise HTTPException(429, "ใส่รหัสผิดหลายครั้ง รอ 1 นาทีแล้วลองใหม่")
    if not hmac.compare_digest(password.encode(), expected.encode()):
        _failures[client] = [*recent, now]
        raise HTTPException(401, "รหัสผ่านไม่ถูกต้อง")
    _failures.pop(client, None)
    expires = str(int(now) + MAX_AGE)
    return f"{expires}.{_sign(expires, expected, secret)}"


def require_shop(request: Request) -> None:
    password, secret = _config()
    expires, _, signature = request.cookies.get(COOKIE, "").partition(".")
    valid = hmac.compare_digest(signature.encode(), _sign(expires, password, secret).encode())
    if not valid or int(expires) < time.time():
        raise HTTPException(401, "กรุณาเข้าสู่ระบบ")
