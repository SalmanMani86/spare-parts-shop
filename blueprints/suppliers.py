from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import date, datetime
from models import db, Supplier, SupplierPayment, Purchase


def parse_date(s):
    if not s:
        return date.today()
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return date.today()

bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')


@bp.route('/')
def index():
    search = request.args.get('search', '')
    q = Supplier.query
    if search:
        q = q.filter(db.or_(
            Supplier.name.ilike(f'%{search}%'),
            Supplier.phone.ilike(f'%{search}%')
        ))
    suppliers = q.order_by(Supplier.name).all()
    total_payable = sum(s.balance for s in suppliers if s.balance > 0)
    return render_template('suppliers/list.html', suppliers=suppliers, search=search,
                           total_payable=total_payable)


@bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        supplier = Supplier(
            name=request.form['name'],
            phone=request.form.get('phone', ''),
            address=request.form.get('address', ''),
            email=request.form.get('email', ''),
        )
        db.session.add(supplier)
        db.session.commit()
        flash(f'Supplier "{supplier.name}" added.', 'success')
        return redirect(url_for('suppliers.index'))
    return render_template('suppliers/add.html')


@bp.route('/<int:id>')
def view(id):
    supplier = Supplier.query.get_or_404(id)
    purchases = Purchase.query.filter_by(supplier_id=id).order_by(Purchase.date.desc()).all()
    payments = SupplierPayment.query.filter_by(supplier_id=id).order_by(SupplierPayment.date.desc()).all()

    ledger = []
    for p in purchases:
        due_at_purchase = p.total_amount - p.paid_amount
        if due_at_purchase > 0:
            ledger.append({
                'date': p.date, 'type': 'purchase',
                'description': f'Purchase {p.reference_number or f"#{p.id}"}',
                'debit': 0, 'credit': due_at_purchase, 'ref_id': p.id,
            })
        if p.paid_amount > 0:
            ledger.append({
                'date': p.date, 'type': 'payment_at_purchase',
                'description': f'Paid at purchase {p.reference_number or f"#{p.id}"}',
                'debit': p.paid_amount, 'credit': 0, 'ref_id': p.id,
            })
    for p in payments:
        ledger.append({
            'date': p.date, 'type': 'payment',
            'description': p.notes or 'Payment made',
            'debit': p.amount, 'credit': 0, 'ref_id': p.id,
        })
    ledger.sort(key=lambda x: x['date'], reverse=True)

    return render_template('suppliers/view.html', supplier=supplier, ledger=ledger)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    supplier = Supplier.query.get_or_404(id)
    if request.method == 'POST':
        supplier.name = request.form['name']
        supplier.phone = request.form.get('phone', '')
        supplier.address = request.form.get('address', '')
        supplier.email = request.form.get('email', '')
        db.session.commit()
        flash(f'Supplier "{supplier.name}" updated.', 'success')
        return redirect(url_for('suppliers.view', id=id))
    return render_template('suppliers/edit.html', supplier=supplier)


@bp.route('/<int:id>/payment', methods=['POST'])
def add_payment(id):
    supplier = Supplier.query.get_or_404(id)
    amount = float(request.form['amount'])
    payment = SupplierPayment(
        supplier_id=id,
        amount=amount,
        payment_method=request.form.get('payment_method', 'cash'),
        reference=request.form.get('reference', ''),
        notes=request.form.get('notes', ''),
        date=parse_date(request.form.get('date', '')),
    )
    db.session.add(payment)
    supplier.balance -= amount
    db.session.commit()
    flash(f'Payment of Rs. {amount:,.0f} recorded to {supplier.name}.', 'success')
    return redirect(url_for('suppliers.view', id=id))
