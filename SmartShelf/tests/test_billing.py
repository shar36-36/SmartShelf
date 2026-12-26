
import unittest

from cart.cart_logic import ShoppingCart
from cart.billing import generate_bill
from backend.checkout import checkout
from backend.inventory import get_stock
from backend.transactions import get_all_transactions


class TestBilling(unittest.TestCase):

    def test_generate_bill(self):
        cart = ShoppingCart()
        cart.add_product("maggi")
        cart.add_product("maggi")
        cart.add_product("diet_coke")

        bill = generate_bill(cart)

        self.assertEqual(bill["total"], 80)
        self.assertEqual(len(bill["items"]), 2)

    def test_empty_cart_checkout(self):
        cart = ShoppingCart()

        with self.assertRaises(ValueError):
            checkout(cart)

    def test_insufficient_stock_checkout(self):
        cart = ShoppingCart()
        cart.items = {"maggi": 999999}

        stock_before = get_stock(2)
        transactions_before = len(get_all_transactions())

        with self.assertRaises(ValueError):
            checkout(cart)

        stock_after = get_stock(2)
        transactions_after = len(get_all_transactions())

        self.assertEqual(stock_before, stock_after)
        self.assertEqual(transactions_before, transactions_after)


if __name__ == "__main__":
    unittest.main()
