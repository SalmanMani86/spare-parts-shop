import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from werkzeug.utils import secure_filename
from models import db, Product, Category, Roll, ShopSettings

bp = Blueprint('products', __name__, url_prefix='/products')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_product_image(file):
    if file and file.filename and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f'{uuid.uuid4().hex}.{ext}'
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return ''


@bp.route('/')
def index():
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '')
    q = Product.query.filter(Product.is_active == True)
    if category_id:
        q = q.filter(Product.category_id == category_id)
    if search:
        q = q.filter(Product.name.ilike(f'%{search}%'))
    products = q.order_by(Product.name).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template('products/list.html', products=products, categories=categories,
                           selected_category=category_id, search=search)


@bp.route('/low-stock')
def low_stock():
    all_products = Product.query.filter(Product.is_active == True).order_by(Product.name).all()
    low_items = [p for p in all_products if p.is_low_stock and p.current_stock > 0]
    out_of_stock = [p for p in all_products if p.current_stock <= 0]
    low_rolls = Roll.query.filter(Roll.status == 'active', Roll.remaining_length <= 5).all()
    settings = ShopSettings.query.first()
    shop_phone = settings.phone if settings else ''
    return render_template('products/low_stock.html',
                           low_items=low_items, out_of_stock=out_of_stock,
                           low_rolls=low_rolls, shop_phone=shop_phone)


@bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        image_filename = save_product_image(request.files.get('image'))
        product = Product(
            name=request.form['name'],
            sku=request.form.get('sku', ''),
            category_id=request.form.get('category_id') or None,
            unit_type=request.form['unit_type'],
            purchase_price=float(request.form.get('purchase_price', 0)),
            selling_price=float(request.form.get('selling_price', 0)),
            stock_quantity=float(request.form.get('stock_quantity', 0)),
            min_stock_level=float(request.form.get('min_stock_level', 5)),
            is_bulk=request.form.get('unit_type') in ('meter', 'feet'),
            image=image_filename,
        )
        db.session.add(product)
        db.session.commit()

        if product.is_bulk and float(request.form.get('initial_roll_length', 0)) > 0:
            roll = Roll(
                product_id=product.id,
                batch_label=request.form.get('roll_label', 'Roll 1'),
                total_length=float(request.form['initial_roll_length']),
                remaining_length=float(request.form['initial_roll_length']),
                purchase_price_per_unit=product.purchase_price,
            )
            db.session.add(roll)
            db.session.commit()

        flash(f'Product "{product.name}" added.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.order_by(Category.name).all()
    return render_template('products/add.html', categories=categories)


@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        product.name = request.form['name']
        product.sku = request.form.get('sku', '')
        product.category_id = request.form.get('category_id') or None
        product.unit_type = request.form['unit_type']
        product.purchase_price = float(request.form.get('purchase_price', 0))
        product.selling_price = float(request.form.get('selling_price', 0))
        product.min_stock_level = float(request.form.get('min_stock_level', 5))
        product.is_bulk = request.form.get('unit_type') in ('meter', 'feet')
        if not product.is_bulk:
            product.stock_quantity = float(request.form.get('stock_quantity', product.stock_quantity))
        new_image = save_product_image(request.files.get('image'))
        if new_image:
            if product.image:
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image)
                if os.path.exists(old_path):
                    os.remove(old_path)
            product.image = new_image
        if request.form.get('remove_image') == '1' and product.image:
            old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image)
            if os.path.exists(old_path):
                os.remove(old_path)
            product.image = ''
        db.session.commit()
        flash(f'Product "{product.name}" updated.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.order_by(Category.name).all()
    rolls = Roll.query.filter_by(product_id=id).order_by(Roll.created_at.desc()).all() if product.is_bulk else []
    return render_template('products/edit.html', product=product, categories=categories, rolls=rolls)


@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    product = Product.query.get_or_404(id)
    product.is_active = False
    db.session.commit()
    flash(f'Product "{product.name}" removed.', 'success')
    return redirect(url_for('products.index'))


@bp.route('/<int:id>/adjust-stock', methods=['POST'])
def adjust_stock(id):
    product = Product.query.get_or_404(id)
    if product.is_bulk:
        flash('Use roll management for bulk items.', 'warning')
        return redirect(url_for('products.edit', id=id))
    new_qty = float(request.form.get('new_quantity', product.stock_quantity))
    reason = request.form.get('reason', '')
    old_qty = product.stock_quantity
    product.stock_quantity = new_qty
    db.session.commit()
    flash(f'Stock adjusted: {old_qty} → {new_qty} {product.unit_type}. {reason}', 'success')
    return redirect(url_for('products.edit', id=id))


@bp.route('/<int:id>/add-roll', methods=['POST'])
def add_roll(id):
    product = Product.query.get_or_404(id)
    roll = Roll(
        product_id=product.id,
        batch_label=request.form.get('batch_label', ''),
        total_length=float(request.form['total_length']),
        remaining_length=float(request.form['total_length']),
        purchase_price_per_unit=float(request.form.get('price_per_unit', product.purchase_price)),
    )
    db.session.add(roll)
    db.session.commit()
    flash(f'Roll added to "{product.name}".', 'success')
    return redirect(url_for('products.edit', id=id))


@bp.route('/rolls/<int:roll_id>/finish', methods=['POST'])
def finish_roll(roll_id):
    roll = Roll.query.get_or_404(roll_id)
    roll.status = 'finished'
    db.session.commit()
    flash('Roll marked as finished.', 'success')
    return redirect(url_for('products.edit', id=roll.product_id))


# Categories
@bp.route('/categories', methods=['GET', 'POST'])
def categories():
    if request.method == 'POST':
        name = request.form['name'].strip()
        if name:
            existing = Category.query.filter_by(name=name).first()
            if not existing:
                db.session.add(Category(name=name, description=request.form.get('description', '')))
                db.session.commit()
                flash(f'Category "{name}" added.', 'success')
            else:
                flash(f'Category "{name}" already exists.', 'warning')
        return redirect(url_for('products.categories'))
    cats = Category.query.order_by(Category.name).all()
    return render_template('products/categories.html', categories=cats)


@bp.route('/categories/<int:id>/edit', methods=['POST'])
def edit_category(id):
    cat = Category.query.get_or_404(id)
    new_name = request.form.get('name', '').strip()
    if new_name and new_name != cat.name:
        existing = Category.query.filter(Category.name == new_name, Category.id != id).first()
        if existing:
            flash(f'Category "{new_name}" already exists.', 'warning')
        else:
            cat.name = new_name
            cat.description = request.form.get('description', cat.description)
            db.session.commit()
            flash(f'Category updated to "{new_name}".', 'success')
    return redirect(url_for('products.categories'))


@bp.route('/categories/<int:id>/delete', methods=['POST'])
def delete_category(id):
    cat = Category.query.get_or_404(id)
    Product.query.filter_by(category_id=id).update({'category_id': None})
    db.session.delete(cat)
    db.session.commit()
    flash(f'Category "{cat.name}" deleted.', 'success')
    return redirect(url_for('products.categories'))


# API endpoints for sales form
@bp.route('/api/search')
def api_search():
    q = request.args.get('q', '')
    products = Product.query.filter(
        Product.is_active == True,
        Product.name.ilike(f'%{q}%')
    ).limit(20).all()
    result = []
    for p in products:
        item = {
            'id': p.id, 'name': p.name, 'sku': p.sku,
            'unit_type': p.unit_type, 'selling_price': p.selling_price,
            'purchase_price': p.purchase_price,
            'is_bulk': p.is_bulk, 'stock': p.current_stock,
            'image': f'/static/uploads/products/{p.image}' if p.image else '',
        }
        if p.is_bulk:
            active_rolls = [{'id': r.id, 'label': r.batch_label or f'Roll #{r.id}',
                             'remaining': r.remaining_length}
                            for r in p.rolls if r.status == 'active']
            item['rolls'] = active_rolls
        result.append(item)
    return jsonify(result)


@bp.route('/api/quick-update/<int:id>', methods=['POST'])
def api_quick_update(id):
    product = Product.query.get_or_404(id)
    data = request.get_json()
    field = data.get('field')
    value = data.get('value')
    if field == 'stock_quantity':
        product.stock_quantity = float(value)
    elif field == 'purchase_price':
        product.purchase_price = float(value)
    elif field == 'selling_price':
        product.selling_price = float(value)
    elif field == 'min_stock_level':
        product.min_stock_level = float(value)
    else:
        return jsonify({'error': 'Invalid field'}), 400
    db.session.commit()
    margin = 0
    if product.purchase_price > 0:
        margin = round((product.selling_price - product.purchase_price) / product.purchase_price * 100)
    return jsonify({
        'success': True,
        'stock': product.current_stock,
        'purchase_price': product.purchase_price,
        'selling_price': product.selling_price,
        'margin': margin,
        'is_low_stock': product.is_low_stock,
    })
