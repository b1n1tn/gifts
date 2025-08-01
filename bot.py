import asyncio
import logging
import time
import requests
from bs4 import BeautifulSoup
from telegram import Update, constants
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, ConversationHandler,
    filters, ContextTypes
)

# Этапы
BASE_URL, RANGE, MODEL, BACKDROP, SYMBOL = range(5)

def parse_gift(base_url, gift_id):
    url = f"{base_url}{gift_id}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(url, headers=headers, timeout=5)
    except:
        return None
    if response.status_code != 200:
        return None

    soup = BeautifulSoup(response.text, 'html.parser')
    gift_data = {
        "ID": gift_id,
        "Owner": None,
        "Model": None,
        "Model Chance": None,
        "Backdrop": None,
        "Backdrop Chance": None,
        "Symbol": None,
        "Symbol Chance": None,
        "URL": url
    }

    for row in soup.find_all("tr"):
        th = row.find("th")
        td = row.find("td")
        if not th or not td:
            continue
        key = th.text.strip()
        val = td.get_text(strip=True).replace("\xa0", " ")
        mark = td.find("mark")
        chance = mark.text.strip() if mark else None

        if key == "Owner":
            span = td.find("span")
            if span:
                gift_data["Owner"] = span.text.strip()
        elif key == "Model":
            gift_data["Model"] = val.replace(chance or "", "").strip()
            gift_data["Model Chance"] = chance
        elif key == "Backdrop":
            gift_data["Backdrop"] = val.replace(chance or "", "").strip()
            gift_data["Backdrop Chance"] = chance
        elif key == "Symbol":
            gift_data["Symbol"] = val.replace(chance or "", "").strip()
            gift_data["Symbol Chance"] = chance

    return gift_data

def matches(gift, filters):
    for key, val in filters.items():
        if val and (gift.get(key) or "").lower() != val.lower():
            return False
    return True

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Введи базовую ссылку (например https://t.me/nft/PlushPepe-):")
    return BASE_URL

async def get_base_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['base_url'] = update.message.text.strip()
    await update.message.reply_text("Теперь введи диапазон ID (например 1-200):")
    return RANGE

async def get_range(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        start, end = map(int, update.message.text.strip().split("-"))
        context.user_data['range'] = (start, end)
        await update.message.reply_text("Теперь модель (или -):")
        return MODEL
    except:
        await update.message.reply_text("Неверный формат. Пример: 1-100")
        return RANGE

async def get_model(update: Update, context: ContextTypes.DEFAULT_TYPE):
    model = update.message.text.strip()
    context.user_data["Model"] = None if model == "-" else model
    await update.message.reply_text("Теперь фон (или -):")
    return BACKDROP

async def get_backdrop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    backdrop = update.message.text.strip()
    context.user_data["Backdrop"] = None if backdrop == "-" else backdrop
    await update.message.reply_text("Теперь символ (или -):")
    return SYMBOL

async def get_symbol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    symbol = update.message.text.strip()
    context.user_data["Symbol"] = None if symbol == "-" else symbol

    await update.message.reply_text("🔍 Ищу подарки...")

    base_url = context.user_data['base_url']
    start_id, end_id = context.user_data['range']
    filters = {
        "Model": context.user_data.get("Model"),
        "Backdrop": context.user_data.get("Backdrop"),
        "Symbol": context.user_data.get("Symbol")
    }

    results = []
    for gift_id in range(start_id, end_id + 1):
        gift = parse_gift(base_url, gift_id)
        if gift and matches(gift, filters):
            results.append(gift)
        await asyncio.sleep(0.2)

    if not results:
        await update.message.reply_text("❌ Ничего не найдено.")
    else:
        for gift in results:
            msg = (
                f"🎁 <b>ID:</b> {gift['ID']}\n"
                f"👤 <b>Владелец:</b> {gift['Owner']}\n"
                f"✨ <b>Модель:</b> {gift['Model']} ({gift['Model Chance']})\n"
                f"🌆 <b>Фон:</b> {gift['Backdrop']} ({gift['Backdrop Chance']})\n"
                f"🔸 <b>Символ:</b> {gift['Symbol']} ({gift['Symbol Chance']})\n"
                f"🔗 <a href='{gift['URL']}'>Открыть</a>"
            )
            await update.message.reply_text(msg, parse_mode=constants.ParseMode.HTML, disable_web_page_preview=True)

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🚫 Отменено.")
    return ConversationHandler.END

def main():
    import os
    TOKEN = os.getenv("8459748029:AAGSoCRHbN7rpeFULZBKlNlXSon3KLqe9fg") or "8459748029:AAGSoCRHbN7rpeFULZBKlNlXSon3KLqe9fg"
    app = ApplicationBuilder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            BASE_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_base_url)],
            RANGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_range)],
            MODEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_model)],
            BACKDROP: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_backdrop)],
            SYMBOL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_symbol)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv)
    app.run_polling()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
