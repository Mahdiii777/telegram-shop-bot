"""Minimal Telegram shop bot sample: catalog, cart, checkout, admin alerts."""
import os, sqlite3
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, ConversationHandler, MessageHandler, filters)

load_dotenv()
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

PRODUCTS = [
    {"id": 1, "name": "Wireless Mouse", "price": 450_000},
    {"id": 2, "name": "Mechanical Keyboard", "price": 1_850_000},
    {"id": 3, "name": "USB-C Hub", "price": 720_000},
]
NAME, PHONE, ADDRESS = range(3)

def db():
    conn = sqlite3.connect("shop.db")
    conn.execute("""CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT,
        total INTEGER, name TEXT, phone TEXT, address TEXT)""")
    return conn

def cart_total(cart):
    return sum(p["price"] * cart[p["id"]] for p in PRODUCTS if p["id"] in cart)

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("🛍 Products", callback_data="products")],
          [InlineKeyboardButton("🧺 Cart", callback_data="cart")]]
    await update.message.reply_text("Welcome to the shop!", reply_markup=InlineKeyboardMarkup(kb))

async def products(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    kb = [[InlineKeyboardButton(f'{p["name"]} — {p["price"]:,} T', callback_data=f'add:{p["id"]}')]
          for p in PRODUCTS]
    await q.edit_message_text("Choose a product:", reply_markup=InlineKeyboardMarkup(kb))

async def add(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer("Added to cart ✅")
    pid = int(q.data.split(":")[1])
    cart = ctx.user_data.setdefault("cart", {})
    cart[pid] = cart.get(pid, 0) + 1

async def cart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    cart = ctx.user_data.get("cart", {})
    if not cart:
        await q.edit_message_text("Your cart is empty.")
        return
    lines = [f'{p["name"]} × {cart[p["id"]]}' for p in PRODUCTS if p["id"] in cart]
    kb = [[InlineKeyboardButton("✅ Checkout", callback_data="checkout")]]
    await q.edit_message_text("\n".join(lines) + f"\nTotal: {cart_total(cart):,} T",
                              reply_markup=InlineKeyboardMarkup(kb))

async def checkout(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    await q.message.reply_text("Your full name?")
    return NAME

async def get_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["name"] = update.message.text
    await update.message.reply_text("Phone number?")
    return PHONE

async def get_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["phone"] = update.message.text
    await update.message.reply_text("Delivery address?")
    return ADDRESS

async def get_address(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["address"] = update.message.text
    cart = ctx.user_data.get("cart", {})
    items = ", ".join(f'{p["name"]}×{cart[p["id"]]}' for p in PRODUCTS if p["id"] in cart)
    total = cart_total(cart)
    conn = db()
    cur = conn.execute("INSERT INTO orders(user_id,items,total,name,phone,address) VALUES(?,?,?,?,?,?)",
                       (update.effective_user.id, items, total, ctx.user_data["name"],
                        ctx.user_data["phone"], ctx.user_data["address"]))
    conn.commit(); order_id = cur.lastrowid; conn.close()
    ctx.user_data["cart"] = {}
    await update.message.reply_text(f"Order #{order_id} received. Total: {total:,} T. Thank you!")
    await ctx.bot.send_message(ADMIN_ID, f"New order #{order_id}\n{items}\nTotal: {total:,} T\n"
                               f'{ctx.user_data["name"]} / {ctx.user_data["phone"]}\n{ctx.user_data["address"]}')
    return ConversationHandler.END

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(products, pattern="^products$"))
    app.add_handler(CallbackQueryHandler(add, pattern=r"^add:\d+$"))
    app.add_handler(CallbackQueryHandler(cart, pattern="^cart$"))
    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(checkout, pattern="^checkout$")],
        states={NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
                PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
                ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_address)]},
        fallbacks=[]))
    app.run_polling()

if __name__ == "__main__":
    main()
