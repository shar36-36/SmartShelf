
from uuid import uuid4
from backend.products import PRODUCTS


class ShoppingCart:

    def __init__(self):
        self.items = {}
        self.session_id = str(uuid4())

    def add_product(self, product_key):
        if product_key not in PRODUCTS:
            raise ValueError("Product not found.")

        if product_key not in self.items:
            self.items[product_key] = 0

        self.items[product_key] += 1

    def remove_product(self, product_key):
        if product_key not in self.items:
            raise ValueError("Product is not in the cart.")

        self.items[product_key] -= 1

        if self.items[product_key] == 0:
            del self.items[product_key]

    def calculate_total(self):
        total = 0

        for product_key, quantity in self.items.items():
            price = PRODUCTS[product_key]["price"]
            total += price * quantity

        return total

    def clear(self):
        self.items.clear()

    def start_new_session(self):
        self.items.clear()
        self.session_id = str(uuid4())

    def handle_product_event(self, product_key, event_type):
        if product_key not in PRODUCTS:
            raise ValueError("Unknown product.")

        if event_type == "pickup":
            self.add_product(product_key)

        elif event_type == "return":
            self.remove_product(product_key)

        else:
            raise ValueError("Event must be 'pickup' or 'return'.")
