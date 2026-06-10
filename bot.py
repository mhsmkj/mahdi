import json
import os
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
import requests

TOKEN = "8422883640:AAGSAGyB8_BLBP4h5u3Vxvny-RgnOqHewPk"
DATA_FILE = "sales.json"
API = f"https://api.telegram.org/bot{TOKEN}"

user_state = {}

def load_sales():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_sales(sales):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(sales, f, ensure_ascii=False, indent=2)

def send(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup)
    requests.post(f"{API}/sendMessage", json=data)

def send_keyboard(chat_id, text, buttons):
    keyboard = {"keyboard": buttons, "resize_keyboard": True, "one_time_keyboard": False}
    send(chat_id, text, keyboard)

def main_menu(chat_id, msg="چی کار می‌خوای بکنی؟"):
    send_keyboard(chat_id, msg, [
        ["➕ فروش جدید"],
        ["📋 لیست مشتریان", "📊 آمار و سود"],
        ["⏰ در حال انقضا"]
    ])

def fmt(p):
    return f"{int(p):,}"

def add_one_month(date_str):
    d = datetime.strptime(date_str, "%Y-%m-%d")
    return (d + relativedelta(months=1)).strftime("%Y-%m-%d")

def handle(update):
    msg = update.get("message")
    if not msg:
        return

    chat_id = msg["chat"]["id"]
    text = msg.get("text", "").strip()
    state = user_state.get(chat_id, {})

    if text in ["/start", "/menu"]:
        user_state.pop(chat_id, None)
        main_menu(chat_id, "سلام! 👋\nربات ثبت فروش VPN آماده‌ست.")
        return

    # --- فروش جدید ---
    if text == "➕ فروش جدید":
        user_state[chat_id] = {"step": "name"}
        send(chat_id, "📝 نام مشتری را بنویس:")
        return

    if state.get("step") == "name":
        user_state[chat_id] = {"step": "date", "name": text}
        send_keyboard(chat_id, f"✅ نام: {text}\n\n📅 تاریخ فروش:", [
            ["امروز (" + date.today().strftime("%Y-%m-%d") + ")"],
            ["تاریخ دیگه‌ای دارم"]
        ])
        return

    if state.get("step") == "date":
        if text.startswith("امروز"):
            sale_date = date.today().strftime("%Y-%m-%d")
        elif text == "تاریخ دیگه‌ای دارم":
            user_state[chat_id] = {**state, "step": "custom_date"}
            send(chat_id, "📅 تاریخ فروش رو بنویس (فرمت: YYYY-MM-DD)\nمثلاً: 2024-05-15")
            return
        else:
            try:
                datetime.strptime(text, "%Y-%m-%d")
                sale_date = text
            except:
                send(chat_id, "⚠️ فرمت درست نیست. مثلاً: 2024-05-15")
                return
        user_state[chat_id] = {**state, "step": "sell_price", "sale_date": sale_date}
        send_keyboard(chat_id, f"✅ تاریخ: {sale_date}\n\n💰 قیمت فروش به مشتری (تومان):", [
            ["150000", "200000", "250000"]
        ])
        return

    if state.get("step") == "custom_date":
        try:
            datetime.strptime(text, "%Y-%m-%d")
            sale_date = text
        except:
            send(chat_id, "⚠️ فرمت درست نیست. مثلاً: 2024-05-15")
            return
        user_state[chat_id] = {**state, "step": "sell_price", "sale_date": sale_date}
        send_keyboard(chat_id, f"✅ تاریخ: {sale_date}\n\n💰 قیمت فروش به مشتری (تومان):", [
            ["150000", "200000", "250000"]
        ])
        return

    if state.get("step") == "sell_price":
        try:
            sell_price = int(text.replace(",", "").replace("،", ""))
        except:
            send(chat_id, "⚠️ فقط عدد بنویس، مثلاً: 150000")
            return
        user_state[chat_id] = {**state, "step": "buy_price", "sell_price": sell_price}
        send_keyboard(chat_id, f"✅ قیمت فروش: {fmt(sell_price)} تومان\n\n🛒 هزینه خرید VPN (تومان):", [
            ["50000", "80000", "100000"]
        ])
        return

    if state.get("step") == "buy_price":
        try:
            buy_price = int(text.replace(",", "").replace("،", ""))
        except:
            send(chat_id, "⚠️ فقط عدد بنویس، مثلاً: 80000")
            return
        profit = state["sell_price"] - buy_price
        user_state[chat_id] = {**state, "step": "note", "buy_price": buy_price, "profit": profit}
        send_keyboard(chat_id,
            f"✅ هزینه خرید: {fmt(buy_price)} تومان\n"
            f"📈 سود این فروش: {fmt(profit)} تومان\n\n"
            f"📝 یادداشت (اختیاری):",
            [["بدون یادداشت"]]
        )
        return

    if state.get("step") == "note":
        note = "" if text == "بدون یادداشت" else text
        sale_date = state.get("sale_date", date.today().strftime("%Y-%m-%d"))
        exp = add_one_month(sale_date)
        sale = {
            "id": int(datetime.now().timestamp()),
            "name": state["name"],
            "sell_price": state["sell_price"],
            "buy_price": state["buy_price"],
            "profit": state["profit"],
            "date": sale_date,
            "exp_date": exp,
            "note": note,
            "status": "active"
        }
        sales = load_sales()
        sales.insert(0, sale)
        save_sales(sales)
        user_state.pop(chat_id, None)
        main_menu(chat_id,
            f"✅ فروش ثبت شد!\n\n"
            f"👤 {sale['name']}\n"
            f"💰 فروش: {fmt(sale['sell_price'])} تومان\n"
            f"🛒 خرید: {fmt(sale['buy_price'])} تومان\n"
            f"📈 سود: {fmt(sale['profit'])} تومان\n"
            f"📅 تاریخ: {sale['date']}\n"
            f"⏰ انقضا: {sale['exp_date']}"
        )
        return

    # --- لیست ---
    if text == "📋 لیست مشتریان":
        sales = load_sales()
        if not sales:
            main_menu(chat_id, "هنوز فروشی ثبت نشده!")
            return
        lines = []
        for i, s in enumerate(sales[:20], 1):
            status = "✅" if s["status"] == "active" else "❌"
            profit = s.get("profit", s.get("sell_price", s.get("price", 0)))
            lines.append(
                f"{i}. {status} <b>{s['name']}</b>\n"
                f"   💰 {fmt(s.get('sell_price', s.get('price', 0)))} ت | 📈 سود: {fmt(profit)} ت\n"
                f"   ⏰ {s['exp_date']}"
                + (f"\n   💬 {s['note']}" if s.get('note') else "")
            )
        send(chat_id, "\n\n".join(lines))
        main_menu(chat_id, "─────────────")
        return

    # --- آمار و سود ---
    if text == "📊 آمار و سود":
        sales = load_sales()
        total = len(sales)
        active = sum(1 for s in sales if s["status"] == "active")
        total_sell = sum(s.get("sell_price", s.get("price", 0)) for s in sales)
        total_buy = sum(s.get("buy_price", 0) for s in sales)
        total_profit = sum(s.get("profit", s.get("sell_price", s.get("price", 0))) for s in sales)
        send(chat_id,
            f"📊 <b>آمار فروش</b>\n\n"
            f"📦 کل فروش: {total}\n"
            f"✅ فعال: {active}\n"
            f"❌ منقضی: {total - active}\n\n"
            f"💰 کل درآمد: {fmt(total_sell)} تومان\n"
            f"🛒 کل هزینه خرید: {fmt(total_buy)} تومان\n"
            f"📈 <b>سود خالص: {fmt(total_profit)} تومان</b>"
        )
        main_menu(chat_id, "─────────────")
        return

    # --- در حال انقضا ---
    if text == "⏰ در حال انقضا":
        sales = load_sales()
        today = date.today()
        expiring = []
        for s in sales:
            if s["status"] == "active":
                try:
                    exp = datetime.strptime(s["exp_date"], "%Y-%m-%d").date()
                    days_left = (exp - today).days
                    if days_left <= 5:
                        expiring.append((s, days_left))
                except:
                    pass
        if not expiring:
            main_menu(chat_id, "✅ هیچ اشتراکی در ۵ روز آینده منقضی نمیشه!")
            return
        lines = []
        for s, d in expiring:
            if d < 0:
                label = f"⚠️ {abs(d)} روز پیش منقضی شد"
            elif d == 0:
                label = "🔴 امروز منقضی میشه!"
            else:
                label = f"🟡 {d} روز مانده"
            lines.append(f"👤 <b>{s['name']}</b>\n   {label}")
        send(chat_id, "⏰ <b>در حال انقضا:</b>\n\n" + "\n\n".join(lines))
        main_menu(chat_id, "─────────────")
        return

    main_menu(chat_id, "از منو یه گزینه انتخاب کن 👇")


def run():
    offset = 0
    print("ربات شروع به کار کرد...")
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 30}, timeout=35)
            updates = r.json().get("result", [])
            for update in updates:
                offset = update["update_id"] + 1
                handle(update)
        except Exception as e:
            print(f"خطا: {e}")

if __name__ == "__main__":
    run()
