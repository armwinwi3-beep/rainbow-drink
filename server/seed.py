"""ข้อมูลตัวอย่าง ใช้ทั้งตอนรันในเครื่องและตอนตั้งฐานข้อมูลครั้งแรก แก้ได้ในหน้าร้าน"""

SHOP = {
    "name": "Rainbow Drink",
    "tagline": "น้ำหกสี ชงทีละแก้ว สั่งจากมือถือแล้วแวะมารับที่ร้าน",
    "story": (
        "Rainbow Drink เริ่มจากคำถามว่าวันนี้อยากดื่มสีอะไร เราจึงจัดเมนูตามสี "
        "ตั้งแต่แดงของเบอร์รีไปจนถึงม่วงของเผือกและองุ่น\n"
        "ทุกแก้วชงเมื่อมีออเดอร์ เลือกความหวาน น้ำแข็ง และท็อปปิงได้ตามใจ"
    ),
    "phone": "02-000-0000",
    "email": "hello@example.com",
    "address": "99 ถนนตัวอย่าง แขวงตัวอย่าง เขตตัวอย่าง กรุงเทพฯ 10000",
    "line_url": "https://line.me/",
    "facebook_url": "https://www.facebook.com/",
    "instagram_url": "https://www.instagram.com/",
    "open_time": "09:00",
    "close_time": "20:00",
    "closed_weekdays": [],
    "accepting": True,
    "promptpay": "",  # เว้นว่างไว้ กันเงินลูกค้าเข้าบัญชีคนอื่น
}

CATEGORIES = [
    {"name": "เบอร์รี", "color": "red"},
    {"name": "ชาไทย", "color": "orange"},
    {"name": "ผลไม้สด", "color": "yellow"},
    {"name": "มัทฉะ", "color": "green"},
    {"name": "โซดา", "color": "blue"},
    {"name": "เผือกและองุ่น", "color": "violet"},
]


def _drink(category_id, name, description, price, top, bottom, large_extra=10, ice_options=True):
    return {
        "category_id": category_id, "name": name, "description": description, "price": price,
        "large_extra": large_extra, "ice_options": ice_options, "image_url": "",
        "color_top": top, "color_bottom": bottom, "sold_out": False, "active": True,
    }


DRINKS = [
    _drink(1, "สตรอว์เบอร์รีนมสด", "ซอสสตรอว์เบอร์รีก้นแก้ว ราดนมสดเย็น", 55, "#ffe3e6", "#ef3f57"),
    _drink(1, "เบอร์รีปั่น", "สตรอว์เบอร์รีและราสป์เบอร์รีปั่นเนื้อละเอียด", 65, "#f7738a", "#d92547", ice_options=False),
    _drink(1, "ชากุหลาบลิ้นจี่", "ชาดำหอมกุหลาบ ใส่เนื้อลิ้นจี่", 50, "#f5a3a0", "#d9435a"),
    _drink(2, "ชาไทยนมสด", "ชาไทยเข้ม ราดนมสดด้านบน", 45, "#ffe2bd", "#f07a1a"),
    _drink(2, "ชาไทยมะนาว", "ชาไทยไม่ใส่นม บีบมะนาวสด", 40, "#f79a3c", "#c9500f"),
    _drink(2, "ชาไทยปั่น", "ชาไทยใส่นมปั่นกับน้ำแข็ง", 60, "#ffb667", "#ee8024", ice_options=False),
    _drink(3, "มะม่วงเสาวรส", "มะม่วงสุกกับเสาวรสสด เปรี้ยวนำหวานตาม", 60, "#ffdf5e", "#f9a620"),
    _drink(3, "น้ำผึ้งมะนาว", "มะนาวคั้นสด น้ำผึ้งดอกลำไย", 45, "#fff0a3", "#f5c32c"),
    _drink(3, "สับปะรดปั่น", "สับปะรดภูแลปั่นกับน้ำแข็ง", 55, "#ffe873", "#f6c420", ice_options=False),
    _drink(4, "มัทฉะลาเต้", "มัทฉะตีสด ราดบนนมเย็น", 65, "#5fa84f", "#eef4dc"),
    _drink(4, "มัทฉะน้ำมะพร้าว", "มัทฉะกับน้ำมะพร้าวอ่อน ไม่ใส่นม", 65, "#4c9b48", "#d9eed0"),
    _drink(4, "ชาเขียวมะลิ", "ชาเขียวหอมมะลิ รสเบา", 40, "#cfe38e", "#8fbf4d"),
    _drink(5, "อัญชันมะนาวโซดา", "น้ำอัญชันกับโซดา เปลี่ยนสีเมื่อคน", 50, "#7a6ff0", "#bfe6ff"),
    _drink(5, "บลูฮาวายโซดา", "หวานซ่า หอมส้มอ่อน ๆ", 45, "#8fd8ff", "#1f8fe8"),
    _drink(6, "เผือกนมสด", "เผือกกวนก้นแก้ว ราดนมสด", 55, "#f0e6fb", "#9a6bd6"),
    _drink(6, "องุ่นเคียวโฮโซดา", "น้ำองุ่นเคียวโฮกับโซดา", 60, "#a67be8", "#5b2ba8"),
]

TOPPINGS = [
    {"name": "ไข่มุก", "price": 10, "sold_out": False, "active": True},
    {"name": "บุกน้ำผึ้ง", "price": 10, "sold_out": False, "active": True},
    {"name": "เฉาก๊วย", "price": 10, "sold_out": False, "active": True},
    {"name": "วุ้นมะพร้าว", "price": 10, "sold_out": False, "active": True},
    {"name": "ครีมชีส", "price": 20, "sold_out": False, "active": True},
]
