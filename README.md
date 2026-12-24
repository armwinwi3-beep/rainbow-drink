# Rainbow Drink

เว็บสั่งน้ำแล้วมารับที่ร้าน ลูกค้าสั่งเองจากมือถือ ร้านจัดการที่ `/shop`

| ส่วน | ที่อยู่ | เครื่องมือ |
|---|---|---|
| หน้าเว็บ | `src/` | Vue 3, Vite, TypeScript |
| API | `server/`, `api/index.py` | FastAPI |
| ฐานข้อมูล | `database/schema.sql` | PostgreSQL (Neon) |

## รันในเครื่อง (PowerShell)

ครั้งแรกบนเครื่องใหม่:

```powershell
npm install
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

ใส่ `ADMIN_PASSWORD` และ `SESSION_SECRET` ใน `.env` แล้วเปิดสองหน้าต่าง:

```powershell
.venv\Scripts\python -m uvicorn server.app:app --reload --port 8010
```

```powershell
npm run dev
```

เข้า http://localhost:5180 ถ้า `DATABASE_URL` ว่าง ข้อมูลจะหายเมื่อปิดเซิร์ฟเวอร์

## ตรวจก่อนส่ง

```powershell
.venv\Scripts\python -m unittest discover -s tests -t .
```

```powershell
npm run build
```

ตั้ง `TEST_DATABASE_URL` เป็น PostgreSQL สำหรับทดสอบ เพื่อรันเทสต์ชุดเดียวกันกับฐานข้อมูลจริงด้วย

## ขึ้นเว็บจริง

1. สร้างโปรเจกต์ใหม่ใน Neon (Singapore) แล้วใส่ Connection string ใน `DATABASE_URL` ของ `.env`
2. รัน `.venv\Scripts\python -m server.setup_db` หนึ่งครั้ง เพื่อสร้างตารางและเมนูตัวอย่าง
3. push ขึ้น GitHub แล้วเพิ่มโปรเจกต์ใน Vercel พร้อม Environment Variables 3 ตัวตาม `.env.example`
4. เข้า `/shop` แก้ข้อมูลร้าน ใส่เลขพร้อมเพย์ แล้วลองสแกนดูชื่อบัญชีก่อนเปิดรับจริง
