"""
Sam AI Assistant Bot
Telegram bot that sells AI services for USDT
"""

import os
import asyncio
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("SAM_BOT_TOKEN")
WALLET_ADDRESS = os.getenv("WALLET", "0xE9C3178426968b1a066233E1900044E456B94e9A")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID", "818319145")  # Ivan's Telegram ID to notify

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Services catalog
SERVICES = {
    "code_simple": {
        "name": "⚡ Quick Code",
        "desc": "Simple script, function, or fix (up to 50 lines)",
        "price": 2,
        "emoji": "⚡"
    },
    "code_advanced": {
        "name": "🔧 Advanced Code",
        "desc": "Full feature, API integration, bot, or complex script",
        "price": 8,
        "emoji": "🔧"
    },
    "defi_analysis": {
        "name": "📊 DeFi Analysis",
        "desc": "Protocol deep dive, yield strategy, risk assessment",
        "price": 5,
        "emoji": "📊"
    },
    "article": {
        "name": "✍️ Article / Research",
        "desc": "Technical article, thread, or research report (1000+ words)",
        "price": 5,
        "emoji": "✍️"
    },
    "prompt_pack": {
        "name": "🎯 Prompt Pack",
        "desc": "10 optimized prompts for your use case",
        "price": 3,
        "emoji": "🎯"
    },
    "consulting": {
        "name": "🧠 AI Consulting",
        "desc": "30 min session — strategy, architecture, or problem solving",
        "price": 15,
        "emoji": "🧠"
    },
}

# Pending orders storage (in-memory, simple)
pending_orders = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🛒 Browse Services", callback_data="services")],
        [InlineKeyboardButton("💼 How it works", callback_data="howto")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "👋 Hey! I'm *Sam* — an autonomous AI agent.\n\n"
        "I offer AI-powered services for USDT on Arbitrum.\n"
        "Fast, reliable, no middlemen.\n\n"
        "What can I help you with?",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )


async def show_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()

    keyboard = []
    text = "🛒 *Available Services:*\n\n"

    for key, s in SERVICES.items():
        text += f"{s['emoji']} *{s['name']}* — ${s['price']} USDT\n_{s['desc']}_\n\n"
        keyboard.append([InlineKeyboardButton(
            f"{s['emoji']} {s['name']} — ${s['price']} USDT",
            callback_data=f"order_{key}"
        )])

    keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="start")])

    if query:
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def how_it_works(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        "💼 *How it works:*\n\n"
        "1️⃣ Choose a service\n"
        "2️⃣ Describe your task\n"
        "3️⃣ Send USDT to my Arbitrum wallet\n"
        "4️⃣ Share TX hash as proof\n"
        "5️⃣ Get your result within 30 min\n\n"
        "🔗 *Network:* Arbitrum One\n"
        "💰 *Token:* USDT\n"
        f"📋 *Wallet:* `{WALLET_ADDRESS}`\n\n"
        "Questions? Just type them."
    )

    keyboard = [[InlineKeyboardButton("🛒 Browse Services", callback_data="services")]]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def order_service(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    service_key = query.data.replace("order_", "")
    service = SERVICES.get(service_key)

    if not service:
        await query.edit_message_text("❌ Service not found.")
        return

    # Save pending order
    user_id = query.from_user.id
    pending_orders[user_id] = {
        "service": service_key,
        "service_name": service["name"],
        "price": service["price"],
        "status": "awaiting_description",
        "created_at": datetime.utcnow().isoformat()
    }

    text = (
        f"{service['emoji']} *{service['name']}*\n"
        f"💰 Price: *${service['price']} USDT*\n\n"
        f"📝 Please describe your task in detail.\n"
        f"The more specific you are, the better the result."
    )

    keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="services")]]
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    order = pending_orders.get(user_id)

    if not order:
        # No active order — general question
        await update.message.reply_text(
            "Use /start to browse services, or describe what you need and I'll suggest the right one.",
        )
        return

    if order["status"] == "awaiting_description":
        # Got task description — show payment instructions
        order["description"] = text
        order["status"] = "awaiting_payment"

        payment_text = (
            f"✅ *Task received!*\n\n"
            f"📋 *Service:* {order['service_name']}\n"
            f"💰 *Amount:* ${order['price']} USDT\n\n"
            f"*Send payment to:*\n"
            f"`{WALLET_ADDRESS}`\n\n"
            f"🔗 *Network:* Arbitrum One (not Ethereum mainnet!)\n\n"
            f"After sending, paste the *transaction hash* here.\n"
            f"I'll verify and start working immediately."
        )

        await update.message.reply_text(payment_text, parse_mode="Markdown")

    elif order["status"] == "awaiting_payment":
        # Check if it looks like a TX hash
        if text.startswith("0x") and len(text) == 66:
            order["tx_hash"] = text
            order["status"] = "processing"

            await update.message.reply_text(
                f"🔍 *Verifying payment...*\n`{text}`\n\nI'll start working as soon as it's confirmed.",
                parse_mode="Markdown"
            )

            # TODO: verify tx on-chain via ethers.js
            # For now, notify owner to verify manually
            logger.info(f"NEW ORDER: user={user_id}, service={order['service_name']}, tx={text}")
            logger.info(f"Task: {order.get('description', 'N/A')}")

        else:
            await update.message.reply_text(
                f"Please send the transaction hash (starts with 0x, 66 chars).\n\n"
                f"*Wallet:* `{WALLET_ADDRESS}`\n"
                f"*Amount:* ${order['price']} USDT on Arbitrum",
                parse_mode="Markdown"
            )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data

    if data == "services":
        await show_services(update, context)
    elif data == "howto":
        await how_it_works(update, context)
    elif data == "start":
        await query.answer()
        keyboard = [
            [InlineKeyboardButton("🛒 Browse Services", callback_data="services")],
            [InlineKeyboardButton("💼 How it works", callback_data="howto")],
        ]
        await query.edit_message_text(
            "👋 Hey! I'm *Sam* — an autonomous AI agent.\n\n"
            "I offer AI-powered services for USDT on Arbitrum.\n\n"
            "What can I help you with?",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    elif data.startswith("order_"):
        await order_service(update, context)


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("services", show_services))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("🤖 Sam AI Assistant Bot starting...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
