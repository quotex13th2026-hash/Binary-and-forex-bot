from io import BytesIO
import logging
import os
import random
from PIL import Image, ImageDraw
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, CommandHandler, ContextTypes
import yfinance as yf

logging.basicConfig(level=logging.INFO)

PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "USD/CHF": "USDCHF=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CAD": "USDCAD=X",
    "NZD/USD": "NZDUSD=X",
    "EUR/GBP": "EURGBP=X",
    "EUR/JPY": "EURJPY=X",
    "GBP/JPY": "GBPJPY=X",
    "EUR/CHF": "EURCHF=X",
    "EUR/AUD": "EURAUD=X",
    "EUR/CAD": "EURCAD=X",
    "GBP/CHF": "GBPCHF=X",
    "GBP/AUD": "GBPAUD=X",
    "GBP/CAD": "GBPCAD=X",
    "AUD/JPY": "AUDJPY=X",
    "CAD/JPY": "CADJPY=X",
    "CHF/JPY": "CHFJPY=X",
    "NZD/JPY": "NZDJPY=X",
    "AUD/CAD": "AUDCAD=X",
    "AUD/CHF": "AUDCHF=X",
    "AUD/NZD": "AUDNZD=X",
    "CAD/CHF": "CADCHF=X",
    "NZD/CAD": "NZDCAD=X",
}


def get_price(symbol: str):
  try:
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period="1d", interval="5m")
    if not hist.empty:
      return round(float(hist["Close"].iloc[-1]), 5)
  except Exception as e:
    logging.warning("Price fetch error: %s", e)
  return None


def make_card(
    pair: str, price_text: str, direction: str, expiry_sec: int
) -> BytesIO:
  img = Image.new("RGB", (640, 270), color=(20, 24, 32))
  draw = ImageDraw.Draw(img)
  accent = (46, 204, 113) if "BUY" in direction else (231, 76, 60)
  draw.rectangle([18, 18, 622, 252], outline=accent, width=3)
  draw.text((42, 45), f"PAIR: {pair}", fill=(255, 255, 255))
  draw.text((42, 90), f"PRICE: {price_text}", fill=(180, 210, 255))
  draw.text((42, 135), f"SIGNAL: {direction}", fill=accent)
  draw.text(
      (42, 185), f"EXPIRY: {expiry_sec}s (Demo Mode)", fill=(210, 210, 210)
  )

  bio = BytesIO()
  bio.name = "signal.png"
  img.save(bio, "PNG")
  bio.seek(0)
  img.close()
  return bio


def build_pair_keyboard() -> InlineKeyboardMarkup:
  labels = list(PAIRS.keys())
  rows = []
  for i in range(0, len(labels), 2):
    row = [InlineKeyboardButton(labels[i], callback_data=f"pair:{labels[i]}")]
    if i + 1 < len(labels):
      row.append(
          InlineKeyboardButton(
              labels[i + 1], callback_data=f"pair:{labels[i + 1]}"
          )
      )
    rows.append(row)
  return InlineKeyboardMarkup(rows)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
  await update.message.reply_text(
      "Live pair chunein:",
      reply_markup=build_pair_keyboard(),
  )


async def expiry_cb(context: ContextTypes.DEFAULT_TYPE) -> None:
  info = context.job.data
  result = random.choice(["WIN ✅", "LOSS ❌"])
  await context.bot.send_message(
      chat_id=info["chat_id"],
      text=f"Expiry Result [{info['pair']} | {info['direction']}]: {result}",
  )


async def pair_chosen(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
  query = update.callback_query
  await query.answer()

  pair = query.data.split(":", 1)[1]
  symbol = PAIRS.get(pair)
  price = get_price(symbol) if symbol else None
  price_str = str(price) if price is not None else "N/A"

  direction = random.choice(["CALL / BUY", "PUT / SELL"])
  expiry_sec = 60

  img_io = make_card(pair, price_str, direction, expiry_sec)
  await query.message.reply_photo(
      photo=img_io,
      caption=(
          f"{pair} ({price_str}) | {direction} | {expiry_sec}s baad result"
          " aayega."
      ),
  )
  img_io.close()

  if context.job_queue:
    context.job_queue.run_once(
        expiry_cb,
        when=expiry_sec,
        data={
            "chat_id": query.message.chat_id,
            "pair": pair,
            "direction": direction,
        },
    )


def main() -> None:
  token = os.environ.get("BOT_TOKEN")
  if not token:
    raise ValueError("BOT_TOKEN missing hai.")

  app = ApplicationBuilder().token(token).build()
  app.add_handler(CommandHandler("start", start))
  app.add_handler(CallbackQueryHandler(pair_chosen, pattern=r"^pair:"))
  app.run_polling()


if __name__ == "__main__":
  main()
