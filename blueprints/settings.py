from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, current_app, jsonify
from models import db, ShopSettings, BackupLog
from whatsapp_notifier import send_low_stock_alert, build_low_stock_message, send_whatsapp
import os

bp = Blueprint('settings', __name__, url_prefix='/settings')


@bp.route('/', methods=['GET', 'POST'])
def index():
    settings = ShopSettings.query.first()
    if request.method == 'POST':
        settings.shop_name = request.form.get('shop_name', settings.shop_name)
        settings.address = request.form.get('address', settings.address)
        settings.phone = request.form.get('phone', settings.phone)
        settings.email = request.form.get('email', settings.email)
        settings.currency_symbol = request.form.get('currency_symbol', settings.currency_symbol)
        settings.invoice_prefix = request.form.get('invoice_prefix', settings.invoice_prefix)
        settings.backup_interval_hours = int(request.form.get('backup_interval_hours', 4))
        settings.backup_folder = request.form.get('backup_folder', settings.backup_folder)
        db.session.commit()
        flash('Settings saved.', 'success')
        return redirect(url_for('settings.index'))
    return render_template('settings/shop.html', settings=settings)


@bp.route('/backup')
def backup_page():
    backup_mgr = current_app.config.get('BACKUP_MANAGER')
    backups = backup_mgr.list_backups() if backup_mgr else []
    return render_template('settings/backup.html', backups=backups)


@bp.route('/backup/create', methods=['POST'])
def create_backup():
    backup_mgr = current_app.config.get('BACKUP_MANAGER')
    if backup_mgr:
        result = backup_mgr.create_backup(backup_type='manual')
        if result:
            log = BackupLog(
                filename=result['filename'],
                file_size=result['file_size'],
                backup_type='manual',
            )
            db.session.add(log)
            db.session.commit()
            flash(f'Backup created: {result["filename"]}', 'success')
        else:
            flash('Backup failed.', 'error')
    return redirect(url_for('settings.backup_page'))


@bp.route('/backup/download/<filename>')
def download_backup(filename):
    backup_mgr = current_app.config.get('BACKUP_MANAGER')
    if backup_mgr:
        path = os.path.join(backup_mgr.backup_dir, filename)
        if os.path.exists(path):
            return send_file(path, as_attachment=True, download_name=filename)
    flash('Backup file not found.', 'error')
    return redirect(url_for('settings.backup_page'))


@bp.route('/backup/restore/<filename>', methods=['POST'])
def restore_backup(filename):
    backup_mgr = current_app.config.get('BACKUP_MANAGER')
    if backup_mgr:
        if backup_mgr.restore_backup(filename):
            flash(f'Database restored from {filename}. Please restart the application.', 'success')
        else:
            flash('Restore failed.', 'error')
    return redirect(url_for('settings.backup_page'))


@bp.route('/whatsapp', methods=['GET', 'POST'])
def whatsapp():
    settings = ShopSettings.query.first()
    if request.method == 'POST':
        settings.greenapi_instance_id = request.form.get('instance_id', '').strip()
        settings.greenapi_api_url = request.form.get('api_url', '').strip().rstrip('/')
        settings.whatsapp_apikey = request.form.get('api_token', '').strip()
        settings.whatsapp_number = request.form.get('phone_number', '').strip()
        settings.whatsapp_auto_enabled = request.form.get('whatsapp_auto_enabled') == 'on'
        settings.whatsapp_auto_time = request.form.get('whatsapp_auto_time', '22:00')
        db.session.commit()
        flash('WhatsApp settings saved.', 'success')
        return redirect(url_for('settings.whatsapp'))
    return render_template('settings/whatsapp.html', settings=settings)


@bp.route('/whatsapp/test', methods=['POST'])
def whatsapp_test():
    settings = ShopSettings.query.first()
    if not settings or not settings.greenapi_instance_id or not settings.whatsapp_apikey:
        return jsonify({'error': 'Configure Green API settings first'}), 400
    if not settings.greenapi_api_url or not settings.whatsapp_number:
        return jsonify({'error': 'Configure API URL and phone number first'}), 400
    msg = build_low_stock_message(current_app._get_current_object())
    if not msg:
        msg = '✅ *Shop Manager Test*\nWhatsApp alerts are working! No low stock items right now.'
    success = send_whatsapp(settings.greenapi_api_url, settings.greenapi_instance_id,
                           settings.whatsapp_apikey, settings.whatsapp_number, msg)
    if success:
        return jsonify({'success': True, 'message': 'Alert sent to your WhatsApp!'})
    return jsonify({'error': 'Failed to send. Check your Green API settings.'}), 400


@bp.route('/whatsapp/send-now', methods=['POST'])
def whatsapp_send_now():
    settings = ShopSettings.query.first()
    if not settings or not settings.greenapi_instance_id or not settings.whatsapp_apikey:
        flash('Configure WhatsApp settings first.', 'error')
        return redirect(url_for('settings.whatsapp'))
    success = send_low_stock_alert(current_app._get_current_object())
    if success:
        flash('Low stock alert sent to your WhatsApp!', 'success')
    else:
        flash('No low stock items to report, or send failed.', 'warning')
    return redirect(request.referrer or url_for('products.low_stock'))
