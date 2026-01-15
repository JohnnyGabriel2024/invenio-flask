# Mini ERP Inventario (funcional + embellecido)

import sqlite3
from datetime import datetime
from flask import Flask, request, redirect, render_template_string

DB_NAME = "inventory.db"


# =========================
# Inicializacion BD
# =========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category_id INTEGER,
        stock INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        movement_type TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)

    conn.commit()
    conn.close()


# =========================
# Acceso a datos
# =========================
def query(sql, params=(), one=False):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.commit()
    conn.close()
    return (rows[0] if rows else None) if one else rows


# =========================
# Fabrica Flask
# =========================
def create_app():
    app = Flask(__name__)

    init_db()

    # =====================
    # HOME
    # =====================
    @app.route("/")
    def index():
        categories = query("SELECT * FROM categories")
        products = query("""
            SELECT p.id, p.name, p.stock, c.name
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
        """)
        movements = query("""
            SELECT m.id, p.name, m.movement_type, m.quantity, m.created_at
            FROM inventory_movements m
            JOIN products p ON m.product_id = p.id
            ORDER BY m.id DESC
        """)

        return render_template_string("""
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Mini ERP Inventario</title>

<style>
body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 1rem;
    background: #f4f6f8;
}

h1, h2 {
    margin-top: 1.5rem;
}

.container {
    max-width: 1000px;
    margin: auto;
}

.card {
    background: #ffffff;
    padding: 1rem;
    margin-bottom: 1.5rem;
    border-radius: 8px;
    box-shadow: 0 2px 5px rgba(0,0,0,0.08);
}

form {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 1rem;
}

input, select, button {
    padding: 0.5rem;
    font-size: 1rem;
}

input, select {
    flex: 1;
    min-width: 150px;
}

button {
    background: #1976d2;
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

button:hover {
    background: #125aa0;
}

ul {
    list-style: none;
    padding: 0;
}

li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.4rem 0;
    border-bottom: 1px solid #e0e0e0;
}

.inline-form {
    margin: 0;
}

.inline-form button {
    background: #d32f2f;
    font-size: 0.85rem;
}

.inline-form button:hover {
    background: #a62828;
}

@media (max-width: 768px) {
    form {
        flex-direction: column;
    }

    li {
        flex-direction: column;
        align-items: flex-start;
        gap: 0.3rem;
    }
}
</style>
</head>

<body>
<div class="container">

<h1>Mini ERP de Inventario</h1>

<div class="card">
<h2>Categorias</h2>
<form method="post" action="/categories/create">
    <input name="name" placeholder="Nombre categoria" required>
    <button type="submit">Crear</button>
</form>

<ul>
{% for c in categories %}
<li>
    {{ c[1] }}
    <form method="post" action="/categories/delete" class="inline-form">
        <input type="hidden" name="id" value="{{ c[0] }}">
        <button type="submit">Eliminar</button>
    </form>
</li>
{% endfor %}
</ul>
</div>

<div class="card">
<h2>Productos</h2>
<form method="post" action="/products/create">
    <input name="name" placeholder="Nombre producto" required>
    <select name="category_id">
        {% for c in categories %}
        <option value="{{ c[0] }}">{{ c[1] }}</option>
        {% endfor %}
    </select>
    <button type="submit">Crear</button>
</form>

<ul>
{% for p in products %}
<li>{{ p[1] }} | Categoria: {{ p[3] }} | Stock: {{ p[2] }}</li>
{% endfor %}
</ul>
</div>

<div class="card">
<h2>Movimientos</h2>
<form method="post" action="/movements/create">
    <select name="product_id">
        {% for p in products %}
        <option value="{{ p[0] }}">{{ p[1] }}</option>
        {% endfor %}
    </select>
    <select name="type">
        <option value="entrada">Entrada</option>
        <option value="salida">Salida</option>
    </select>
    <input type="number" name="quantity" placeholder="Cantidad" required>
    <button type="submit">Registrar</button>
</form>

<ul>
{% for m in movements %}
<li>{{ m[1] }} | {{ m[2] }} | {{ m[3] }} | {{ m[4] }}</li>
{% endfor %}
</ul>
</div>

</div>
</body>
</html>
""",
        categories=categories,
        products=products,
        movements=movements
        )

    # =====================
    # CATEGORIAS
    # =====================
    @app.route("/categories/create", methods=["POST"])
    def create_category():
        name = request.form.get("name")
        if name:
            query("INSERT INTO categories (name) VALUES (?)", (name,))
        return redirect("/")

    @app.route("/categories/delete", methods=["POST"])
    def delete_category():
        cid = request.form.get("id")
        if cid:
            query("DELETE FROM categories WHERE id = ?", (cid,))
        return redirect("/")

    # =====================
    # PRODUCTOS
    # =====================
    @app.route("/products/create", methods=["POST"])
    def create_product():
        name = request.form.get("name")
        category_id = request.form.get("category_id")
        if name and category_id:
            query(
                "INSERT INTO products (name, category_id) VALUES (?, ?)",
                (name, category_id)
            )
        return redirect("/")

    # =====================
    # MOVIMIENTOS
    # =====================
    @app.route("/movements/create", methods=["POST"])
    def create_movement():
        product_id = request.form.get("product_id")
        mtype = request.form.get("type")
        quantity = request.form.get("quantity")

        if not product_id or not quantity:
            return redirect("/")

        qty = int(quantity)
        if mtype == "salida":
            qty = -qty

        query(
            "INSERT INTO inventory_movements "
            "(product_id, movement_type, quantity, created_at) "
            "VALUES (?, ?, ?, ?)",
            (product_id, mtype, qty, datetime.now().isoformat())
        )

        query(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (qty, product_id)
        )

        return redirect("/")

    return app
