import os
import hmac
import base64
import hashlib
import json
from pathlib import Path
from typing import Dict, List

import requests
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "GLH HR LINE Chatbot")
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")
LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET", "")
BASE_DIR = Path(__file__).resolve().parent
FAQ_FILE = BASE_DIR / "knowledge.json"

DEFAULT_KNOWLEDGE = {
    "faq": [
        {
            "keywords": ["สวัสดิการ", "benefit", "benefits"],
            "answer": "สวัสดิการเบื้องต้นของบริษัทสามารถแบ่งเป็นหมวด เช่น ค่ารักษาพยาบาล ประกันสังคม วันลา ชุดยูนิฟอร์ม รถรับส่ง และกิจกรรมพนักงาน โดยคุณสามารถแก้ไขข้อมูลนี้ได้ในไฟล์ knowledge.json"
        },
        {
            "keywords": ["วันลา", "ลาพักร้อน", "vacation", "leave"],
            "answer": "เรื่องวันลา กรุณาตรวจสอบตามระเบียบบริษัทล่าสุด คุณสามารถแก้คำตอบนี้ให้เป็นข้อมูลจริงขององค์กรได้ในไฟล์ knowledge.json"
        },
        {
            "keywords": ["เงินเดือน", "salary", "payroll"],
            "answer": "หากเป็นข้อมูลเงินเดือนเฉพาะบุคคล แนะนำให้ติดต่อ HR โดยตรง หรือเชื่อมระบบ HRIS เพิ่มในภายหลัง เพื่อให้เข้าถึงข้อมูลส่วนบุคคลอย่างปลอดภัย"
        },
        {
            "keywords": ["ติดต่อ hr", "hr", "ฝ่ายบุคคล"],
            "answer": "หากต้องการติดต่อ HR โปรดแจ้งชื่อ-นามสกุล รหัสพนักงาน และเรื่องที่ต้องการสอบถาม เพื่อให้ทีม HR ช่วยตรวจสอบได้เร็วขึ้น"
        }
    ],
    "fallback": "ขออภัย ตอนนี้ฉันยังไม่มีข้อมูลเรื่องนี้ในฐานความรู้ กรุณาติดต่อ HR หรือเพิ่มคำตอบนี้ในไฟล์ knowledge.json"
}


def ensure_knowledge_file() -> Dict:
    if not FAQ_FILE.exists():
        FAQ_FILE.write_text(json.dumps(DEFAULT_KNOWLEDGE, ensure_ascii=False, indent=2), encoding="utf-8")
    return json.loads(FAQ_FILE.read_text(encoding="utf-8"))


KNOWLEDGE = ensure_knowledge_file()


class AskRequest(BaseModel):
    message: str


app = FastAPI(title=APP_NAME)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def verify_signature(body: bytes, signature: str) -> bool:
    if not LINE_CHANNEL_SECRET:
        return False
    digest = hmac.new(
        LINE_CHANNEL_SECRET.encode("utf-8"),
        body,
        hashlib.sha256,
    ).digest()
    computed = base64.b64encode(digest).decode("utf-8")
    return hmac.compare_digest(computed, signature)



def find_answer(message: str) -> str:
    global KNOWLEDGE
    KNOWLEDGE = ensure_knowledge_file()
    text = message.strip().lower()
    for item in KNOWLEDGE.get("faq", []):
        keywords: List[str] = item.get("keywords", [])
        if any(k.lower() in text for k in keywords):
            return item.get("answer", KNOWLEDGE.get("fallback", DEFAULT_KNOWLEDGE["fallback"]))
    return KNOWLEDGE.get("fallback", DEFAULT_KNOWLEDGE["fallback"])



def reply_to_line(reply_token: str, message: str):
    if not LINE_CHANNEL_ACCESS_TOKEN:
        raise RuntimeError("Missing LINE_CHANNEL_ACCESS_TOKEN")
    url = "https://api.line.me/v2/bot/message/reply"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
    }
    payload = {
        "replyToken": reply_token,
        "messages": [
            {
                "type": "text",
                "text": message[:5000],
            }
        ],
    }
    res = requests.post(url, headers=headers, json=payload, timeout=20)
    if res.status_code >= 300:
        raise RuntimeError(f"LINE reply failed: {res.status_code} {res.text}")
    return res.json() if res.text else {"ok": True}


@app.get("/", response_class=HTMLResponse)
def home():
    return f"""
    <!doctype html>
    <html lang='th'>
    <head>
      <meta charset='utf-8' />
      <meta name='viewport' content='width=device-width, initial-scale=1' />
      <title>{APP_NAME}</title>
      <style>
        body {{ font-family: Arial, sans-serif; background:#0b1220; color:#fff; margin:0; }}
        .wrap {{ max-width:980px; margin:0 auto; padding:40px 20px; }}
        .card {{ background:#121a2b; border:1px solid #24314d; border-radius:18px; padding:24px; margin-bottom:18px; }}
        h1,h2 {{ margin-top:0; }}
        code {{ background:#0a1020; padding:2px 6px; border-radius:8px; }}
        a {{ color:#8cc6ff; }}
        textarea {{ width:100%; min-height:120px; border-radius:12px; padding:12px; }}
        button {{ background:#2f7cff; color:white; border:none; border-radius:12px; padding:12px 18px; cursor:pointer; }}
        .small {{ color:#b9c3d6; font-size:14px; }}
        .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
      </style>
    </head>
    <body>
      <div class='wrap'>
        <div class='card'>
          <h1>{APP_NAME}</h1>
          <p>หน้านี้คือ webhook + chatbot API พร้อมใช้สำหรับ LINE OA</p>
          <p class='small'>Endpoints สำคัญ: <code>GET /health</code> | <code>POST /ask</code> | <code>POST /webhook/line</code> | <code>GET /dashboard</code></p>
        </div>
        <div class='grid'>
          <div class='card'>
            <h2>วิธีใช้เร็วที่สุด</h2>
            <ol>
              <li>ใส่ <code>LINE_CHANNEL_ACCESS_TOKEN</code> และ <code>LINE_CHANNEL_SECRET</code> ในไฟล์ <code>.env</code></li>
              <li>Deploy ให้เป็น HTTPS สาธารณะ</li>
              <li>นำ URL <code>/webhook/line</code> ไปใส่ใน LINE Developers Console</li>
              <li>เปิด Use webhook และกด Verify</li>
            </ol>
          </div>
          <div class='card'>
            <h2>ตอบคำถามจากฐานความรู้</h2>
            <p>แก้ไขข้อมูล FAQ ได้ในไฟล์ <code>knowledge.json</code></p>
            <p class='small'>ยังไม่ได้ต่อข้อมูลพนักงานเฉพาะบุคคล เช่น วันลาคงเหลือจริง หรือสลิปเงินเดือน</p>
          </div>
        </div>
      </div>
    </body>
    </html>
    """


@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME}


@app.get("/dashboard")
def dashboard():
    data = ensure_knowledge_file()
    return {
        "app": APP_NAME,
        "faq_count": len(data.get("faq", [])),
        "configured_line_token": bool(LINE_CHANNEL_ACCESS_TOKEN),
        "configured_line_secret": bool(LINE_CHANNEL_SECRET),
        "webhook_url_example": "/webhook/line",
    }


@app.post("/ask")
def ask(body: AskRequest):
    return {"reply": find_answer(body.message)}


@app.post("/webhook/line")
async def line_webhook(request: Request, x_line_signature: str = Header(default="")):
    raw_body = await request.body()

    # LINE verify webhook URL may send an empty events array. Return 200 if signature is valid.
    if not verify_signature(raw_body, x_line_signature):
        raise HTTPException(status_code=400, detail="Invalid LINE signature")

    payload = await request.json()
    events = payload.get("events", [])

    for event in events:
        if event.get("type") == "message" and event.get("message", {}).get("type") == "text":
            user_text = event["message"]["text"]
            reply_token = event.get("replyToken")
            answer = find_answer(user_text)
            if reply_token:
                try:
                    reply_to_line(reply_token, answer)
                except Exception as e:
                    print(f"Reply error: {e}")

    return JSONResponse({"ok": True})
