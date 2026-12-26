
PRODUCTS = {
    "diet_coke": {
        "id": 1,
        "name": "Diet Coke",
        "price": 50,
        "stock": 50,
        "display_quantity": 2
    },
    "maggi": {
        "id": 2,
        "name": "Maggi",
        "price": 15,
        "stock": 50,
        "display_quantity": 2
    },
    "kitkat": {
        "id": 3,
        "name": "KitKat",
        "price": 30,
        "stock": 50,
        "display_quantity": 2
    },
    "oreo": {
        "id": 4,
        "name": "Oreo",
        "price": 10,
        "stock": 50,
        "display_quantity": 2
    }
}


def get_product(product_key):
    return PRODUCTS.get(product_key)


def get_all_products():
    return PRODUCTS


def get_product_price(product_key):
    product = get_product(product_key)

    if product is None:
        return None

    return product["price"]


def get_product_name(product_key):
    product = get_product(product_key)

    if product is None:
        return None

    return product["name"]


def check_product_availability(product_key, quantity, current_stock):
    if product_key not in PRODUCTS:
        return False

    if quantity <= 0:
        return False

    return current_stock >= quantity
