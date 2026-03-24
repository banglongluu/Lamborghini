"""
🚀 Telegram Morning Motivation Bot
Gửi câu động lực + ảnh Lamborghini từ Pinterest mỗi 6:00 sáng
"""

import os
import time
import random
import logging
import requests
import json
import re
import schedule
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ─── CONFIG ────────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN   = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
GROQ_API_KEY     = os.getenv("GROQ_API_KEY")
SEND_TIME        = os.getenv("SEND_TIME", "06:00")   # HH:MM

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ─── 1. LẤY CÂU ĐỘNG LỰC TỪ GROQ AI ─────────────────────────────────────────
def get_motivation_quote() -> str:
    """Gọi Groq API sinh câu động lực mỗi ngày (siêu nhanh, miễn phí)."""
    today = datetime.now().strftime("%A, %d/%m/%Y")
    prompt = (
        f"Hôm nay là {today}. "
        "Hãy viết MỘT câu động lực bằng tiếng Việt (tối đa 3 dòng), "
        "mạnh mẽ, cháy bỏng, truyền cảm hứng về thành công, giàu có và theo đuổi ước mơ. "
        "Chỉ trả về câu đó, không giải thích thêm."
    )
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",   # Model mạnh, miễn phí trên Groq
                "max_tokens": 200,
                "temperature": 0.9,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=15,
        )
        resp.raise_for_status()
        quote = resp.json()["choices"][0]["message"]["content"].strip()
        log.info(f"✅ Quote: {quote[:60]}…")
        return quote
    except Exception as e:
        log.error(f"Groq API lỗi: {e}")
        fallback = [
            "🔥 Mỗi sáng thức dậy là một cơ hội mới để chinh phục ước mơ của bạn!",
            "💪 Kẻ thành công không bao giờ dừng lại — họ chỉ tạm nghỉ để lấy đà bật cao hơn.",
            "🚀 Lamborghini không nằm trong garage của những người ngủ nướng. Dậy thôi!",
        ]
        return random.choice(fallback)


# ─── 2. LẤY ẢNH LAMBORGHINI TỪ PINTEREST ─────────────────────────────────────
PINTEREST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Danh sách query ngẫu nhiên để có ảnh đa dạng
PINTEREST_QUERIES = [
    "lamborghini aventador wallpaper",
    "lamborghini urus dream car",
    "lamborghini huracan luxury",
    "lamborghini neon night",
    "lamborghini supercar aesthetic",
]

def fetch_pinterest_image(query: str) -> str | None:
    """Scrape Pinterest và trả về URL ảnh đầu tiên tìm được."""
    search_url = f"https://www.pinterest.com/search/pins/?q={requests.utils.quote(query)}"
    try:
        r = requests.get(search_url, headers=PINTEREST_HEADERS, timeout=15)
        r.raise_for_status()

        # Pinterest nhúng dữ liệu JSON trong thẻ <script id="__PWS_INITIAL_PROPS__">
        pattern = r'"orig"\s*:\s*\{"url"\s*:\s*"(https://i\.pinimg\.com/originals/[^"]+\.(?:jpg|jpeg|png|webp))"'
        matches = re.findall(pattern, r.text)
        if matches:
            chosen = random.choice(matches[:10])   # random trong top 10
            log.info(f"✅ Pinterest image: {chosen}")
            return chosen

        # Fallback: tìm 736x images
        pattern2 = r'"736x"\s*:\s*\{"url"\s*:\s*"(https://i\.pinimg\.com/[^"]+\.(?:jpg|jpeg|png|webp))"'
        matches2 = re.findall(pattern2, r.text)
        if matches2:
            chosen = random.choice(matches2[:10])
            log.info(f"✅ Pinterest image (736x): {chosen}")
            return chosen

    except Exception as e:
        log.error(f"Pinterest scrape lỗi: {e}")
    return None


def get_lamborghini_image() -> str:
    """Thử nhiều query, fallback sang ảnh tĩnh nếu thất bại."""
    random.shuffle(PINTEREST_QUERIES)
    for q in PINTEREST_QUERIES:
        url = fetch_pinterest_image(q)
        if url:
            return url

    # Fallback: ảnh Lamborghini public domain chất lượng cao
    fallback_images = [
        "https://images.unsplash.com/photo-1621135802920-133df287f89c?w=1200",
        "https://images.unsplash.com/photo-1544636331-e26879cd4d9b?w=1200",
        "https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?w=1200",
    ]
    log.warning("⚠️ Pinterest thất bại — dùng ảnh fallback")
    return random.choice(fallback_images)


# ─── 3. GỬI TIN NHẮN TELEGRAM ─────────────────────────────────────────────────
def send_telegram_photo(image_url: str, caption: str) -> bool:
    """Gửi ảnh + caption tới Telegram."""
    api = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "photo": image_url,
        "caption": caption,
        "parse_mode": "HTML",
    }
    try:
        r = requests.post(api, json=payload, timeout=20)
        r.raise_for_status()
        log.info("✅ Telegram: ảnh + caption đã gửi")
        return True
    except Exception as e:
        log.error(f"Telegram sendPhoto lỗi: {e}")
        # Thử gửi text-only nếu ảnh lỗi
        return send_telegram_text(caption)


def send_telegram_text(text: str) -> bool:
    """Gửi text thuần."""
    api = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        r = requests.post(
            api,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=15,
        )
        r.raise_for_status()
        log.info("✅ Telegram: text đã gửi")
        return True
    except Exception as e:
        log.error(f"Telegram sendMessage lỗi: {e}")
        return False


# ─── 4. JOB CHÍNH ──────────────────────────────────────────────────────────────
def morning_job():
    log.info("⏰ Chạy morning job…")
    now   = datetime.now().strftime("%d/%m/%Y")
    quote = get_motivation_quote()
    image = get_lamborghini_image()

    caption = (
        f"🌅 <b>Chào buổi sáng! — {now}</b>\n\n"
        f"🔥 <i>{quote}</i>\n\n"
        f"🏎️ <b>Dream Car của bạn đang chờ — hãy bắt đầu ngày mới!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💡 Hãy liệt kê <b>3 việc quan trọng nhất</b> bạn sẽ làm hôm nay 👇"
    )

    send_telegram_photo(image, caption)
    log.info("✅ Morning job hoàn thành.")


# ─── 5. KHỞI ĐỘNG SCHEDULER ────────────────────────────────────────────────────
def main():
    log.info(f"🤖 Bot khởi động — sẽ gửi tin lúc {SEND_TIME} mỗi ngày")

    # Kiểm tra config
    missing = [k for k, v in {
        "TELEGRAM_BOT_TOKEN": TELEGRAM_TOKEN,
        "TELEGRAM_CHAT_ID":   TELEGRAM_CHAT_ID,
        "GROQ_API_KEY":       GROQ_API_KEY,
    }.items() if not v]
    if missing:
        log.error(f"❌ Thiếu biến môi trường: {', '.join(missing)}")
        return

    # Gửi thử ngay khi khởi động (comment dòng này nếu không cần)
    log.info("🧪 Gửi test message…")
    morning_job()

    # Lên lịch mỗi ngày
    schedule.every().day.at(SEND_TIME).do(morning_job)
    log.info(f"📅 Đã lên lịch lúc {SEND_TIME} hàng ngày. Đang chờ…")

    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
