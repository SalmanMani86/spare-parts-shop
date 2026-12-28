from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from datetime import date
from models import db, Sale, SaleItem, Product, Roll, RollCut, Customer, ShopSettings

bp = Blueprint('sales', __name__, url_prefix='/sales')


def generate_invoice_number():
    settings = ShopSettings.query.first()
    num = settings.next_invoice_number
    invoice = f'{settings.invoice_prefix}-{num:06d}'
    settings.next_invoice_number = num + 1
    db.session.commit()
    return invoice


@bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    search = request.args.get('search', '')

    q = Sale.query
    if date_from:
        q = q.filter(Sale.date >= date_from)
    if date_to:
        q = q.filter(Sale.date <= date_to)
    if search:
        q = q.filter(
            db.or_(
                Sale.invoice_number.ilike(f'%{search}%'),
                Sale.customer.has(Customer.name.ilike(f'%{search}%'))
            )
        )
    sales = q.order_by(Sale.created_at.desc()).paginate(page=page, per_page=25)
    return render_template('sales/list.html', sales=sales, date_from=date_from, date_to=date_to, search=search)


@bp.route('/new', methods=['GET', 'POST'])
def new():
    if request.method == 'POST':
        data = request.get_json()
        customer_id = data.get('customer_id') or None
        payment_type = data.get('payment_type', 'cash')
        discount = float(data.get('discount', 0))
        paid_amount = float(data.get('paid_amount', 0))
        notes = data.get('notes', '')
        items_data = data.get('items', [])

        if not items_data:
            return jsonify({'error': 'No items added'}), 400

        invoice_number = generate_invoice_number()
        subtotal = 0
        sale_items = []

        for item in items_data:
            product = Product.query.get(item['product_id'])
            if not product:
                return jsonify({'error': f'Product not found'}), 400

            qty = float(item['quantity'])
            unit_price = float(item['unit_price'])
            total_price = qty * unit_price

            sale_item = SaleItem(
                product_id=product.id,
                quantity=qty,
                unit_price=unit_price,
                total_price=total_price,
            )

            if product.is_bulk:
                roll_id = item.get('roll_id')
                if roll_id:
                    roll = Roll.query.get(roll_id)
                    if roll and roll.remaining_length >= qty:
                        sale_item.roll_id = roll.id
                        roll.remaining_length -= qty
                        if roll.remaining_length <= 0:
                            roll.status = 'finished'
                        cut = RollCut(
                            roll_id=roll.id,
                            length_cut=qty,
                            remaining_after=roll.remaining_length,
                        )
                        db.session.add(cut)
                    else:
                        return jsonify({'error': f'Not enough length in roll for {product.name}'}), 400
                else:
                    active_rolls = Roll.query.filter_by(product_id=product.id, status='active').order_by(Roll.created_at).all()
                    remaining = qty
                    for roll in active_rolls:
                        if remaining <= 0:
                            break
                        can_cut = min(remaining, roll.remaining_length)
                        roll.remaining_length -= can_cut
                        if roll.remaining_length <= 0:
                            roll.status = 'finished'
                        cut = RollCut(
                            roll_id=roll.id,
                            length_cut=can_cut,
                            remaining_after=roll.remaining_length,
                        )
                        db.session.add(cut)
                        remaining -= can_cut
                    if remaining > 0:
                        return jsonify({'error': f'Not enough stock for {product.name}'}), 400
            else:
                if product.stock_quantity < qty:
                    return jsonify({'error': f'Not enough stock for {product.name} (have {product.stock_quantity})'}), 400
                product.stock_quantity -= qty

            subtotal += total_price
            sale_items.append(sale_item)

        total_amount = subtotal - discount

        if payment_type == 'credit' and not customer_id:
            return jsonify({'error': 'Select a customer for credit sale'}), 400

        sale = Sale(
            invoice_number=invoice_number,
            customer_id=customer_id,
            payment_type=payment_type,
            subtotal=subtotal,
            discount=discount,
            total_amount=total_amount,
            paid_amount=paid_amount,
            notes=notes,
            date=date.today(),
        )
        db.session.add(sale)
        db.session.flush()

        for si in sale_items:
            si.sale_id = sale.id
            db.session.add(si)

        if payment_type in ('credit', 'partial') and customer_id:
            customer = Customer.query.get(customer_id)
            due = total_amount - paid_amount
            if due > 0:
                customer.balance += due

        db.session.commit()
        return jsonify({'success': True, 'sale_id': sale.id, 'invoice_number': invoice_number})

    customers = Customer.query.order_by(Customer.name).all()
    return render_template('sales/new.html', customers=customers)


@bp.route('/<int:id>')
def view(id):
    sale = Sale.query.get_or_404(id)
    settings = ShopSettings.query.first()
    return render_template('sales/view.html', sale=sale, settings=settings)


@bp.route('/<int:id>/invoice')
def invoice(id):
    sale = Sale.query.get_or_404(id)
    settings = ShopSettings.query.first()
    return render_template('sales/invoice.html', sale=sale, settings=settings)


@bp.route('/<int:id>/return', methods=['POST'])
def return_item(id):
    sale = Sale.query.get_or_404(id)
    item_id = request.form.get('item_id', type=int)
    return_qty = float(request.form.get('return_qty', 0))

    if not item_id or return_qty <= 0:
        flash('Invalid return details.', 'error')
        return redirect(url_for('sales.view', id=id))

    sale_item = SaleItem.query.get(item_id)
    if not sale_item or sale_item.sale_id != sale.id:
        flash('Item not found in this sale.', 'error')
        return redirect(url_for('sales.view', id=id))

    if return_qty > sale_item.quantity:
        flash(f'Cannot return more than sold ({sale_item.quantity}).', 'error')
        return redirect(url_for('sales.view', id=id))

    product = Product.query.get(sale_item.product_id)
    refund_amount = return_qty * sale_item.unit_price

    if product.is_bulk and sale_item.roll_id:
        roll = Roll.query.get(sale_item.roll_id)
        if roll:
            roll.remaining_length += return_qty
            if roll.status == 'finished':
                roll.status = 'active'
    elif not product.is_bulk:
        product.stock_quantity += return_qty

    sale_item.quantity -= return_qty
    sale_item.total_price = sale_item.quantity * sale_item.unit_price

    sale.subtotal -= refund_amount
    sale.total_amount = sale.subtotal - sale.discount
    if sale.total_amount < 0:
        sale.total_amount = 0

    if sale.customer_id and sale.payment_type in ('credit', 'partial'):
        customer = Customer.query.get(sale.customer_id)
        refund_from_due = min(refund_amount, sale.due_amount + refund_amount)
        old_due = sale.total_amount + refund_amount - sale.paid_amount
        new_due = sale.total_amount - sale.paid_amount
        if old_due > 0:
            balance_reduction = min(refund_amount, old_due)
            customer.balance -= balance_reduction

    if sale_item.quantity <= 0:
        db.session.delete(sale_item)

    db.session.commit()
    flash(f'Return processed: {return_qty} x {product.name}. Rs. {refund_amount:,.0f} adjusted.', 'success')
    return redirect(url_for('sales.view', id=id))


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    sale = Sale.query.get_or_404(id)
    for item in sale.items:
        product = Product.query.get(item.product_id)
        if product.is_bulk and item.roll_id:
            roll = Roll.query.get(item.roll_id)
            if roll:
                roll.remaining_length += item.quantity
                if roll.status == 'finished':
                    roll.status = 'active'
        elif not product.is_bulk:
            product.stock_quantity += item.quantity

    if sale.customer_id and sale.due_amount > 0:
        customer = Customer.query.get(sale.customer_id)
        customer.balance -= sale.due_amount

    db.session.delete(sale)
    db.session.commit()
    flash('Sale deleted and stock restored.', 'success')
    return redirect(url_for('sales.index'))
