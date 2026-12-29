import os
from flask import Flask
from models import db, ShopSettings, Category
from backup_manager import BackupManager
from whatsapp_notifier import start_whatsapp_scheduler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
BACKUP_DIR = os.path.join(BASE_DIR, 'backups')
DB_PATH = os.path.join(DATA_DIR, 'shop.db')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)

UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads', 'products')
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'shop-manager-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max

db.init_app(app)

backup_mgr = BackupManager(DB_PATH, BACKUP_DIR, interval_hours=4)
app.config['BACKUP_MANAGER'] = backup_mgr

from blueprints import dashboard, products, sales, purchases, customers, suppliers, reports, settings, search
app.register_blueprint(dashboard.bp)
app.register_blueprint(products.bp)
app.register_blueprint(sales.bp)
app.register_blueprint(purchases.bp)
app.register_blueprint(customers.bp)
app.register_blueprint(suppliers.bp)
app.register_blueprint(reports.bp)
app.register_blueprint(settings.bp)
app.register_blueprint(search.bp)


def init_db():
    with app.app_context():
        db.create_all()
        from sqlalchemy import text, inspect
        inspector = inspect(db.engine)
        if 'shop_settings' in inspector.get_table_names():
            columns = [c['name'] for c in inspector.get_columns('shop_settings')]
            new_cols = {
                'whatsapp_number': "VARCHAR(50) DEFAULT ''",
                'whatsapp_apikey': "VARCHAR(100) DEFAULT ''",
                'whatsapp_auto_enabled': "BOOLEAN DEFAULT 0",
                'whatsapp_auto_time': "VARCHAR(10) DEFAULT '22:00'",
                'greenapi_instance_id': "VARCHAR(50) DEFAULT ''",
                'greenapi_api_url': "VARCHAR(200) DEFAULT ''",
            }
            for col, col_type in new_cols.items():
                if col not in columns:
                    db.session.execute(text(f'ALTER TABLE shop_settings ADD COLUMN {col} {col_type}'))
            db.session.commit()
        if 'products' in inspector.get_table_names():
            prod_cols = [c['name'] for c in inspector.get_columns('products')]
            if 'location' not in prod_cols:
                db.session.execute(text("ALTER TABLE products ADD COLUMN location VARCHAR(100) DEFAULT ''"))
                db.session.commit()
        if not ShopSettings.query.first():
            default_settings = ShopSettings(
                shop_name='AC & Refrigerant Spare Parts',
                currency_symbol='Rs.',
                invoice_prefix='INV',
                next_invoice_number=1,
                backup_interval_hours=4,
            )
            db.session.add(default_settings)

            default_categories = [
                'Compressors', 'Capacitors', 'Gas / Refrigerant', 'Copper Pipes',
                'Wire & Cables', 'Filters', 'Thermostats', 'Valves',
                'Motors & Fans', 'Tools & Accessories', 'Other',
            ]
            for name in default_categories:
                if not Category.query.filter_by(name=name).first():
                    db.session.add(Category(name=name))
            db.session.commit()


@app.template_filter('currency')
def currency_filter(value):
    try:
        return f'{float(value):,.0f}'
    except (ValueError, TypeError):
        return '0'


init_db()
backup_mgr.start_auto_backup()
start_whatsapp_scheduler(app)

if __name__ == '__main__':
    print('\n  Shop Manager is running!')
    print('  Open http://localhost:5000 in your browser\n')
    app.run(debug=True, host='0.0.0.0', port=5000)
