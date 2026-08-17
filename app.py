from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from jinja2 import DictLoader

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-me'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ==================== TEMPLATES AS STRINGS ====================

BASE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}E-Commerce Store{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
    <style>
        .navbar-brand { font-weight: 700; }
        .product-card { transition: all 0.2s; border: none; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .product-card:hover { transform: translateY(-4px); box-shadow: 0 8px 25px rgba(0,0,0,0.15); }
        .hero { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 3rem 0; margin-bottom: 2rem; }
        .badge-cart { font-size: 0.75rem; }
    </style>
</head>
<body class="bg-light">
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark sticky-top">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('index') }}"><i class="bi bi-shop-window"></i> E-Shop</a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#nav">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="nav">
                <ul class="navbar-nav me-auto">
                    <li class="nav-item"><a class="nav-link" href="{{ url_for('index') }}"><i class="bi bi-grid"></i> Products</a></li>
                    {% if current_user.is_authenticated and current_user.role == 'admin' %}
                    <li class="nav-item dropdown">
                        <a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown"><i class="bi bi-shield-lock"></i> Admin</a>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="{{ url_for('admin_dashboard') }}">Dashboard</a></li>
                            <li><a class="dropdown-item" href="{{ url_for('admin_products') }}">Products</a></li>
                            <li><a class="dropdown-item" href="{{ url_for('admin_orders') }}">Orders</a></li>
                        </ul>
                    </li>
                    {% endif %}
                </ul>
                <ul class="navbar-nav">
                    {% if current_user.is_authenticated %}
                    <li class="nav-item"><a class="nav-link" href="{{ url_for('cart') }}"><i class="bi bi-cart3"></i> Cart <span class="badge bg-primary badge-cart">{{ cart_count }}</span></a></li>
                    <li class="nav-item"><a class="nav-link" href="{{ url_for('orders') }}"><i class="bi bi-box-seam"></i> My Orders</a></li>
                    <li class="nav-item dropdown">
                        <a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown">{{ current_user.username }}</a>
                        <ul class="dropdown-menu dropdown-menu-end">
                            <li><a class="dropdown-item text-danger" href="{{ url_for('logout') }}"><i class="bi bi-box-arrow-right"></i> Logout</a></li>
                        </ul>
                    </li>
                    {% else %}
                    <li class="nav-item"><a class="nav-link" href="{{ url_for('login') }}">Login</a></li>
                    <li class="nav-item"><a class="nav-link" href="{{ url_for('register') }}">Register</a></li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>

    <div class="container py-4">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                <div class="alert alert-{{ 'danger' if category == 'error' else category }} alert-dismissible fade show">
                    {{ message }}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        {% block content %}{% endblock %}
    </div>

    <footer class="bg-dark text-white text-center py-3 mt-auto">
        <div class="container"><small>E-Commerce App &copy; 2026</small></div>
    </footer>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""

INDEX_TEMPLATE = """{% extends "base.html" %}
{% block content %}
<div class="hero rounded">
    <div class="container text-center">
        <h1 class="display-5 fw-bold">Welcome to E-Shop</h1>
        <p class="lead">Browse our catalog and shop with ease.</p>
    </div>
</div>
<div class="row mb-4">
    <div class="col-md-6">
        <form class="d-flex" method="get">
            <input class="form-control me-2" name="q" placeholder="Search products..." value="{{ request.args.get('q','') }}">
            <button class="btn btn-primary"><i class="bi bi-search"></i></button>
        </form>
    </div>
    <div class="col-md-3">
        <select class="form-select" name="category" onchange="this.form.submit()" form="catForm">
            <option value="">All Categories</option>
            {% for cat in categories %}
            <option value="{{ cat }}" {{ 'selected' if request.args.get('category')==cat else '' }}>{{ cat }}</option>
            {% endfor %}
        </select>
        <form id="catForm" method="get" class="d-none">
            <input type="hidden" name="q" value="{{ request.args.get('q','') }}">
        </form>
    </div>
</div>
<div class="row g-4">
    {% for product in products %}
    <div class="col-md-4 col-lg-3">
        <div class="card product-card h-100">
            <img src="{{ product.image_url }}" class="card-img-top" style="height:200px;object-fit:cover;" alt="{{ product.name }}">
            <div class="card-body d-flex flex-column">
                <h5 class="card-title">{{ product.name }}</h5>
                <p class="text-muted small">{{ product.category }}</p>
                <p class="card-text text-truncate">{{ product.description }}</p>
                <div class="mt-auto">
                    <h6 class="text-primary">${{ "%.2f"|format(product.price) }}</h6>
                    <span class="badge bg-{{ 'success' if product.stock > 10 else 'warning' }} mb-2">{{ product.stock }} in stock</span>
                    <form method="post" action="{{ url_for('add_to_cart', product_id=product.id) }}" class="d-grid">
                        <button class="btn btn-primary btn-sm" {{ 'disabled' if product.stock < 1 else '' }}>
                            <i class="bi bi-cart-plus"></i> Add to Cart
                        </button>
                    </form>
                </div>
            </div>
        </div>
    </div>
    {% else %}
    <div class="col-12 text-center py-5">
        <h4 class="text-muted">No products found.</h4>
    </div>
    {% endfor %}
</div>
{% endblock %}"""

LOGIN_TEMPLATE = """{% extends "base.html" %}
{% block title %}Login{% endblock %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-4">
        <div class="card shadow">
            <div class="card-body">
                <h3 class="card-title mb-4">Login</h3>
                <form method="post">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" required autofocus>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" required>
                    </div>
                    <button class="btn btn-primary w-100">Login</button>
                </form>
                <hr>
                <p class="text-center mb-0">No account? <a href="{{ url_for('register') }}">Register</a></p>
            </div>
        </div>
    </div>
</div>
{% endblock %}"""

REGISTER_TEMPLATE = """{% extends "base.html" %}
{% block title %}Register{% endblock %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-4">
        <div class="card shadow">
            <div class="card-body">
                <h3 class="card-title mb-4">Register</h3>
                <form method="post">
                    <div class="mb-3">
                        <label class="form-label">Username</label>
                        <input type="text" name="username" class="form-control" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Email</label>
                        <input type="email" name="email" class="form-control" required>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">Password</label>
                        <input type="password" name="password" class="form-control" required>
                    </div>
                    <button class="btn btn-success w-100">Create Account</button>
                </form>
                <hr>
                <p class="text-center mb-0">Have an account? <a href="{{ url_for('login') }}">Login</a></p>
            </div>
        </div>
    </div>
</div>
{% endblock %}"""

CART_TEMPLATE = """{% extends "base.html" %}
{% block title %}Shopping Cart{% endblock %}
{% block content %}
<h3 class="mb-4"><i class="bi bi-cart3"></i> Shopping Cart</h3>
{% if cart_items %}
<div class="card shadow">
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead class="table-light">
                <tr><th>Product</th><th>Price</th><th>Qty</th><th>Total</th><th></th></tr>
            </thead>
            <tbody>
                {% for item in cart_items %}
                <tr>
                    <td>
                        <div class="d-flex align-items-center">
                            <img src="{{ item.product.image_url }}" width="50" height="50" class="rounded me-2" style="object-fit:cover;">
                            <div>{{ item.product.name }}</div>
                        </div>
                    </td>
                    <td>${{ "%.2f"|format(item.product.price) }}</td>
                    <td style="width:140px;">
                        <form method="post" action="{{ url_for('update_cart', cart_item_id=item.id) }}" class="d-flex">
                            <input type="number" name="quantity" value="{{ item.quantity }}" min="1" max="{{ item.product.stock }}" class="form-control form-control-sm me-1">
                            <button class="btn btn-sm btn-outline-primary"><i class="bi bi-arrow-repeat"></i></button>
                        </form>
                    </td>
                    <td>${{ "%.2f"|format(item.product.price * item.quantity) }}</td>
                    <td>
                        <form method="post" action="{{ url_for('remove_from_cart', cart_item_id=item.id) }}">
                            <button class="btn btn-sm btn-outline-danger"><i class="bi bi-trash"></i></button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
            <tfoot class="table-group-divider">
                <tr class="fw-bold">
                    <td colspan="3" class="text-end">Grand Total:</td>
                    <td colspan="2">${{ "%.2f"|format(grand_total) }}</td>
                </tr>
            </tfoot>
        </table>
    </div>
    <div class="card-footer bg-white d-flex justify-content-between">
        <a href="{{ url_for('index') }}" class="btn btn-outline-secondary">Continue Shopping</a>
        <a href="{{ url_for('checkout') }}" class="btn btn-success">Proceed to Checkout</a>
    </div>
</div>
{% else %}
<div class="text-center py-5">
    <i class="bi bi-cart-x display-1 text-muted"></i>
    <h4 class="mt-3">Your cart is empty</h4>
    <a href="{{ url_for('index') }}" class="btn btn-primary mt-2">Start Shopping</a>
</div>
{% endif %}
{% endblock %}"""

CHECKOUT_TEMPLATE = """{% extends "base.html" %}
{% block title %}Checkout{% endblock %}
{% block content %}
<h3 class="mb-4">Checkout</h3>
<div class="row">
    <div class="col-md-8">
        <div class="card shadow mb-4">
            <div class="card-header bg-white"><h5 class="mb-0">Order Summary</h5></div>
            <div class="card-body">
                {% for item in cart_items %}
                <div class="d-flex justify-content-between mb-2">
                    <span>{{ item.product.name }} x {{ item.quantity }}</span>
                    <span>${{ "%.2f"|format(item.product.price * item.quantity) }}</span>
                </div>
                {% endfor %}
                <hr>
                <div class="d-flex justify-content-between fw-bold fs-5">
                    <span>Total</span>
                    <span class="text-primary">${{ "%.2f"|format(grand_total) }}</span>
                </div>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card shadow">
            <div class="card-body">
                <h5 class="card-title">Confirm Order</h5>
                <p class="text-muted small">Click below to place your order. Payment processing is simulated.</p>
                <form method="post">
                    <button class="btn btn-success w-100 btn-lg"><i class="bi bi-check-circle"></i> Place Order</button>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}"""

ORDERS_TEMPLATE = """{% extends "base.html" %}
{% block title %}My Orders{% endblock %}
{% block content %}
<h3 class="mb-4"><i class="bi bi-box-seam"></i> My Orders</h3>
{% if orders %}
<div class="row g-3">
    {% for order in orders %}
    <div class="col-12">
        <div class="card shadow">
            <div class="card-header bg-white d-flex justify-content-between align-items-center">
                <div>
                    <strong>Order #{{ order.id }}</strong>
                    <span class="text-muted ms-2">{{ order.created_at.strftime('%Y-%m-%d %H:%M') }}</span>
                </div>
                <span class="badge bg-{{ 'success' if order.status == 'Delivered' else 'primary' if order.status == 'Shipped' else 'warning' }}">{{ order.status }}</span>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead><tr><th>Item</th><th>Qty</th><th>Price</th><th>Subtotal</th></tr></thead>
                        <tbody>
                            {% for item in order.items %}
                            <tr>
                                <td>{{ item.product.name }}</td>
                                <td>{{ item.quantity }}</td>
                                <td>${{ "%.2f"|format(item.price_at_time) }}</td>
                                <td>${{ "%.2f"|format(item.price_at_time * item.quantity) }}</td>
                            </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
                <div class="text-end fw-bold">Total: ${{ "%.2f"|format(order.total_amount) }}</div>
            </div>
        </div>
    </div>
    {% endfor %}
</div>
{% else %}
<div class="text-center py-5">
    <h4 class="text-muted">No orders yet.</h4>
    <a href="{{ url_for('index') }}" class="btn btn-primary">Shop Now</a>
</div>
{% endif %}
{% endblock %}"""

ADMIN_DASHBOARD_TEMPLATE = """{% extends "base.html" %}
{% block title %}Admin Dashboard{% endblock %}
{% block content %}
<h3 class="mb-4"><i class="bi bi-speedometer2"></i> Admin Dashboard</h3>
<div class="row g-4 mb-4">
    <div class="col-md-3">
        <div class="card text-white bg-primary shadow">
            <div class="card-body"><h4>{{ stats.products }}</h4><p class="mb-0">Products</p></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card text-white bg-success shadow">
            <div class="card-body"><h4>{{ stats.orders }}</h4><p class="mb-0">Orders</p></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card text-white bg-info shadow">
            <div class="card-body"><h4>{{ stats.users }}</h4><p class="mb-0">Users</p></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="card text-white bg-warning shadow">
            <div class="card-body"><h4>${{ "%.2f"|format(stats.revenue) }}</h4><p class="mb-0">Revenue</p></div>
        </div>
    </div>
</div>
<div class="card shadow">
    <div class="card-header bg-white d-flex justify-content-between">
        <h5 class="mb-0">Recent Orders</h5>
        <a href="{{ url_for('admin_orders') }}" class="btn btn-sm btn-primary">View All</a>
    </div>
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead class="table-light"><tr><th>ID</th><th>Customer</th><th>Total</th><th>Status</th><th>Date</th></tr></thead>
            <tbody>
                {% for order in recent_orders %}
                <tr>
                    <td>#{{ order.id }}</td>
                    <td>{{ order.user.username }}</td>
                    <td>${{ "%.2f"|format(order.total_amount) }}</td>
                    <td><span class="badge bg-{{ 'success' if order.status == 'Delivered' else 'primary' if order.status == 'Shipped' else 'warning' }}">{{ order.status }}</span></td>
                    <td>{{ order.created_at.strftime('%Y-%m-%d') }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endblock %}"""

ADMIN_PRODUCTS_TEMPLATE = """{% extends "base.html" %}
{% block title %}Manage Products{% endblock %}
{% block content %}
<div class="d-flex justify-content-between align-items-center mb-4">
    <h3><i class="bi bi-box-seam"></i> Products</h3>
    <a href="{{ url_for('admin_product_add') }}" class="btn btn-success"><i class="bi bi-plus-lg"></i> Add Product</a>
</div>
<div class="card shadow">
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead class="table-light">
                <tr><th>ID</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Actions</th></tr>
            </thead>
            <tbody>
                {% for p in products %}
                <tr>
                    <td>{{ p.id }}</td>
                    <td>{{ p.name }}</td>
                    <td><span class="badge bg-secondary">{{ p.category }}</span></td>
                    <td>${{ "%.2f"|format(p.price) }}</td>
                    <td>{{ p.stock }}</td>
                    <td>
                        <a href="{{ url_for('admin_product_edit', id=p.id) }}" class="btn btn-sm btn-outline-primary"><i class="bi bi-pencil"></i></a>
                        <form method="post" action="{{ url_for('admin_product_delete', id=p.id) }}" class="d-inline" onsubmit="return confirm('Delete this product?');">
                            <button class="btn btn-sm btn-outline-danger"><i class="bi bi-trash"></i></button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endblock %}"""

ADMIN_PRODUCT_FORM_TEMPLATE = """{% extends "base.html" %}
{% block title %}{{ 'Edit' if product else 'Add' }} Product{% endblock %}
{% block content %}
<h3 class="mb-4">{{ 'Edit' if product else 'Add' }} Product</h3>
<div class="card shadow">
    <div class="card-body">
        <form method="post">
            <div class="row">
                <div class="col-md-6 mb-3">
                    <label class="form-label">Product Name</label>
                    <input type="text" name="name" class="form-control" value="{{ product.name if product else '' }}" required>
                </div>
                <div class="col-md-6 mb-3">
                    <label class="form-label">Category</label>
                    <input type="text" name="category" class="form-control" value="{{ product.category if product else 'General' }}" required>
                </div>
                <div class="col-md-4 mb-3">
                    <label class="form-label">Price ($)</label>
                    <input type="number" step="0.01" name="price" class="form-control" value="{{ product.price if product else '' }}" required>
                </div>
                <div class="col-md-4 mb-3">
                    <label class="form-label">Stock</label>
                    <input type="number" name="stock" class="form-control" value="{{ product.stock if product else '' }}" required>
                </div>
                <div class="col-md-4 mb-3">
                    <label class="form-label">Image URL</label>
                    <input type="url" name="image_url" class="form-control" value="{{ product.image_url if product else 'https://via.placeholder.com/300x200?text=Product' }}">
                </div>
                <div class="col-12 mb-3">
                    <label class="form-label">Description</label>
                    <textarea name="description" class="form-control" rows="3" required>{{ product.description if product else '' }}</textarea>
                </div>
            </div>
            <button class="btn btn-primary">Save Product</button>
            <a href="{{ url_for('admin_products') }}" class="btn btn-outline-secondary">Cancel</a>
        </form>
    </div>
</div>
{% endblock %}"""

ADMIN_ORDERS_TEMPLATE = """{% extends "base.html" %}
{% block title %}Manage Orders{% endblock %}
{% block content %}
<h3 class="mb-4"><i class="bi bi-truck"></i> All Orders</h3>
<div class="card shadow">
    <div class="table-responsive">
        <table class="table table-hover mb-0">
            <thead class="table-light">
                <tr><th>Order ID</th><th>Customer</th><th>Items</th><th>Total</th><th>Status</th><th>Date</th><th>Action</th></tr>
            </thead>
            <tbody>
                {% for order in orders %}
                <tr>
                    <td>#{{ order.id }}</td>
                    <td>{{ order.user.username }}</td>
                    <td>{{ order.items|length }}</td>
                    <td>${{ "%.2f"|format(order.total_amount) }}</td>
                    <td>
                        <span class="badge bg-{{ 'success' if order.status == 'Delivered' else 'primary' if order.status == 'Shipped' else 'warning' if order.status == 'Pending' else 'secondary' }}">
                            {{ order.status }}
                        </span>
                    </td>
                    <td>{{ order.created_at.strftime('%Y-%m-%d %H:%M') }}</td>
                    <td>
                        <form method="post" action="{{ url_for('admin_order_update', order_id=order.id) }}" class="d-flex gap-1">
                            <select name="status" class="form-select form-select-sm" style="width:auto;">
                                {% for s in ['Pending','Processing','Shipped','Delivered','Cancelled'] %}
                                <option value="{{ s }}" {{ 'selected' if order.status==s else '' }}>{{ s }}</option>
                                {% endfor %}
                            </select>
                            <button class="btn btn-sm btn-primary">Update</button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endblock %}"""

# Wire up the DictLoader so Jinja2 can resolve {% extends %} from strings
app.jinja_loader = DictLoader({
    'base.html': BASE_TEMPLATE,
    'index.html': INDEX_TEMPLATE,
    'login.html': LOGIN_TEMPLATE,
    'register.html': REGISTER_TEMPLATE,
    'cart.html': CART_TEMPLATE,
    'checkout.html': CHECKOUT_TEMPLATE,
    'orders.html': ORDERS_TEMPLATE,
    'admin_dashboard.html': ADMIN_DASHBOARD_TEMPLATE,
    'admin_products.html': ADMIN_PRODUCTS_TEMPLATE,
    'admin_product_form.html': ADMIN_PRODUCT_FORM_TEMPLATE,
    'admin_orders.html': ADMIN_ORDERS_TEMPLATE,
})

# ==================== MODELS ====================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='user')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    cart_items = db.relationship('CartItem', backref='user', lazy=True, cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='user', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    category = db.Column(db.String(50), default='General')
    image_url = db.Column(db.String(300), default='https://via.placeholder.com/300x200?text=Product')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    product = db.relationship('Product')

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_time = db.Column(db.Float, nullable=False)
    product = db.relationship('Product')

# ==================== AUTH HELPERS ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_cart_count():
    count = 0
    if current_user.is_authenticated:
        count = sum(item.quantity for item in current_user.cart_items)
    return dict(cart_count=count)

# ==================== ROUTES ====================

@app.route('/')
def index():
    q = request.args.get('q', '')
    category = request.args.get('category', '')
    query = Product.query
    if q:
        query = query.filter(Product.name.contains(q) | Product.description.contains(q))
    if category:
        query = query.filter_by(category=category)
    products = query.all()
    categories = [c[0] for c in db.session.query(Product.category).distinct().all()]
    return render_template('index.html', products=products, categories=categories)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            flash('Logged in successfully.', 'success')
            return redirect(url_for('index'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        if User.query.filter_by(username=request.form['username']).first():
            flash('Username already exists.', 'error')
            return redirect(url_for('register'))
        if User.query.filter_by(email=request.form['email']).first():
            flash('Email already registered.', 'error')
            return redirect(url_for('register'))
        user = User(
            username=request.form['username'],
            email=request.form['email'],
            password_hash=generate_password_hash(request.form['password']),
            role='user'
        )
        db.session.add(user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    grand_total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, grand_total=grand_total)

@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    if product.stock < 1:
        flash('Product is out of stock.', 'error')
        return redirect(url_for('index'))
    existing = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing:
        if existing.quantity < product.stock:
            existing.quantity += 1
        else:
            flash('Cannot add more of this item.', 'warning')
            return redirect(url_for('index'))
    else:
        db.session.add(CartItem(user_id=current_user.id, product_id=product_id, quantity=1))
    db.session.commit()
    flash(f'Added {product.name} to cart.', 'success')
    return redirect(url_for('index'))

@app.route('/cart/update/<int:cart_item_id>', methods=['POST'])
@login_required
def update_cart(cart_item_id):
    item = CartItem.query.get_or_404(cart_item_id)
    if item.user_id != current_user.id:
        abort(403)
    qty = int(request.form.get('quantity', 1))
    if qty < 1:
        db.session.delete(item)
    else:
        if qty > item.product.stock:
            flash('Not enough stock available.', 'error')
            return redirect(url_for('cart'))
        item.quantity = qty
    db.session.commit()
    return redirect(url_for('cart'))

@app.route('/cart/remove/<int:cart_item_id>', methods=['POST'])
@login_required
def remove_from_cart(cart_item_id):
    item = CartItem.query.get_or_404(cart_item_id)
    if item.user_id != current_user.id:
        abort(403)
    db.session.delete(item)
    db.session.commit()
    flash('Item removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('index'))
    grand_total = sum(item.product.price * item.quantity for item in cart_items)
    
    if request.method == 'POST':
        for item in cart_items:
            if item.quantity > item.product.stock:
                flash(f'Not enough stock for {item.product.name}.', 'error')
                return redirect(url_for('cart'))
        
        order = Order(user_id=current_user.id, total_amount=grand_total, status='Pending')
        db.session.add(order)
        db.session.flush()
        
        for item in cart_items:
            db.session.add(OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_at_time=item.product.price
            ))
            item.product.stock -= item.quantity
        
        CartItem.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        flash(f'Order #{order.id} placed successfully!', 'success')
        return redirect(url_for('orders'))
    
    return render_template('checkout.html', cart_items=cart_items, grand_total=grand_total)

@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)

# ==================== ADMIN ROUTES ====================

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    stats = {
        'products': Product.query.count(),
        'orders': Order.query.count(),
        'users': User.query.count(),
        'revenue': db.session.query(db.func.sum(Order.total_amount)).scalar() or 0
    }
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    return render_template('admin_dashboard.html', stats=stats, recent_orders=recent_orders)

@app.route('/admin/products')
@login_required
@admin_required
def admin_products():
    products = Product.query.order_by(Product.id.desc()).all()
    return render_template('admin_products.html', products=products)

@app.route('/admin/product/add', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_product_add():
    if request.method == 'POST':
        p = Product(
            name=request.form['name'],
            description=request.form['description'],
            price=float(request.form['price']),
            stock=int(request.form['stock']),
            category=request.form['category'],
            image_url=request.form['image_url']
        )
        db.session.add(p)
        db.session.commit()
        flash('Product added.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin_product_form.html', product=None)

@app.route('/admin/product/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_product_edit(id):
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        product.name = request.form['name']
        product.description = request.form['description']
        product.price = float(request.form['price'])
        product.stock = int(request.form['stock'])
        product.category = request.form['category']
        product.image_url = request.form['image_url']
        db.session.commit()
        flash('Product updated.', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin_product_form.html', product=product)

@app.route('/admin/product/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def admin_product_delete(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'info')
    return redirect(url_for('admin_products'))

@app.route('/admin/orders')
@login_required
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/order/<int:order_id>', methods=['POST'])
@login_required
@admin_required
def admin_order_update(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = request.form['status']
    db.session.commit()
    flash(f'Order #{order.id} status updated to {order.status}.', 'success')
    return redirect(url_for('admin_orders'))

# ==================== SEED & RUN ====================

def seed_data():
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@eshop.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
    
    if not User.query.filter_by(username='user').first():
        user = User(
            username='user',
            email='user@eshop.com',
            password_hash=generate_password_hash('user123'),
            role='user'
        )
        db.session.add(user)
    
    if Product.query.count() == 0:
        sample_products = [
            Product(name='Wireless Headphones', description='Noise cancelling over-ear headphones with 30h battery.', price=99.99, stock=15, category='Electronics', image_url='https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=300&h=200&fit=crop'),
            Product(name='Running Shoes', description='Lightweight breathable mesh running shoes.', price=129.50, stock=8, category='Fashion', image_url='https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=300&h=200&fit=crop'),
            Product(name='Smart Watch', description='Fitness tracker with heart rate monitor and GPS.', price=199.00, stock=12, category='Electronics', image_url='https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=300&h=200&fit=crop'),
            Product(name='Backpack', description='Water resistant laptop backpack with USB charging port.', price=45.00, stock=20, category='Accessories', image_url='https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=300&h=200&fit=crop'),
            Product(name='Coffee Maker', description='Programmable 12-cup drip coffee maker.', price=79.99, stock=5, category='Home', image_url='https://images.unsplash.com/photo-1517668808822-9ebb02f2a0e6?w=300&h=200&fit=crop'),
            Product(name='Yoga Mat', description='Eco-friendly non-slip exercise yoga mat.', price=29.99, stock=25, category='Fitness', image_url='https://images.unsplash.com/photo-1601925260368-ae2f83cf8b7f?w=300&h=200&fit=crop'),
        ]
        db.session.add_all(sample_products)
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True, port=5000)