import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


def _phone(value: str) -> str:
    digits = re.sub(r"[\s\-()]", "", value)
    if not re.fullmatch(r"0[0-9]{8,9}", digits):
        raise ValueError("เบอร์โทรต้องขึ้นต้นด้วย 0 และมี 9 ถึง 10 หลัก")
    return digits


def _promptpay(value: str) -> str:
    digits = re.sub(r"[\s\-]", "", value)
    if digits and not re.fullmatch(r"0[0-9]{9}|[0-9]{13}", digits):
        raise ValueError("พร้อมเพย์ต้องเป็นเบอร์มือถือ 10 หลัก หรือเลขประจำตัว 13 หลัก")
    return digits


def _link(value: str) -> str:
    if value and not value.startswith("https://"):
        raise ValueError("ลิงก์ต้องขึ้นต้นด้วย https://")
    return value


def _image(value: str) -> str:
    if value and not value.startswith(("https://", "/api/images/")):
        raise ValueError("ที่อยู่รูปไม่ถูกต้อง")
    return value


def _distinct(value: list[int]) -> list[int]:
    if len(set(value)) != len(value):
        raise ValueError("เลือกท็อปปิงซ้ำกัน")
    return value


Phone = Annotated[str, Field(max_length=30), AfterValidator(_phone)]
Link = Annotated[str, Field(max_length=300), AfterValidator(_link)]
Clock = Annotated[str, Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")]
Code = Annotated[str, Field(max_length=20), AfterValidator(lambda v: v.strip().upper())]
Hex = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
Price = Annotated[int, Field(ge=0, le=10_000)]
Name = Annotated[str, Field(min_length=1, max_length=80)]


class Model(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class LineIn(Model):
    drink_id: int
    size: Literal["regular", "large"] = "regular"
    sweetness: Literal[0, 25, 50, 75, 100] = 100
    ice: Literal["normal", "less", "none"] = "normal"
    topping_ids: Annotated[list[int], Field(max_length=5), AfterValidator(_distinct)] = []
    quantity: int = Field(ge=1, le=20)


class OrderIn(Model):
    request_id: str = Field(min_length=16, max_length=64)
    customer_name: Name
    phone: Phone
    note: str = Field(default="", max_length=200)
    payment: Literal["cash", "promptpay"]
    expected_total: int
    lines: list[LineIn] = Field(min_length=1, max_length=20)


class OrderKey(Model):
    code: Code
    phone: Phone


class Login(Model):
    password: str = Field(max_length=200)


class StatusIn(Model):
    status: Literal["making", "ready", "done", "cancelled"]


class PaymentIn(Model):
    payment_status: Literal["paid", "rejected"]


class SoldOutIn(Model):
    sold_out: bool


class CategoryIn(Model):
    name: Name
    color: Literal["red", "orange", "yellow", "green", "blue", "violet"]


class DrinkIn(Model):
    category_id: int
    name: Name
    description: str = Field(default="", max_length=300)
    price: Price
    large_extra: Price | None = None
    ice_options: bool = True
    image_url: Annotated[str, Field(max_length=500), AfterValidator(_image)] = ""
    color_top: Hex = "#ffffff"
    color_bottom: Hex = "#2fa4f0"
    sold_out: bool = False
    active: bool = True


class ToppingIn(Model):
    name: Name
    price: Price
    sold_out: bool = False
    active: bool = True


class ShopIn(Model):
    name: Name
    tagline: str = Field(max_length=200)
    story: str = Field(max_length=2000)
    phone: str = Field(max_length=30)
    email: str = Field(max_length=120)
    address: str = Field(max_length=300)
    line_url: Link
    facebook_url: Link
    instagram_url: Link
    open_time: Clock
    close_time: Clock
    closed_weekdays: list[Annotated[int, Field(ge=0, le=6)]] = Field(max_length=7)
    accepting: bool
    promptpay: Annotated[str, Field(max_length=30), AfterValidator(_promptpay)]

    @model_validator(mode="after")
    def check_hours(self):
        if self.open_time >= self.close_time:
            raise ValueError("เวลาปิดต้องอยู่หลังเวลาเปิด")
        return self
