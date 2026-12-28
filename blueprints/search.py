from flask import Blueprint, request, jsonify, render_template
from models import db, Product, Customer, Supplier, Sale, Roll

bp = Blueprint('search', __name__, url_prefix='/search')


@bp.route('/api')
def api():
    q = request.args.get('q', '').strip()
    if len(q) < 1:
        return jsonify([])

    results = []

    products = Product.query.filter(
        Product.is_active == True,
        db.or_(
            Product.name.ilike(f'%{q}%'),
            Product.sku.ilike(f'%{q}%'),
        )
    ).limit(5).all()
    for p in products:
        results.append({
            'type': 'product', 'id': p.id,
            'title': p.name,
            'subtitle': f'Rs. {p.selling_price:,.0f} — Stock: {p.current_stock} {p.unit_type}',
            'url': f'/products/{p.id}/edit',
            'icon': 'product',
        })

    customers = Customer.query.filter(
        db.or_(
            Customer.name.ilike(f'%{q}%'),
            Customer.phone.ilike(f'%{q}%'),
        )
    ).limit(5).all()
    for c in customers:
        bal = f' — Owes Rs. {c.balance:,.0f}' if c.balance > 0 else ''
        results.append({
            'type': 'customer', 'id': c.id,
            'title': c.name,
            'subtitle': f'{c.phone or "No phone"}{bal}',
            'url': f'/customers/{c.id}',
            'icon': 'customer',
        })

    suppliers = Supplier.query.filter(
        db.or_(
            Supplier.name.ilike(f'%{q}%'),
            Supplier.phone.ilike(f'%{q}%'),
        )
    ).limit(3).all()
    for s in suppliers:
        results.append({
            'type': 'supplier', 'id': s.id,
            'title': s.name,
            'subtitle': f'{s.phone or "No phone"}',
            'url': f'/suppliers/{s.id}',
            'icon': 'supplier',
        })

    sales = Sale.query.filter(
        Sale.invoice_number.ilike(f'%{q}%')
    ).limit(3).all()
    for s in sales:
        results.append({
            'type': 'sale', 'id': s.id,
            'title': s.invoice_number,
            'subtitle': f'{s.customer_name} — Rs. {s.total_amount:,.0f}',
            'url': f'/sales/{s.id}',
            'icon': 'sale',
        })

    return jsonify(results)
