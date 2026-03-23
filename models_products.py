import json
from models import db


class ProductCategory(db.Model):
    __bind_key__ = 'products'
    __tablename__ = 'product_categories'

    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(100), nullable=False, unique=True)
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self):
        return f'<ProductCategory {self.name}>'


class Product(db.Model):
    __bind_key__ = 'products'
    __tablename__ = 'products'

    id          = db.Column(db.Integer, primary_key=True)
    order_num   = db.Column(db.Integer, nullable=False, default=0)
    name        = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    features    = db.Column(db.Text, nullable=True)
    price       = db.Column(db.Numeric(10, 2), nullable=False)
    available   = db.Column(db.Boolean, default=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('product_categories.id'), nullable=True)

    images  = db.relationship('ProductImage', backref='product', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('Review',       backref='product', lazy=True, cascade='all, delete-orphan')

    def get_features(self):
        if self.features:
            try:
                return json.loads(self.features)
            except Exception:
                return [self.features]
        return []

    def set_features(self, features_list):
        self.features = json.dumps(
            [f for f in features_list if f.strip()],
            ensure_ascii=False
        )

    def __repr__(self):
        return f'<Product {self.name}>'


class ProductImage(db.Model):
    __bind_key__ = 'products'
    __tablename__ = 'product_images'

    id         = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    filename   = db.Column(db.String(300), nullable=False)

    def __repr__(self):
        return f'<ProductImage {self.filename}>'


class Review(db.Model):
    __bind_key__ = 'products'
    __tablename__ = 'reviews'

    id         = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id    = db.Column(db.Integer, nullable=False)
    username   = db.Column(db.String(150), nullable=False)
    rating     = db.Column(db.Integer, nullable=False)
    comment    = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def __repr__(self):
        return f'<Review {self.username} → product {self.product_id}>'