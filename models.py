from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date

db = SQLAlchemy()


class ShopSettings(db.Model):
    __tablename__ = 'shop_settings'
    id = db.Column(db.Integer, primary_key=True)
    shop_name = db.Column(db.String(200), default='My Shop')
    address = db.Column(db.Text, default='')
    phone = db.Column(db.String(50), default='')
    email = db.Column(db.String(100), default='')
    currency_symbol = db.Column(db.String(10), default='Rs.')
    invoice_prefix = db.Column(db.String(10), default='INV')
    next_invoice_number = db.Column(db.Integer, default=1)
    backup_interval_hours = db.Column(db.Integer, default=4)
    backup_folder = db.Column(db.String(500), default='')
    whatsapp_number = db.Column(db.String(50), default='')
    whatsapp_apikey = db.Column(db.String(100), default='')
    whatsapp_auto_enabled = db.Column(db.Boolean, default=False)
    whatsapp_auto_time = db.Column(db.String(10), default='22:00')
    greenapi_instance_id = db.Column(db.String(50), default='')
    greenapi_api_url = db.Column(db.String(200), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)


class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)
    products = db.relationship('Product', backref='category', lazy=True)


class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    sku = db.Column(db.String(50), default='')
    location = db.Column(db.String(100), default='')
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    unit_type = db.Column(db.String(20), default='piece')  # piece, meter, kg, liter, feet
    purchase_price = db.Column(db.Float, default=0)
    selling_price = db.Column(db.Float, default=0)
    stock_quantity = db.Column(db.Float, default=0)  # for piece items
    min_stock_level = db.Column(db.Float, default=5)
    image = db.Column(db.String(300), default='')
    is_bulk = db.Column(db.Boolean, default=False)  # True for wire, pipe (sold by cutting)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    rolls = db.relationship('Roll', backref='product', lazy=True)
    sale_items = db.relationship('SaleItem', backref='product', lazy=True)
    purchase_items = db.relationship('PurchaseItem', backref='product', lazy=True)

    @property
    def current_stock(self):
        if self.is_bulk:
            return sum(r.remaining_length for r in self.rolls if r.status == 'active')
        return self.stock_quantity

    @property
    def is_low_stock(self):
        return self.current_stock <= self.min_stock_level


class Roll(db.Model):
    __tablename__ = 'rolls'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    batch_label = db.Column(db.String(100), default='')
    total_length = db.Column(db.Float, nullable=False)
    remaining_length = db.Column(db.Float, nullable=False)
    purchase_price_per_unit = db.Column(db.Float, default=0)
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchases.id'), nullable=True)
    status = db.Column(db.String(20), default='active')  # active, finished
    created_at = db.Column(db.DateTime, default=datetime.now)

    cuts = db.relationship('RollCut', backref='roll', lazy=True)


class RollCut(db.Model):
    __tablename__ = 'roll_cuts'
    id = db.Column(db.Integer, primary_key=True)
    roll_id = db.Column(db.Integer, db.ForeignKey('rolls.id'), nullable=False)
    sale_item_id = db.Column(db.Integer, db.ForeignKey('sale_items.id'), nullable=True)
    length_cut = db.Column(db.Float, nullable=False)
    remaining_after = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.now)
    note = db.Column(db.Text, default='')


class Customer(db.Model):
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(50), default='')
    address = db.Column(db.Text, default='')
    email = db.Column(db.String(100), default='')
    balance = db.Column(db.Float, default=0)  # positive = customer owes us
    created_at = db.Column(db.DateTime, default=datetime.now)

    sales = db.relationship('Sale', backref='customer', lazy=True)
    payments = db.relationship('CustomerPayment', backref='customer', lazy=True)


class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(50), default='')
    address = db.Column(db.Text, default='')
    email = db.Column(db.String(100), default='')
    balance = db.Column(db.Float, default=0)  # positive = we owe supplier
    created_at = db.Column(db.DateTime, default=datetime.now)

    purchases = db.relationship('Purchase', backref='supplier', lazy=True)
    payments = db.relationship('SupplierPayment', backref='supplier', lazy=True)


class Sale(db.Model):
    __tablename__ = 'sales'
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=True)
    payment_type = db.Column(db.String(20), default='cash')  # cash, credit, partial
    subtotal = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, default=0)
    paid_amount = db.Column(db.Float, default=0)
    notes = db.Column(db.Text, default='')
    date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.now)

    items = db.relationship('SaleItem', backref='sale', lazy=True, cascade='all, delete-orphan')

    @property
    def due_amount(self):
        return self.total_amount - self.paid_amount

    @property
    def customer_name(self):
        if self.customer:
            return self.customer.name
        return 'Walk-in Customer'


class SaleItem(db.Model):
    __tablename__ = 'sale_items'
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    roll_id = db.Column(db.Integer, db.ForeignKey('rolls.id'), nullable=True)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)

    roll = db.relationship('Roll', backref='sale_items_ref')
    cuts = db.relationship('RollCut', backref='sale_item', lazy=True)


class Purchase(db.Model):
    __tablename__ = 'purchases'
    id = db.Column(db.Integer, primary_key=True)
    reference_number = db.Column(db.String(100), default='')
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=True)
    total_amount = db.Column(db.Float, default=0)
    paid_amount = db.Column(db.Float, default=0)
    notes = db.Column(db.Text, default='')
    date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.now)

    items = db.relationship('PurchaseItem', backref='purchase', lazy=True, cascade='all, delete-orphan')

    @property
    def due_amount(self):
        return self.total_amount - self.paid_amount

    @property
    def supplier_name(self):
        if self.supplier:
            return self.supplier.name
        return 'Unknown Supplier'


class PurchaseItem(db.Model):
    __tablename__ = 'purchase_items'
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchases.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)


class CustomerPayment(db.Model):
    __tablename__ = 'customer_payments'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='cash')
    reference = db.Column(db.String(100), default='')
    notes = db.Column(db.Text, default='')
    date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.now)


class SupplierPayment(db.Model):
    __tablename__ = 'supplier_payments'
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='cash')
    reference = db.Column(db.String(100), default='')
    notes = db.Column(db.Text, default='')
    date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.now)


class BackupLog(db.Model):
    __tablename__ = 'backup_logs'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(300), nullable=False)
    file_size = db.Column(db.Integer, default=0)
    backup_type = db.Column(db.String(20), default='manual')  # auto, manual
    created_at = db.Column(db.DateTime, default=datetime.now)
