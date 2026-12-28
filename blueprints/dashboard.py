from flask import Blueprint, render_template
from datetime import date, timedelta
from sqlalchemy import func
from models import db, Sale, SaleItem, Purchase, Customer, Supplier, Product, Roll

bp = Blueprint('dashboard', __name__)


@bp.route('/')
def index():
    today = date.today()
    month_start = today.replace(day=1)

    today_sales = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0)).filter(Sale.date == today).scalar()
    today_purchases = db.session.query(func.coalesce(func.sum(Purchase.total_amount), 0)).filter(Purchase.date == today).scalar()
    month_sales = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0)).filter(Sale.date >= month_start).scalar()
    month_purchases = db.session.query(func.coalesce(func.sum(Purchase.total_amount), 0)).filter(Purchase.date >= month_start).scalar()

    today_sale_count = Sale.query.filter(Sale.date == today).count()
    month_sale_count = Sale.query.filter(Sale.date >= month_start).count()
    total_products = Product.query.filter_by(is_active=True).count()
    total_customers = Customer.query.count()

    total_receivable = db.session.query(func.coalesce(func.sum(Customer.balance), 0)).filter(Customer.balance > 0).scalar()
    total_payable = db.session.query(func.coalesce(func.sum(Supplier.balance), 0)).filter(Supplier.balance > 0).scalar()

    low_stock_products = Product.query.filter(Product.is_active == True, Product.is_bulk == False).all()
    low_stock_products = [p for p in low_stock_products if p.is_low_stock]

    low_stock_rolls = Roll.query.filter(Roll.status == 'active', Roll.remaining_length <= 5).all()

    recent_sales = Sale.query.order_by(Sale.created_at.desc()).limit(10).all()
    recent_purchases = Purchase.query.order_by(Purchase.created_at.desc()).limit(5).all()

    last_7_days = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        total = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0)).filter(Sale.date == d).scalar()
        last_7_days.append({'date': d.strftime('%d %b'), 'total': float(total)})

    return render_template('dashboard.html',
                           today_sales=today_sales,
                           today_purchases=today_purchases,
                           month_sales=month_sales,
                           month_purchases=month_purchases,
                           today_sale_count=today_sale_count,
                           month_sale_count=month_sale_count,
                           total_products=total_products,
                           total_customers=total_customers,
                           total_receivable=total_receivable,
                           total_payable=total_payable,
                           low_stock_products=low_stock_products,
                           low_stock_rolls=low_stock_rolls,
                           recent_sales=recent_sales,
                           recent_purchases=recent_purchases,
                           last_7_days=last_7_days)
