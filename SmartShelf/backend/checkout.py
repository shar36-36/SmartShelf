
from datetime import datetime

from cart.billing import generate_bill
from backend.database import connect_db
from backend.products import PRODUCTS


def checkout(cart):

    if not cart.items:
        raise ValueError("Cannot checkout an empty cart.")

    # Check that all products and quantities are valid
    for product_key, quantity in cart.items.items():

        if product_key not in PRODUCTS:
            raise ValueError(f"Unknown product: {product_key}")

        if not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Invalid product quantity.")

    bill = generate_bill(cart)

    connection = connect_db()

    try:
        cursor = connection.cursor()

        # Start an atomic database transaction
        with connection:

            # Check stock before saving the purchase
            for product_key, quantity in cart.items.items():

                product_id = PRODUCTS[product_key]["id"]

                cursor.execute(
                    "SELECT stock FROM products WHERE id = ?",
                    (product_id,)
                )

                result = cursor.fetchone()

                if result is None:
                    raise ValueError("Product not found in database.")

                if result[0] < quantity:
                    raise ValueError(
                        f"Not enough stock for {PRODUCTS[product_key]['name']}."
                    )

            # Create transaction record
            cursor.execute(
                "INSERT INTO transactions (total_amount) VALUES (?)",
                (bill["total"],)
            )

            transaction_id = cursor.lastrowid

            # Generate unique Bill ID
            bill_id = f"SS{datetime.now().year}{transaction_id:03d}"

            cursor.execute(
                "UPDATE transactions SET bill_id = ? WHERE id = ?",
                (bill_id, transaction_id)
            )

            # Save purchased products and reduce stock
            for product_key, quantity in cart.items.items():

                product_id = PRODUCTS[product_key]["id"]
                price = PRODUCTS[product_key]["price"]

                cursor.execute(
                    """
                    UPDATE products
                    SET stock = stock - ?
                    WHERE id = ? AND stock >= ?
                    """,
                    (quantity, product_id, quantity)
                )

                if cursor.rowcount != 1:
                    raise ValueError("Stock changed. Please try checkout again.")

                cursor.execute(
                    """
                    INSERT INTO transaction_items
                    (bill_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                    """,
                    (bill_id, product_id, quantity, price)
                )

        # Clear cart only after successful database commit
        cart.items.clear()

        return bill_id, bill

    finally:
        connection.close()
