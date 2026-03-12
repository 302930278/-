from pathlib import Path
import tempfile
import unittest

from store.service import add_product, bootstrap, dashboard_stats, list_products, record_sale


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        bootstrap(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_list_product(self):
        add_product(self.db_path, "可乐", "饮料", 3.5, 10)
        products = list_products(self.db_path)
        self.assertEqual(len(products), 1)
        self.assertEqual(products[0]["name"], "可乐")

    def test_record_sale_updates_stock_and_revenue(self):
        add_product(self.db_path, "面包", "食品", 5.0, 20)
        product_id = list_products(self.db_path)[0]["id"]
        ok, _ = record_sale(self.db_path, product_id, 3)
        self.assertTrue(ok)
        stats = dashboard_stats(self.db_path)
        self.assertEqual(stats["inventory_count"], 17)
        self.assertEqual(stats["sales_count"], 1)
        self.assertAlmostEqual(stats["revenue"], 15.0)


if __name__ == "__main__":
    unittest.main()
