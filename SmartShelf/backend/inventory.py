
from backend.database import connect_db


def get_stock(product_id):

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT stock FROM products WHERE id = ?",
        (product_id,)
    )

    result = cursor.fetchone()
    connection.close()

    if result is None:
        return None

    return result[0]


def get_all_inventory():

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT name, price, stock, display_quantity
        FROM products
        ORDER BY id
    """)

    inventory = cursor.fetchall()
    connection.close()

    return inventory


def update_stock(product_id, quantity):

    if quantity < 0:
        raise ValueError("Stock cannot be negative.")

    connection = connect_db()

    try:
        with connection:
            cursor = connection.cursor()

            cursor.execute("""
                UPDATE products
                SET stock = ?
                WHERE id = ?
            """, (quantity, product_id))

            if cursor.rowcount == 0:
                raise ValueError("Product not found.")

    finally:
        connection.close()


def update_display_quantity(product_id, quantity):

    if quantity < 0:
        raise ValueError("Display quantity cannot be negative.")

    connection = connect_db()

    try:
        with connection:
            cursor = connection.cursor()

            cursor.execute("""
                UPDATE products
                SET display_quantity = ?
                WHERE id = ?
            """, (quantity, product_id))

            if cursor.rowcount == 0:
                raise ValueError("Product not found.")

    finally:
        connection.close()
