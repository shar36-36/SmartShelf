
from backend.products import PRODUCTS


def generate_bill(cart):

    bill_items = []
    grand_total = 0

    for product_key, quantity in cart.items.items():

        product = PRODUCTS[product_key]

        price = product["price"]
        subtotal = price * quantity

        bill_items.append({
            "product_name": product["name"],
            "quantity": quantity,
            "price": price,
            "subtotal": subtotal
        })

        grand_total += subtotal

    return {
        "items": bill_items,
        "total": grand_total
    }
