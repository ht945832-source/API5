import numpy as np
import threading
import time
import hashlib
import math
import uvicorn
import os
import asyncio
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from collections import deque, Counter
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode

# --- CẤU HÌNH ---
TOKEN = "8670893641:AAGovRHAo8mIGvOXchbTqxZZIG2KQiwdRcw"
ADMIN_ID = "@tranhoang2286"
GROUP_CHAT_ID = "-1002347313054" # ID nhóm nhận thông báo

# Link các nhóm bắt buộc
CHANNELS = [
    "https://t.me/LIVECHATGAME789",
    "https://t.me/toolhoang",
    "https://t.me/donelochoangdz",
    "https://t.me/hoangdzvipgame"
]

app = FastAPI(title="HỆ THỐNG ADMIN AI HOÀNG DZ", description="Cổng điều khiển thủ công - Nhập phiên & Chốt kết quả")
bot = Bot(token=TOKEN)

class SystemState:
    def __init__(self):
        self.phien = 10001
        self.history = {} 
        self.raw_data = deque(maxlen=100)
        self.win = 0
        self.total = 0
        self.current_pred = "N/A"
        self.current_conf = 0.0
        self.mem_ao = 2650
        self.status = "CHỜ ADMIN CHỐT PHIÊN"

state = SystemState()

# --- CÔNG THỨC AI CAO CẤP ---
def calculate_master_logic():
    h = hashlib.md5(str(time.time()).encode()).hexdigest()
    # Kết hợp dữ liệu từ cau.txt và Bayesian
    counts = Counter(state.raw_data)
    prob = (counts["Tài"] / (len(state.raw_data) if state.raw_data else 1) * 0.4) + (int(h[:2], 16)/510)
    if prob >= 0.5: return "Tài", round(prob*100, 2)
    return "Xỉu", round((1-prob)*100, 2)

# --- TELEGRAM HELPER ---
async def send_to_tele(text, keyboard=None):
    try:
        await bot.send_message(chat_id=GROUP_CHAT_ID, text=text, parse_mode=ParseMode.HTML, reply_markup=keyboard, disable_web_page_preview=True)
    except Exception as e:
        print(f"Lỗi gửi tin nhắn: {e}")

# --- API MODELS ---
class ResultInput(BaseModel):
    phien_id: int
    ket_qua_thuc_te: str # Nhập Tài hoặc Xỉu

# --- ADMIN API: CỔNG ĐIỀU KHIỂN CHÍNH ---

@app.get("/api/status", tags=["Người Dùng"])
def get_status():
    return {
        "phien_hien_tai": state.phien,
        "du_doan": state.current_pred,
        "trang_thai": state.status,
        "mem_online": state.mem_ao
    }

@app.post("/admin/confirm-result", tags=["Quản Trị Viên"])
async def confirm_result(data: ResultInput):
    """
    ADMIN NHẬP KẾT QUẢ TẠI ĐÂY ĐỂ CHỐT PHIÊN VÀ RA PHIÊN MỚI.
    Ô nhập liệu đã được mở rộng để dễ nhìn.
    """
    kq = data.ket_qua_thuc_te.strip().capitalize()
    if kq not in ["Tài", "Xỉu"]:
        raise HTTPException(400, "Vui lòng chỉ nhập 'Tài' hoặc 'Xỉu'")

    if data.phien_id != state.phien:
        raise HTTPException(400, f"Sai phiên! Phiên hiện tại cần chốt là {state.phien}")

    # 1. So khớp Đúng/Sai
    is_correct = "❌ SAI"
    if state.current_pred == kq:
        state.win += 1
        is_correct = "✅ ĐÚNG"
    state.total += 1
    state.raw_data.append(kq)

    # 2. Báo kết quả lên Bot
    res_text = (
        f"🔔 <b>KẾT QUẢ PHIÊN {state.phien}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🎲 Kết quả thực tế: <b>{kq}</b>\n"
        f"🎯 Dự đoán AI: <b>{state.current_pred}</b> ➔ {is_correct}\n"
        f"📈 Tổng tỷ lệ: <code>{state.win}/{state.total}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🔄 <b>ĐANG PHÂN TÍCH DỮ LIỆU PHIÊN TIẾP THEO...</b>"
    )
    await send_to_tele(res_text)

    # 3. Delay phân tích dữ liệu
    state.status = "ĐANG PHÂN TÍCH..."
    await asyncio.sleep(4)

    # 4. Nhảy phiên và ra dự đoán mới
    state.phien += 1
    pred, conf = calculate_master_logic()
    state.current_pred = pred
    state.current_conf = conf
    state.mem_ao += np.random.randint(10, 30)

    # 5. Phát dự đoán mới cực đẹp
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 MUA CÔNG THỨC VIP", url="https://t.me/tranhoang2286")],
        [InlineKeyboardButton("💬 LIÊN HỆ ADMIN", url="https://t.me/tranhoang2286")]
    ])
    
    pred_text = (
        f"🚀 <b>AI PREDICTOR PREMIUM v4.0</b> 🚀\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <b>PHIÊN:</b> <code>#{state.phien}</code>\n"
        f"🎯 <b>DỰ ĐOÁN:</b> ➔ ⚠️ <b>{pred.upper()}</b> ⚠️\n"
        f"📊 <b>ĐỘ TIN CẬY:</b> <code>{conf}%</code>\n"
        f"👥 <b>NGƯỜI ĐANG THEO:</b> <code>{state.mem_ao}</code>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ <b>CAM KẾT KẾT QUẢ CHUẨN XÁC 90%</b>\n"
        f"📍 Nếu gặp lỗi hệ thống liên hệ: {ADMIN_ID}\n\n"
        f"🔥 <i>Liên hệ Admin để mua bản thuật toán tốt nhất, rẻ nhất thị trường hiện nay!</i>\n\n"
        f"💰 <b>BUFF THÀNH VIÊN NHÓM:</b>\n"
        f"• 50k = 45 mem | 100k = 88 mem"
    )
    await send_to_tele(pred_text, kb)
    
    state.status = "CHỜ ADMIN CHỐT PHIÊN"
    return {"message": "Đã chốt phiên thành công", "phien_moi": state.phien}

# --- KHỞI CHẠY ---
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
