import os
from dotenv import load_dotenv
from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from db import init_db, seed_menu_if_needed
from handlers import (
    start, help_cmd, status_cmd, subscribe_cmd, grant_cmd,
    hours_cmd, location_cmd, contact_cmd, offers_cmd,
    menu, on_button
)

def main():
    load_dotenv()
    init_db()
    seed_menu_if_needed()

    token = os.getenv("BOT_TOKEN")
    mode = os.getenv("MODE", "polling").lower()
    webhook_url = os.getenv("WEBHOOK_URL")
    port = int(os.getenv("PORT", "8080"))

    app = Application.builder().token(token).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("status", status_cmd))
    app.add_handler(CommandHandler("subscribe", subscribe_cmd))
    app.add_handler(CommandHandler("grant", grant_cmd))
    app.add_handler(CommandHandler("hours", hours_cmd))
    app.add_handler(CommandHandler("location", location_cmd))
    app.add_handler(CommandHandler("contact", contact_cmd))
    app.add_handler(CommandHandler("offers", offers_cmd))
    app.add_handler(CommandHandler("menu", menu))

    # Buttons
    app.add_handler(CallbackQueryHandler(on_button))

    if mode == "webhook":
        # Webhook for Render
        path = f"/{token}"  # simple secret path
        print(f"Starting webhook on port {port}, path {path}")
        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=token,
            webhook_url=f"{webhook_url}/{token}"
        )
    else:
        print("Starting in polling mode (local dev).")
        app.run_polling(allowed_updates=None, close_loop=False)

if __name__ == "__main__":
    main()