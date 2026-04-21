# LINE HR Webhook พร้อมใช้แบบเริ่มต้น

ชุดนี้ทำมาเพื่อให้คุณเอาไปใช้เป็น **Webhook สำหรับ LINE OA** และเป็น **HR FAQ Bot แบบพื้นฐาน** ได้ทันที

## 1) ไฟล์สำคัญ
- `app.py` = โค้ด webhook และ chatbot API
- `.env.example` = ตัวอย่างไฟล์เก็บค่าจาก LINE
- `knowledge.json` = ฐานความรู้ FAQ ที่คุณแก้เองได้
- `requirements.txt` = รายการ package ที่ต้องติดตั้ง

## 2) ติดตั้ง
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

เปิดไฟล์ `.env` แล้วใส่ค่า 2 ตัวนี้จาก LINE Developers Console
```env
LINE_CHANNEL_ACCESS_TOKEN=...
LINE_CHANNEL_SECRET=...
```

## 3) รัน
```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## 4) ทดสอบในเครื่อง
เปิดเบราว์เซอร์ดู
- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/dashboard`

ทดสอบถามคำถามด้วย curl
```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message":"สวัสดิการมีอะไรบ้าง"}'
```

## 5) ทำให้ LINE มองเห็น
LINE ต้องใช้ **Webhook URL แบบ HTTPS สาธารณะ**

ตอนทดสอบใช้ ngrok ได้ เช่น
```bash
ngrok http 8000
```
คุณจะได้ URL เช่น
```text
https://xxxx.ngrok-free.app
```
Webhook URL ที่ต้องเอาไปใส่ใน LINE คือ
```text
https://xxxx.ngrok-free.app/webhook/line
```

## 6) ตั้งค่าใน LINE Developers Console
1. สร้าง LINE Official Account
2. Enable Messaging API
3. คัดลอก `Channel secret`
4. ออก `Channel access token`
5. ไปที่ Messaging API > Webhook settings
6. วาง URL `https://.../webhook/line`
7. เปิด `Use webhook`
8. กด `Verify`

## 7) ถ้ากด Verify ไม่ผ่าน
เช็กตามนี้
- URL ต้องเป็น HTTPS จริง
- server ต้องรันอยู่
- `.env` ใส่ Channel secret ถูก
- LINE ต้องยิงเข้า endpoint `/webhook/line` ได้จริง

## 8) แก้ข้อมูลบอท
เปิดไฟล์ `knowledge.json` แล้วแก้ข้อความ answer ได้เลย

ตัวอย่าง
```json
{
  "keywords": ["ประกันสุขภาพ", "medical"],
  "answer": "บริษัทมีประกันสุขภาพกลุ่มตามเงื่อนไขที่กำหนด"
}
```

## 9) สิ่งที่ระบบนี้ทำได้ตอนนี้
- รับข้อความจาก LINE
- ตรวจสอบ signature
- ตอบกลับข้อความอัตโนมัติจากฐานความรู้
- มี endpoint `/dashboard` ให้ดูสถานะเบื้องต้น

## 10) สิ่งที่ยังไม่ได้ทำ
- Login พนักงาน
- เชื่อมฐานข้อมูลพนักงานจริง
- เชื่อมวันลาคงเหลือหรือ payroll
- Dashboard แบบกราฟสวย

ถ้าต้องการ ขั้นต่อไปควรเพิ่ม
- หน้า Admin Dashboard สวย ๆ
- อัปโหลด FAQ ผ่านหน้าเว็บ
- เชื่อม OpenAI เพื่อตอบแบบฉลาดขึ้น
- เชื่อม LINE Rich Menu
