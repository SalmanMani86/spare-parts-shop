from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import date, datetime
from models import db, Purchase, PurchaseItem, Product, Roll, Supplier


def parse_date(s):
    if not s:
        return date.today()
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return date.today()

bp = Blueprint('purchases', __name__, url_prefix='/purchases')


@bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    purchases = Purchase.query.order_by(Purchase.created_at.desc()).paginate(page=page, per_page=25)
    return render_template('purchases/list.html', purchases=purchases)


@bp.route('/new', methods=['GET', 'POST'])
def new():
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id') or None
        reference = request.form.get('reference_number', '')
        paid_amount = float(request.form.get('paid_amount', 0))
        notes = request.form.get('notes', '')
        purchase = Purchase(
            reference_number=reference,
            supplier_id=supplier_id,
            paid_amount=paid_amount,
            notes=notes,
            date=parse_date(request.form.get('date', '')),
        )
        db.session.add(purchase)
        db.session.flush()

        total = 0
        idx = 0
        while f'items[{idx}][product_id]' in request.form:
            product_id = int(request.form[f'items[{idx}][product_id]'])
            qty = float(request.form[f'items[{idx}][quantity]'])
            unit_price = float(request.form[f'items[{idx}][unit_price]'])
            item_total = qty * unit_price

            pi = PurchaseItem(
                purchase_id=purchase.id,
                product_id=product_id,
                quantity=qty,
                unit_price=unit_price,
                total_price=item_total,
            )
            db.session.add(pi)

            product = Product.query.get(product_id)
            if product:
                if product.is_bulk:
                    roll = Roll(
                        product_id=product.id,
                        batch_label=request.form.get(f'items[{idx}][roll_label]', f'Roll - {date.today()}'),
                        total_length=qty,
                        remaining_length=qty,
                        purchase_price_per_unit=unit_price,
                        purchase_id=purchase.id,
                    )
                    db.session.add(roll)
                else:
                    product.stock_quantity += qty
                product.purchase_price = unit_price

            total += item_total
            idx += 1

        purchase.total_amount = total

        if supplier_id:
            supplier = Supplier.query.get(supplier_id)
            due = total - paid_amount
            if due > 0:
                supplier.balance += due

        db.session.commit()
        flash(f'Purchase recorded. Total: Rs. {total:,.0f}', 'success')
        return redirect(url_for('purchases.index'))

    suppliers = Supplier.query.order_by(Supplier.name).all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template('purchases/new.html', suppliers=suppliers, products=products)


@bp.route('/<int:id>')
def view(id):
    purchase = Purchase.query.get_or_404(id)
    return render_template('purchases/view.html', purchase=purchase)


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    purchase = Purchase.query.get_or_404(id)
    for item in purchase.items:
        product = Product.query.get(item.product_id)
        if product:
            if product.is_bulk:
                rolls = Roll.query.filter_by(purchase_id=purchase.id, product_id=product.id).all()
                for r in rolls:
                    db.session.delete(r)
            else:
                product.stock_quantity -= item.quantity

    if purchase.supplier_id and purchase.due_amount > 0:
        supplier = Supplier.query.get(purchase.supplier_id)
        supplier.balance -= purchase.due_amount

    db.session.delete(purchase)
    db.session.commit()
    flash('Purchase deleted and stock adjusted.', 'success')
    return redirect(url_for('purchases.index'))
