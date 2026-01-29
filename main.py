import logging
import asyncio
import os
import math
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler

from analyzer import StockAnalyzer
from news_engine import NewsEngine
from formatter import format_message

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Security: Only allow this specific user ID
ALLOWED_USER_ID = 6412041606

# --- STOCK LIST DATABASE ---
# 42 Top Stocks (Liquid & Popular)
ALL_STOCKS = [
    "BBCA", "BBRI", "BMRI", "BBNI", "BRIS", "ARTO",  # Banking & Digital
    "TPIA", "BREN", "AMMN", "BRPT", "PANI", "CUAN",  # Conglomerate/Renewables
    "TLKM", "ISAT", "EXCL", "GOTO", "EMTK", "ASII",  # Telco & Tech
    "ADRO", "PTBA", "ITMG", "UNTR", "PGAS", "MEDC",  # Energy & Coal
    "ANTM", "INCO", "MDKA", "TINS", "INKP", "TKIM",  # Metal & Paper
    "ICBP", "INDF", "UNVR", "AMRT", "KLBF", "CPIN",  # Consumer
    "BSDE", "CTRA", "SMRA", "JSMR", "ACES", "MAPI"   # Property & Retail
]

ITEMS_PER_PAGE = 12

async def check_auth(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    if user_id != ALLOWED_USER_ID:
        await context.bot.send_message(
            chat_id=update.effective_chat.id, 
            text="⛔ Maaf, Anda tidak memiliki akses ke bot ini."
        )
        return False
    return True

# --- HELPER: KEYBOARD GENERATOR ---
def get_menu_keyboard(page=0):
    total_pages = math.ceil(len(ALL_STOCKS) / ITEMS_PER_PAGE)
    start_idx = page * ITEMS_PER_PAGE
    end_idx = start_idx + ITEMS_PER_PAGE
    current_batch = ALL_STOCKS[start_idx:end_idx]
    
    keyboard = []
    
    # 3 columns per row
    row = []
    for ticker in current_batch:
        row.append(InlineKeyboardButton(ticker, callback_data=f"BTN_{ticker}"))
        if len(row) == 3:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    
    # Navigation Buttons
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"NAV_{page-1}"))
    
    nav_row.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="NOOP"))
    
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"NAV_{page+1}"))
        
    keyboard.append(nav_row)
    
    # Manual Input
    keyboard.append([InlineKeyboardButton("🔍 Input Manual", callback_data="MANUAL")])
    
    return InlineKeyboardMarkup(keyboard)

# --- CORE LOGIC ---
async def process_analysis(chat_id, ticker, context):
    """Reusable analysis logic"""
    status_msg = await context.bot.send_message(chat_id=chat_id, text=f"🔍 Sedang menganalisis {ticker}...")

    try:
        loop = asyncio.get_running_loop()
        
        # 1. Analyze Stock
        analyzer = StockAnalyzer(ticker)
        data = await loop.run_in_executor(None, analyzer.analyze)
        
        # 2. Check News
        news_engine = NewsEngine(ticker)
        news_data = await loop.run_in_executor(None, news_engine.check_acquisition_status)
        
        # Delete "analyzing" message to keep chat clean (optional, or just edit it)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=status_msg.message_id)
        except:
            pass

        if not data:
            await context.bot.send_message(chat_id=chat_id, text=f"⚠️ Gagal mengambil data untuk {ticker}. Pastikan ticker benar.")
            return

        # 3. Format Message
        message = format_message(ticker, data, news_data)
        
        # Show mini-menu on the result
        keyboard = [
            [InlineKeyboardButton("🔄 Refresh", callback_data=f"BTN_{ticker}")],
            [InlineKeyboardButton("🔙 Menu Utama", callback_data="NAV_0")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await context.bot.send_message(chat_id=chat_id, text=message, reply_markup=reply_markup)
        
    except Exception as e:
        logging.error(f"Error processing {ticker}: {e}")
        await context.bot.send_message(chat_id=chat_id, text=f"❌ Terjadi kesalahan sistem: {str(e)}")

# --- HANDLERS ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_auth(update, context):
        return
    
    reply_markup = get_menu_keyboard(0)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="👋 **Dashboard Asisten Saham**\nSilakan pilih saham yang ingin dipantau:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer() # Acknowledge interaction
    
    data = query.data
    
    if data.startswith("NAV_"):
        page = int(data.split("_")[1])
        reply_markup = get_menu_keyboard(page)
        await query.edit_message_text(
            text="👋 **Dashboard Asisten Saham**\nSilakan pilih saham yang ingin dipantau:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
    elif data == "MANUAL":
        await query.edit_message_text(text="ℹ️ Silakan ketik perintah manual:\n`/analyze <KODE>`\nContoh: `/analyze UNTR`", parse_mode='Markdown')
        
    elif data.startswith("BTN_"):
        ticker = data.split("_")[1]
        await process_analysis(query.message.chat_id, ticker, context)
        
    elif data == "NOOP":
        pass # Do nothing for page indicator

async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_auth(update, context):
        return

    if not context.args:
        await context.bot.send_message(chat_id=update.effective_chat.id, text="⚠ Harap masukkan kode saham. Contoh: /analyze BBCA")
        return

    ticker = context.args[0].upper()
    await process_analysis(update.effective_chat.id, ticker, context)

if __name__ == '__main__':
    # Token provided by user
    TOKEN = "8442041491:AAFMLxPDlF17OA8QtB5rfdjTifrnpJVtfgY"
    
    application = ApplicationBuilder().token(TOKEN).build()
    
    start_handler = CommandHandler('start', start)
    analyze_handler = CommandHandler('analyze', analyze)
    button_handler_obj = CallbackQueryHandler(button_handler)
    
    application.add_handler(start_handler)
    application.add_handler(analyze_handler)
    application.add_handler(button_handler_obj)
    
    print(f"Bot is polling... (Restricted to ID: {ALLOWED_USER_ID})")
    application.run_polling()
