
import unittest

from cart.cart_logic import ShoppingCart


class TestShoppingCart(unittest.TestCase):

    def setUp(self):
        self.cart = ShoppingCart()

    def test_add_product(self):
        self.cart.add_product("maggi")
        self.assertEqual(self.cart.items["maggi"], 1)

    def test_remove_product(self):
        self.cart.add_product("maggi")
        self.cart.remove_product("maggi")
        self.assertEqual(self.cart.items, {})

    def test_calculate_total(self):
        self.cart.add_product("maggi")
        self.cart.add_product("diet_coke")
        self.assertEqual(self.cart.calculate_total(), 65)

    def test_pickup_event(self):
        self.cart.handle_product_event("oreo", "pickup")
        self.assertEqual(self.cart.items["oreo"], 1)

    def test_return_event(self):
        self.cart.add_product("oreo")
        self.cart.handle_product_event("oreo", "return")
        self.assertEqual(self.cart.items, {})

    def test_invalid_product(self):
        with self.assertRaises(ValueError):
            self.cart.add_product("unknown_product")

    def test_return_missing_product(self):
        with self.assertRaises(ValueError):
            self.cart.handle_product_event("maggi", "return")

    def test_invalid_event(self):
        with self.assertRaises(ValueError):
            self.cart.handle_product_event("maggi", "something")

    def test_clear_cart(self):
        self.cart.add_product("maggi")
        self.cart.clear()
        self.assertEqual(self.cart.items, {})


if __name__ == "__main__":
    unittest.main()
