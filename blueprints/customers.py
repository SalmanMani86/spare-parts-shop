from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from datetime import date, datetime
from models import db, Customer, CustomerPayment, Sale


def parse_date(s):
    if not s:
        return date.today()
    try:
        return datetime.strptime(s, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return date.today()

bp = Blueprint('customers', __name__, url_prefix='/customers')


@bp.route('/')
def index():
    search = request.args.get('search', '')
    q = Customer.query
    if search:
        q = q.filter(db.or_(
            Customer.name.ilike(f'%{search}%'),
            Customer.phone.ilike(f'%{search}%')
        ))
    customers = q.order_by(Customer.name).all()
    total_receivable = sum(c.balance for c in customers if c.balance > 0)
    return render_template('customers/list.html', customers=customers, search=search,
                           total_receivable=total_receivable)


@bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        customer = Customer(
            name=request.form['name'],
            phone=request.form.get('phone', ''),
            address=request.form.get('address', ''),
            email=request.form.get('email', ''),
        )
        db.session.add(customer)
        db.session.commit()
        flash(f'Customer "{customer.name}" added.', 'success')
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'id': customer.id, 'name': customer.name})
        return redirect(url_for('customers.index'))
    return render_template('customers/add.html')


@bp.route('/<int:id>')
def view(id):
    customer = Customer.query.get_or_404(id)
    sales = Sale.query.filter_by(customer_id=id).order_by(Sale.date.desc()).all()
    payments = CustomerPayment.query.filter_by(customer_id=id).order_by(CustomerPayment.date.desc()).all()

    ledger = []
    for s in sales:
        due_at_sale = s.total_amount - s.paid_amount
        if due_at_sale > 0:
            ledger.append({
                'date': s.date, 'type': 'sale', 'description': f'Invoice {s.invoice_number}',
                'debit': due_at_sale, 'credit': 0, 'ref_id': s.id,
            })
        if s.paid_amount > 0 and s.payment_type != 'cash':
            ledger.append({
                'date': s.date, 'type': 'payment_at_sale', 'description': f'Paid at sale {s.invoice_number}',
                'debit': 0, 'credit': s.paid_amount, 'ref_id': s.id,
            })
    for p in payments:
        ledger.append({
            'date': p.date, 'type': 'payment', 'description': p.notes or 'Payment received',
            'debit': 0, 'credit': p.amount, 'ref_id': p.id,
        })
    ledger.sort(key=lambda x: x['date'], reverse=True)

    return render_template('customers/view.html', customer=customer, ledger=ledger)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    customer = Customer.query.get_or_404(id)
    if request.method == 'POST':
        customer.name = request.form['name']
        customer.phone = request.form.get('phone', '')
        customer.address = request.form.get('address', '')
        customer.email = request.form.get('email', '')
        db.session.commit()
        flash(f'Customer "{customer.name}" updated.', 'success')
        return redirect(url_for('customers.view', id=id))
    return render_template('customers/edit.html', customer=customer)


@bp.route('/<int:id>/payment', methods=['POST'])
def add_payment(id):
    customer = Customer.query.get_or_404(id)
    amount = float(request.form['amount'])
    payment = CustomerPayment(
        customer_id=id,
        amount=amount,
        payment_method=request.form.get('payment_method', 'cash'),
        reference=request.form.get('reference', ''),
        notes=request.form.get('notes', ''),
        date=parse_date(request.form.get('date', '')),
    )
    db.session.add(payment)
    customer.balance -= amount
    db.session.commit()
    flash(f'Payment of Rs. {amount:,.0f} recorded from {customer.name}.', 'success')
    return redirect(url_for('customers.view', id=id))


@bp.route('/api/search')
def api_search():
    q = request.args.get('q', '')
    customers = Customer.query.filter(
        db.or_(Customer.name.ilike(f'%{q}%'), Customer.phone.ilike(f'%{q}%'))
    ).limit(10).all()
    return jsonify([{'id': c.id, 'name': c.name, 'phone': c.phone, 'balance': c.balance} for c in customers])
