import os
import json
import uuid
from functools import wraps
from decimal import Decimal

from flask import (Blueprint, render_template, redirect, url_for,
                   request, flash, current_app)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from models import db
from models_products import Product, ProductImage, ProductCategory, Review

from validator import validate_image

products_bp = Blueprint('products', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
UPLOAD_SUBFOLDER   = os.path.join('static', 'uploads', 'products')


# ──────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_folder():
    folder = os.path.join(current_app.root_path, UPLOAD_SUBFOLDER)
    os.makedirs(folder, exist_ok=True)
    return folder


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('No tienes permisos de administrador', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


def save_images(files, product):
    folder = get_upload_folder()
    for file in files:
        valid, error = validate_image(file)
        if not valid:
            if file and file.filename:  # solo muestra error si se intentó subir algo
                flash(error, 'danger')
            continue

        ext         = file.filename.rsplit('.', 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(folder, unique_name))
        db.session.add(ProductImage(product_id=product.id, filename=unique_name))


def delete_image_file(filename):
    path = os.path.join(get_upload_folder(), filename)
    if os.path.exists(path):
        os.remove(path)


def get_avg_ratings(products):
    """Devuelve dict {product_id: avg_rating|None}"""
    ratings = {}
    for p in products:
        revs = p.reviews
        ratings[p.id] = round(sum(r.rating for r in revs) / len(revs), 1) if revs else None
    return ratings


# ══════════════════════════════════════════════
#  CATEGORÍAS
# ══════════════════════════════════════════════

@products_bp.route('/admin/categories')
@login_required
@admin_required
def admin_categories():
    categories = ProductCategory.query.order_by(ProductCategory.name).all()
    return render_template('admin_categories.html', categories=categories)


@products_bp.route('/admin/categories/add', methods=['POST'])
@login_required
@admin_required
def add_category():
    name = request.form.get('name', '').strip()
    if not name:
        flash('El nombre de la categoría no puede estar vacío.', 'danger')
        return redirect(url_for('products.admin_categories'))

    if ProductCategory.query.filter_by(name=name).first():
        flash(f'La categoría "{name}" ya existe.', 'warning')
        return redirect(url_for('products.admin_categories'))

    db.session.add(ProductCategory(name=name))
    db.session.commit()
    flash(f'Categoría "{name}" creada correctamente.', 'success')
    return redirect(url_for('products.admin_categories'))


@products_bp.route('/admin/categories/edit/<int:cat_id>', methods=['POST'])
@login_required
@admin_required
def edit_category(cat_id):
    cat  = ProductCategory.query.get_or_404(cat_id)
    name = request.form.get('name', '').strip()

    if not name:
        flash('El nombre no puede estar vacío.', 'danger')
        return redirect(url_for('products.admin_categories'))

    existing = ProductCategory.query.filter_by(name=name).first()
    if existing and existing.id != cat_id:
        flash(f'Ya existe una categoría con el nombre "{name}".', 'warning')
        return redirect(url_for('products.admin_categories'))

    cat.name = name
    db.session.commit()
    flash('Categoría actualizada.', 'success')
    return redirect(url_for('products.admin_categories'))


@products_bp.route('/admin/categories/delete/<int:cat_id>', methods=['POST'])
@login_required
@admin_required
def delete_category(cat_id):
    cat = ProductCategory.query.get_or_404(cat_id)

    if cat.products:
        flash(f'No puedes eliminar "{cat.name}" porque tiene productos asignados.', 'danger')
        return redirect(url_for('products.admin_categories'))

    db.session.delete(cat)
    db.session.commit()
    flash('Categoría eliminada.', 'success')
    return redirect(url_for('products.admin_categories'))


# ══════════════════════════════════════════════
#  PRODUCTOS — ADMIN
# ══════════════════════════════════════════════

@products_bp.route('/admin/products')
@login_required
@admin_required
def admin_products():
    products    = Product.query.order_by(Product.order_num, Product.id).all()
    categories  = ProductCategory.query.order_by(ProductCategory.name).all()
    return render_template('admin_products.html', products=products, categories=categories)


@products_bp.route('/admin/products/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_product():
    categories = ProductCategory.query.order_by(ProductCategory.name).all()

    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        features    = request.form.getlist('features')
        price_raw   = request.form.get('price', '0').strip()
        order_raw   = request.form.get('order_num', '0').strip()
        available   = request.form.get('available') == 'on'
        cat_id_raw  = request.form.get('category_id', '').strip()

        if not name or not description or not price_raw:
            flash('El nombre, descripción y precio son obligatorios.', 'danger')
            return render_template('add.html', categories=categories)

        try:
            price     = float(price_raw)
            order_num = int(order_raw) if order_raw else 0
        except ValueError:
            flash('El precio y el número de orden deben ser valores numéricos.', 'danger')
            return render_template('add.html', categories=categories)

        category_id = int(cat_id_raw) if cat_id_raw else None

        product = Product(
            order_num=order_num,
            name=name,
            description=description,
            price=price,
            available=available,
            category_id=category_id,
        )
        product.set_features(features)
        db.session.add(product)
        db.session.flush()

        save_images(request.files.getlist('images'), product)
        db.session.commit()

        flash(f'Producto "{name}" añadido correctamente.', 'success')
        return redirect(url_for('products.admin_products'))

    return render_template('add.html', categories=categories)


@products_bp.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_product(product_id):
    product    = Product.query.get_or_404(product_id)
    categories = ProductCategory.query.order_by(ProductCategory.name).all()

    if request.method == 'POST':
        product.name        = request.form.get('name', '').strip()
        product.description = request.form.get('description', '').strip()
        product.set_features(request.form.getlist('features'))
        product.available   = request.form.get('available') == 'on'
        cat_id_raw          = request.form.get('category_id', '').strip()
        product.category_id = int(cat_id_raw) if cat_id_raw else None

        try:
            product.price     = float(request.form.get('price', '0').strip())
            product.order_num = int(request.form.get('order_num', '0').strip())
        except ValueError:
            flash('El precio y el número de orden deben ser valores numéricos.', 'danger')
            return render_template('edit.html', product=product, categories=categories)

        for img_id in request.form.getlist('delete_images'):
            img = ProductImage.query.get(int(img_id))
            if img and img.product_id == product.id:
                delete_image_file(img.filename)
                db.session.delete(img)

        save_images(request.files.getlist('images'), product)
        db.session.commit()

        flash(f'Producto "{product.name}" actualizado correctamente.', 'success')
        return redirect(url_for('products.admin_products'))

    return render_template('edit.html', product=product, categories=categories)


@products_bp.route('/admin/products/delete/<int:product_id>', methods=['POST'])
@login_required
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    for img in product.images:
        delete_image_file(img.filename)
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado correctamente.', 'success')
    return redirect(url_for('products.admin_products'))


# ══════════════════════════════════════════════
#  DETALLE DE PRODUCTO
# ══════════════════════════════════════════════

@products_bp.route('/product/<int:product_id>')
@login_required
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    reviews = (Review.query
               .filter_by(product_id=product_id)
               .order_by(Review.created_at.desc())
               .all())

    avg_rating = 0
    if reviews:
        avg_rating = round(sum(r.rating for r in reviews) / len(reviews), 1)

    user_review = Review.query.filter_by(
        product_id=product_id,
        user_id=current_user.id
    ).first()

    return render_template(
        'product_detail.html',
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        user_review=user_review
    )


# ══════════════════════════════════════════════
#  RESEÑAS
# ══════════════════════════════════════════════

@products_bp.route('/product/<int:product_id>/review', methods=['POST'])
@login_required
def add_review(product_id):
    product  = Product.query.get_or_404(product_id)
    existing = Review.query.filter_by(product_id=product_id, user_id=current_user.id).first()

    if existing:
        flash('Ya has dejado una reseña para este producto.', 'warning')
        return redirect(url_for('products.product_detail', product_id=product_id))

    try:
        rating = int(request.form.get('rating', 0))
    except ValueError:
        rating = 0

    comment = request.form.get('comment', '').strip()

    if not (1 <= rating <= 5):
        flash('La valoración debe estar entre 1 y 5 estrellas.', 'danger')
        return redirect(url_for('products.product_detail', product_id=product_id))

    if not comment:
        flash('El comentario no puede estar vacío.', 'danger')
        return redirect(url_for('products.product_detail', product_id=product_id))

    db.session.add(Review(
        product_id=product_id,
        user_id=current_user.id,
        username=current_user.username,
        rating=rating,
        comment=comment
    ))
    db.session.commit()
    flash('¡Reseña publicada correctamente!', 'success')
    return redirect(url_for('products.product_detail', product_id=product_id))


@products_bp.route('/product/<int:product_id>/review/delete/<int:review_id>', methods=['POST'])
@login_required
def delete_review(product_id, review_id):
    review = Review.query.get_or_404(review_id)

    if review.user_id != current_user.id and not current_user.is_admin:
        flash('No tienes permiso para eliminar esta reseña.', 'danger')
        return redirect(url_for('products.product_detail', product_id=product_id))

    db.session.delete(review)
    db.session.commit()
    flash('Reseña eliminada.', 'success')
    return redirect(url_for('products.product_detail', product_id=product_id))


# ══════════════════════════════════════════════
#  BÚSQUEDA CON FILTROS
# ══════════════════════════════════════════════

@products_bp.route('/search')
def search():
    query         = request.args.get('q', '').strip()
    cat_id_raw    = request.args.get('category', '').strip()
    available_raw = request.args.get('available', '').strip()   # 'yes' | 'no' | ''
    price_min_raw = request.args.get('price_min', '').strip()
    price_max_raw = request.args.get('price_max', '').strip()

    categories = ProductCategory.query.order_by(ProductCategory.name).all()

    # ── Base query ──
    q = Product.query

    if query:
        like = f'%{query}%'
        q = q.filter(db.or_(
            Product.name.ilike(like),
            Product.description.ilike(like),
        ))

    if cat_id_raw:
        q = q.filter(Product.category_id == int(cat_id_raw))

    if available_raw == 'yes':
        q = q.filter(Product.available == True)
    elif available_raw == 'no':
        q = q.filter(Product.available == False)

    products = q.order_by(Product.order_num, Product.id).all()

    # ── Rango de precios dinámico (basado en los resultados SIN filtro de precio) ──
    prices       = [float(p.price) for p in products]
    global_min   = min(prices) if prices else 0.0
    global_max   = max(prices) if prices else 0.0

    # Valores del slider (usa los de la URL o los extremos de los resultados)
    try:
        price_min = float(price_min_raw) if price_min_raw else global_min
    except ValueError:
        price_min = global_min
    try:
        price_max = float(price_max_raw) if price_max_raw else global_max
    except ValueError:
        price_max = global_max

    # Aplica filtro de precio
    products = [p for p in products if price_min <= float(p.price) <= price_max]

    ratings = get_avg_ratings(products)

    return render_template(
        'search.html',
        products=products,
        query=query,
        ratings=ratings,
        categories=categories,
        selected_cat=cat_id_raw,
        available_raw=available_raw,
        price_min=price_min,
        price_max=price_max,
        global_min=global_min,
        global_max=global_max,
    )