import threading
import time
import requests
from datetime import datetime


_scheduler_thread = None
_app_ref = None


def build_low_stock_message(app):
    from models import Product, Roll
    with app.app_context():
        all_products = Product.query.filter(Product.is_active == True).all()
        out_of_stock = [p for p in all_products if p.current_stock <= 0]
        low_items = [p for p in all_products if p.is_low_stock and p.current_stock > 0]
        low_rolls = Roll.query.filter(Roll.status == 'active', Roll.remaining_length <= 5).all()

        if not out_of_stock and not low_items and not low_rolls:
            return None

        lines = ['*LOW STOCK ALERT*', '---', '']

        if out_of_stock:
            lines.append(f'*OUT OF STOCK ({len(out_of_stock)}):*')
            for p in out_of_stock:
                lines.append(f'❌ {p.name} — 0 {p.unit_type}')
            lines.append('')

        if low_items:
            lines.append(f'*RUNNING LOW ({len(low_items)}):*')
            for p in low_items:
                lines.append(f'⚠️ {p.name} — {p.current_stock} {p.unit_type} left (min: {p.min_stock_level})')
            lines.append('')

        if low_rolls:
            lines.append(f'*ROLLS LOW ({len(low_rolls)}):*')
            for r in low_rolls:
                lines.append(f'🔄 {r.product.name} Roll #{r.id} — {r.remaining_length}m left')

        return '\n'.join(lines)


def send_whatsapp(phone, apikey, message):
    try:
        url = 'https://api.callmebot.com/whatsapp.php'
        params = {'phone': phone, 'text': message, 'apikey': apikey}
        resp = requests.get(url, params=params, timeout=30)
        return resp.status_code == 200
    except Exception as e:
        print(f'[WhatsApp] Send failed: {e}')
        return False


def send_low_stock_alert(app):
    from models import ShopSettings
    with app.app_context():
        settings = ShopSettings.query.first()
        if not settings or not settings.whatsapp_number or not settings.whatsapp_apikey:
            return False
        msg = build_low_stock_message(app)
        if msg:
            return send_whatsapp(settings.whatsapp_number, settings.whatsapp_apikey, msg)
    return False


def _scheduler_loop(app):
    last_sent_date = None
    while True:
        try:
            time.sleep(60)
            with app.app_context():
                from models import ShopSettings
                settings = ShopSettings.query.first()
                if not settings or not settings.whatsapp_auto_enabled:
                    continue
                if not settings.whatsapp_number or not settings.whatsapp_apikey:
                    continue

                now = datetime.now()
                target_time = settings.whatsapp_auto_time or '22:00'
                target_hour, target_min = map(int, target_time.split(':'))

                if now.hour == target_hour and now.minute == target_min:
                    today = now.date()
                    if last_sent_date != today:
                        msg = build_low_stock_message(app)
                        if msg:
                            success = send_whatsapp(settings.whatsapp_number, settings.whatsapp_apikey, msg)
                            if success:
                                print(f'[WhatsApp] Low stock alert sent at {now.strftime("%H:%M")}')
                            else:
                                print(f'[WhatsApp] Failed to send alert at {now.strftime("%H:%M")}')
                        last_sent_date = today
        except Exception as e:
            print(f'[WhatsApp] Scheduler error: {e}')
            time.sleep(60)


def start_whatsapp_scheduler(app):
    global _scheduler_thread, _app_ref
    _app_ref = app
    _scheduler_thread = threading.Thread(target=_scheduler_loop, args=(app,), daemon=True)
    _scheduler_thread.start()
    print('[WhatsApp] Auto-notification scheduler started')
