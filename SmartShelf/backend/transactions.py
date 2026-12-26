
from backend.database import connect_db


def get_all_transactions():

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT bill_id, total_amount, transaction_date
        FROM transactions
        ORDER BY id DESC
    """)

    transactions = cursor.fetchall()
    connection.close()

    return transactions


def get_transaction_by_bill_id(bill_id):

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT bill_id, total_amount, transaction_date
        FROM transactions
        WHERE bill_id = ?
    """, (bill_id,))

    transaction = cursor.fetchone()
    connection.close()

    return transaction


def get_transaction_items(bill_id):

    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT p.name, ti.quantity, ti.price,
               (ti.quantity * ti.price) AS subtotal
        FROM transaction_items ti
        JOIN products p ON ti.product_id = p.id
        WHERE ti.bill_id = ?
    """, (bill_id,))

    items = cursor.fetchall()
    connection.close()

    return items
