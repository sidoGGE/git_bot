import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from db import get_conn
from subscription import ensure_user, get_status, extend_subscription

ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}
PRICE_DZD = int(os.getenv("MONTHLY_PRICE_DZD", "1200"))

def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user.id, user.username)
    st = get_status(user.id)
    trial_msg = f"Free trial: {st['trial_days_left']} days left." if st["on_trial"] else "Free trial ended."
    sub_msg = f"Subscription active until {st['sub_until']}." if st["sub_until"] else "No subscription yet."
    await update.message.reply_text(
        "🍔 Welcome to QuickBite Bot!\n"
        "Browse our menu, place orders, and enjoy.\n\n"
        f"{trial_msg}\n{sub_msg}\n\n"
        "Commands:\n"
        "/menu – View menu\n"
        "/order – Start order\n"
        "/offers – Today’s offers\n"
        "/status – Subscription status\n"
        f"/subscribe – Subscribe (DA {PRICE_DZD}/month, 7 days free)\n"
        "/help – Help"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Commands:\n"
        "/menu – View menu with images\n"
        "/order – Add items to your cart and checkout\n"
        "/offers – Today’s offers\n"
        "/hours – Opening hours\n"
        "/location – Our location\n"
        "/contact – Contact info\n"
        "/status – Subscription status\n"
        "/subscribe – Subscription options\n"
        "/cancel – Cancel current action"
    )

def _guard_active(update: Update):
    user = update.effective_user
    st = get_status(user.id)
    if st["active"]:
        return None
    return ("Your free trial ended. Please subscribe with /subscribe to continue.\n"
            f"Monthly: DA {PRICE_DZD}")

async def status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    st = get_status(update.effective_user.id)
    if st["on_trial"]:
        await update.message.reply_text(f"✅ On free trial. Days left: {st['trial_days_left']}.")
    elif st["sub_until"]:
        await update.message.reply_text(f"✅ Subscribed until {st['sub_until']}.")
    else:
        await update.message.reply_text("❌ Not active. Use /subscribe to activate.")

async def subscribe_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        f"Subscribe to QuickBite Plus: DA {PRICE_DZD}/month.\n"
        "You already have a 7‑day free trial on first use.\n\n"
        "Payment options (placeholder):\n"
        "- Contact /contact for payment link\n"
        "- After payment, admin activates your sub.\n\n"
        "Admins can use /grant <days> to extend a user."
    )
    await update.message.reply_text(msg)

async def grant_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not _is_admin(user.id):
        return await update.message.reply_text("Admins only.")
    try:
        parts = update.message.text.strip().split()
        if len(parts) < 3:
            return await update.message.reply_text("Usage: /grant <user_id> <days>")
        target_id = int(parts[1])
        days = int(parts[2])
        new_until = extend_subscription(target_id, days)
        await update.message.reply_text(f"Granted {days} days to {target_id}. New expiry: {new_until}.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def hours_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Opening hours:\nMon–Sun: 10:00–23:00")

async def location_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Location: City Center, Algiers\nGoogle Maps: https://maps.google.com/")

async def contact_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Contact: +213-555-000-000\nInstagram: @quickbite\nEmail: hello@quickbite.dz")

async def offers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Today’s offers:\n- Combo: Big Classic + Fries + Coke = DA 990\n- 2x Sundae = DA 500")

# Menu browsing
async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    guard = _guard_active(update)
    if guard: return await update.message.reply_text(guard)

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM menu_items ORDER BY category")
    cats = [row[0] for row in cur.fetchall()]
    conn.close()
    if not cats:
        return await update.message.reply_text("Menu is empty.")
    kb = [[InlineKeyboardButton(text=cat, callback_data=f'cat:{cat}')] for cat in cats]
    await update.message.reply_text("Choose a category:", reply_markup=InlineKeyboardMarkup(kb))

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("cat:"):
        cat = data.split(":", 1)[1]
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, name, price, image_url FROM menu_items WHERE category=%s", (cat,))
        items = cur.fetchall()
        conn.close()
        if not items:
            return await query.edit_message_text("No items in this category.")
        # Show items one by one with Add buttons
        text = f"Category: {cat}\nSelect an item to add:"
        kb = [[InlineKeyboardButton(f"{name} (DA {price:.0f})", callback_data=f"add:{item_id}")]
              for (item_id, name, price, _) in items]
        kb.append([InlineKeyboardButton("View cart / Checkout", callback_data="cart:show")])
        await query.edit_message_text(text=text, reply_markup=InlineKeyboardMarkup(kb))

    elif data.startswith("add:"):
        item_id = int(data.split(":")[1])
        cart = context.user_data.setdefault("cart", {})
        cart[item_id] = cart.get(item_id, 0) + 1
        await query.answer("Added to cart ✅", show_alert=False)

    elif data == "cart:show":
        cart = context.user_data.get("cart", {})
        if not cart:
            return await query.edit_message_text("Your cart is empty.")
        conn = get_conn()
        cur = conn.cursor()
        ids = tuple(cart.keys())
        q = "SELECT id, name, price FROM menu_items WHERE id IN (%s)" % (",".join(["%s"]*len(ids)))
        cur.execute(q, ids)
        items = cur.fetchall()
        conn.close()
        total = 0
        lines = []
        for iid, name, price in items:
            qty = cart.get(iid, 0)
            total += price * qty
            lines.append(f"{name} x{qty} = DA {price*qty:.0f}")
        lines.append(f"\nTotal: DA {total:.0f}")
        kb = [
            [InlineKeyboardButton("Checkout", callback_data="cart:checkout")],
            [InlineKeyboardButton("Clear cart", callback_data="cart:clear")]
        ]
        await query.edit_message_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(kb))

    elif data == "cart:clear":
        context.user_data["cart"] = {}
        await query.edit_message_text("Cart cleared.")

    elif data == "cart:checkout":
        guard = _guard_active(update)
        if guard: return await query.edit_message_text(guard)
        cart = context.user_data.get("cart", {})
        if not cart:
            return await query.edit_message_text("Your cart is empty.")
        # Create order
        conn = get_conn()
        cur = conn.cursor()
        # Fetch item prices
        ids = tuple(cart.keys())
        q = "SELECT id, price FROM menu_items WHERE id IN (%s)" % (",".join(["%s"]*len(ids)))
        cur.execute(q, ids)
        prices = {iid: price for iid, price in cur.fetchall()}
        total = sum(prices[iid] * qty for iid, qty in cart.items())
        cur.execute("INSERT INTO orders (user_id, total) VALUES (%s, %s)", (update.effective_user.id, total))
        order_id = cur.lastrowid
        for iid, qty in cart.items():
            cur.execute(
                "INSERT INTO order_items (order_id, item_id, quantity, price_at) VALUES (%s, %s, %s, %s)",
                (order_id, iid, qty, prices[iid])
            )
        conn.commit()
        conn.close()
        context.user_data["cart"] = {}
        await query.edit_message_text(f"✅ Order placed! Total: DA {total:.0f}\nWe’ll contact you to confirm.")