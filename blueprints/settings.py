from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, current_app
from models import db, ShopSettings, BackupLog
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
