
import sqlite3
from pathlib import Path
from backend.products import PRODUCTS


def connect_db():
    connection = sqlite3.connect(Path(__file__).resolve().parent.parent / "smartshelf.db")
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL,
            display_quantity INTEGER NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id TEXT UNIQUE,
            total_amount REAL NOT NULL,
            transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaction_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (bill_id) REFERENCES transactions(bill_id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    connection.commit()
    connection.close()


def insert_products():
    connection = connect_db()
    cursor = connection.cursor()

    for product in PRODUCTS.values():
        cursor.execute("""
            INSERT OR IGNORE INTO products
            (id, name, price, stock, display_quantity)
            VALUES (?, ?, ?, ?, ?)
        """, (
            product["id"],
            product["name"],
            product["price"],
            product["stock"],
            product["display_quantity"]
        ))

    connection.commit()
    connection.close()
