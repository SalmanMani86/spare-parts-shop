from flask import Blueprint, render_template, request
from datetime import date, timedelta
from sqlalchemy import func
from models import db, Sale, SaleItem, Purchase, PurchaseItem, Product, Customer, Supplier

bp = Blueprint('reports', __name__, url_prefix='/reports')


@bp.route('/')
def index():
    return render_template('reports/index.html')


@bp.route('/sales')
def sales_report():
    today = date.today()
    period = request.args.get('period', 'month')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    if not date_from:
        if period == 'today':
            date_from = str(today)
        elif period == 'week':
            date_from = str(today - timedelta(days=today.weekday()))
        elif period == 'month':
            date_from = str(today.replace(day=1))
        elif period == 'year':
            date_from = str(today.replace(month=1, day=1))
    if not date_to:
        date_to = str(today)

    sales = Sale.query.filter(Sale.date >= date_from, Sale.date <= date_to).order_by(Sale.date.desc()).all()
    total_sales = sum(s.total_amount for s in sales)
    total_cash = sum(s.total_amount for s in sales if s.payment_type == 'cash')
    total_credit = sum(s.due_amount for s in sales if s.payment_type in ('credit', 'partial'))
    sale_count = len(sales)

    daily_totals = {}
    for s in sales:
        d = str(s.date)
        daily_totals[d] = daily_totals.get(d, 0) + s.total_amount

    return render_template('reports/sales.html', sales=sales, total_sales=total_sales,
                           total_cash=total_cash, total_credit=total_credit, sale_count=sale_count,
                           daily_totals=daily_totals, date_from=date_from, date_to=date_to, period=period)


@bp.route('/profit')
def profit_report():
    today = date.today()
    date_from = request.args.get('date_from', str(today.replace(day=1)))
    date_to = request.args.get('date_to', str(today))

    sale_items = db.session.query(SaleItem).join(Sale).filter(
        Sale.date >= date_from, Sale.date <= date_to
    ).all()

    total_revenue = 0
    total_cost = 0
    product_profits = {}

    for si in sale_items:
        revenue = si.total_price
        cost = si.quantity * si.product.purchase_price
        profit = revenue - cost
        total_revenue += revenue
        total_cost += cost

        pid = si.product_id
        if pid not in product_profits:
            product_profits[pid] = {
                'name': si.product.name, 'revenue': 0, 'cost': 0, 'profit': 0, 'qty_sold': 0
            }
        product_profits[pid]['revenue'] += revenue
        product_profits[pid]['cost'] += cost
        product_profits[pid]['profit'] += profit
        product_profits[pid]['qty_sold'] += si.quantity

    total_profit = total_revenue - total_cost
    products_by_profit = sorted(product_profits.values(), key=lambda x: x['profit'], reverse=True)

    return render_template('reports/profit.html', total_revenue=total_revenue, total_cost=total_cost,
                           total_profit=total_profit, products=products_by_profit,
                           date_from=date_from, date_to=date_to)


@bp.route('/stock')
def stock_report():
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    total_value = 0
    stock_data = []
    for p in products:
        stock = p.current_stock
        value = stock * p.purchase_price
        total_value += value
        stock_data.append({
            'product': p, 'stock': stock, 'value': value,
            'selling_value': stock * p.selling_price,
        })
    return render_template('reports/stock.html', stock_data=stock_data, total_value=total_value)


@bp.route('/credit')
def credit_report():
    customers = Customer.query.filter(Customer.balance > 0).order_by(Customer.balance.desc()).all()
    total = sum(c.balance for c in customers)
    return render_template('reports/credit.html', customers=customers, total=total)


@bp.route('/supplier-dues')
def supplier_dues():
    suppliers = Supplier.query.filter(Supplier.balance > 0).order_by(Supplier.balance.desc()).all()
    total = sum(s.balance for s in suppliers)
    return render_template('reports/supplier_dues.html', suppliers=suppliers, total=total)
