import threading
import time
import requests
from datetime import datetime


_scheduler_thread = None

URDU_DICT = {
    'capacitor': 'کیپیسٹر', 'compressor': 'کمپریسر', 'gas': 'گیس',
    'refrigerant': 'ریفریجرنٹ', 'copper': 'تانبے', 'pipe': 'پائپ',
    'pipes': 'پائپ', 'wire': 'تار', 'wires': 'تار', 'cable': 'کیبل',
    'cables': 'کیبل', 'filter': 'فلٹر', 'filters': 'فلٹر',
    'thermostat': 'تھرموسٹیٹ', 'valve': 'والو', 'valves': 'والو',
    'motor': 'موٹر', 'motors': 'موٹر', 'fan': 'پنکھا', 'fans': 'پنکھے',
    'roll': 'رول', 'ton': 'ٹن', 'ac': 'اے سی', 'condenser': 'کنڈینسر',
    'evaporator': 'ایویپوریٹر', 'remote': 'ریموٹ', 'board': 'بورڈ',
    'sensor': 'سینسر', 'relay': 'ریلے', 'contactor': 'کنٹیکٹر',
    'pump': 'پمپ', 'coil': 'کوائل', 'tube': 'ٹیوب', 'hose': 'ہوز',
    'gauge': 'گیج', 'bracket': 'بریکٹ', 'drain': 'ڈرین',
    'welding': 'ویلڈنگ', 'torch': 'ٹارچ', 'switch': 'سوئچ',
    'plug': 'پلگ', 'socket': 'ساکٹ', 'tape': 'ٹیپ', 'bolt': 'بولٹ',
    'nut': 'نٹ', 'screw': 'سکریو', 'clamp': 'کلیمپ', 'ring': 'رنگ',
    'rubber': 'ربڑ', 'plastic': 'پلاسٹک', 'steel': 'سٹیل',
    'aluminum': 'ایلومینیم', 'brass': 'پیتل', 'iron': 'لوہا',
    'piece': 'پیس', 'meter': 'میٹر', 'feet': 'فٹ', 'kg': 'کلو',
    'liter': 'لیٹر', 'set': 'سیٹ', 'pair': 'جوڑا',
    'indoor': 'انڈور', 'outdoor': 'آؤٹ ڈور', 'unit': 'یونٹ',
    'panel': 'پینل', 'cover': 'کور', 'body': 'باڈی',
    'bearing': 'بیرنگ', 'blade': 'بلیڈ', 'regulator': 'ریگولیٹر',
    'starter': 'سٹارٹر', 'inverter': 'انورٹر', 'split': 'سپلٹ',
    'window': 'ونڈو', 'portable': 'پورٹیبل', 'standing': 'سٹینڈنگ',
    'ceiling': 'سیلنگ', 'cassette': 'کیسٹ', 'ducted': 'ڈکٹڈ',
    'mini': 'منی', 'multi': 'ملٹی', 'double': 'ڈبل', 'single': 'سنگل',
    'small': 'چھوٹا', 'big': 'بڑا', 'large': 'بڑا', 'heavy': 'بھاری',
    'light': 'ہلکا', 'new': 'نیا', 'old': 'پرانا',
    'belt': 'بیلٹ', 'belts': 'بیلٹ', 'spring': 'سپرنگ',
    'rod': 'راڈ', 'shaft': 'شافٹ', 'wheel': 'وہیل',
    'tank': 'ٹینک', 'heater': 'ہیٹر', 'cooler': 'کولر',
    'freezer': 'فریزر', 'fridge': 'فریج', 'chiller': 'چلر',
    'blower': 'بلوور', 'nozzle': 'نوزل', 'joint': 'جوائنٹ',
    'connector': 'کنیکٹر', 'adapter': 'اڈاپٹر', 'charger': 'چارجر',
}


def to_urdu(name):
    words = name.split()
    result = []
    for word in words:
        lower = word.lower().rstrip('s').rstrip(',').rstrip('.')
        if word.lower() in URDU_DICT:
            result.append(URDU_DICT[word.lower()])
        elif lower in URDU_DICT:
            result.append(URDU_DICT[lower])
        else:
            result.append(word)
    return ' '.join(result)


def build_low_stock_message(app):
    from models import Product, Roll
    with app.app_context():
        all_products = Product.query.filter(Product.is_active == True).all()
        out_of_stock = [p for p in all_products if p.current_stock <= 0]
        low_items = [p for p in all_products if p.is_low_stock and p.current_stock > 0]
        low_rolls = Roll.query.filter(Roll.status == 'active', Roll.remaining_length <= 5).all()

        if not out_of_stock and not low_items and not low_rolls:
            return None

        # --- Urdu Section (for father) ---
        lines = ['🚨 *کم اسٹاک الرٹ*', '']

        if out_of_stock:
            lines.append(f'❌ *ختم — {len(out_of_stock)} چیزیں*')
            lines.append('')
            for p in out_of_stock:
                lines.append(f'• {to_urdu(p.name)}')
                lines.append('')

        if low_items:
            lines.append(f'⚠️ *کم — {len(low_items)} چیزیں*')
            lines.append('')
            for p in low_items:
                need = max(0, int(p.min_stock_level - p.current_stock))
                lines.append(f'• {to_urdu(p.name)}')
                lines.append(f'  باقی: {p.current_stock}')
                lines.append(f'  آرڈر کریں: {need}')
                lines.append('')

        if low_rolls:
            lines.append(f'🔄 *رول کم — {len(low_rolls)}*')
            lines.append('')
            for r in low_rolls:
                lines.append(f'• {to_urdu(r.product.name)} رول #{r.id}')
                lines.append(f'  باقی: {r.remaining_length}m')
                lines.append('')

        # --- Separator ---
        lines.append('━━━━━━━━━━━━━━━')
        lines.append('')

        # --- English Section ---
        lines.append('🚨 *LOW STOCK ALERT*')
        lines.append('')

        if out_of_stock:
            lines.append(f'❌ *OUT OF STOCK — {len(out_of_stock)} items*')
            lines.append('')
            for p in out_of_stock:
                lines.append(f'• {p.name}')
                lines.append('')

        if low_items:
            lines.append(f'⚠️ *RUNNING LOW — {len(low_items)} items*')
            lines.append('')
            for p in low_items:
                need = max(0, int(p.min_stock_level - p.current_stock))
                lines.append(f'• {p.name}')
                lines.append(f'  Left: {p.current_stock}')
                lines.append(f'  Order: {need}')
                lines.append('')

        if low_rolls:
            lines.append(f'🔄 *ROLLS LOW — {len(low_rolls)}*')
            lines.append('')
            for r in low_rolls:
                lines.append(f'• {r.product.name} Roll #{r.id}')
                lines.append(f'  Left: {r.remaining_length}m')
                lines.append('')

        lines.append('— _Shop Manager_')

        return '\n'.join(lines)


def send_whatsapp(api_url, instance_id, api_token, phone, message):
    try:
        url = f'{api_url}/waInstance{instance_id}/sendMessage/{api_token}'
        chat_id = phone.replace('+', '') + '@c.us'
        data = {'chatId': chat_id, 'message': message}
        resp = requests.post(url, json=data, timeout=30)
        result = resp.json()
        return 'idMessage' in result
    except Exception as e:
        print(f'[WhatsApp] Send failed: {e}')
        return False


def send_low_stock_alert(app):
    from models import ShopSettings
    with app.app_context():
        settings = ShopSettings.query.first()
        if not settings or not settings.greenapi_instance_id or not settings.whatsapp_apikey:
            return False
        if not settings.greenapi_api_url or not settings.whatsapp_number:
            return False
        msg = build_low_stock_message(app)
        if msg:
            return send_whatsapp(settings.greenapi_api_url, settings.greenapi_instance_id,
                                settings.whatsapp_apikey, settings.whatsapp_number, msg)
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
                if not settings.greenapi_instance_id or not settings.whatsapp_apikey:
                    continue
                if not settings.greenapi_api_url or not settings.whatsapp_number:
                    continue

                now = datetime.now()
                target_time = settings.whatsapp_auto_time or '22:00'
                target_hour, target_min = map(int, target_time.split(':'))

                if now.hour == target_hour and now.minute == target_min:
                    today = now.date()
                    if last_sent_date != today:
                        msg = build_low_stock_message(app)
                        if msg:
                            success = send_whatsapp(settings.greenapi_api_url, settings.greenapi_instance_id,
                                                   settings.whatsapp_apikey, settings.whatsapp_number, msg)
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
