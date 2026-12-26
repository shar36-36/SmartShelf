
import unittest

from backend.database import connect_db
from backend.inventory import (
    get_stock,
    get_all_inventory,
    update_stock,
    update_display_quantity
)


class TestDatabase(unittest.TestCase):

    def test_database_connection(self):
        connection = connect_db()
        self.assertIsNotNone(connection)
        connection.close()

    def test_products_exist(self):
        inventory = get_all_inventory()
        self.assertEqual(len(inventory), 4)

    def test_get_stock(self):
        stock = get_stock(2)
        self.assertIsInstance(stock, int)

    def test_invalid_product_stock(self):
        self.assertIsNone(get_stock(999))

    def test_negative_stock_rejected(self):
        with self.assertRaises(ValueError):
            update_stock(2, -1)

    def test_negative_display_quantity_rejected(self):
        with self.assertRaises(ValueError):
            update_display_quantity(2, -1)


if __name__ == "__main__":
    unittest.main()
