from pathlib import Path
from unittest import TestCase, main

from cross_border_profit_agent.csv_import import normalize_header, parse_csv, supplier_offers_from_csv


SAMPLE_CSV = """商品标题,单价,起订量,国内运费,供应商评分
Silicone Mat,8.50,100,60,4.7
Cotton Towel,12.00,50,30,4.5
"""


class CsvImportTests(TestCase):
    def setUp(self):
        self.tmp = Path("_test_suppliers.csv")
        self.tmp.write_text(SAMPLE_CSV, encoding="utf-8-sig")

    def tearDown(self):
        if self.tmp.exists():
            self.tmp.unlink()

    def test_normalize_header_chinese(self):
        self.assertEqual(normalize_header("商品标题"), "title")
        self.assertEqual(normalize_header("单价"), "unit_price_cny")
        self.assertEqual(normalize_header("起订量"), "moq")

    def test_normalize_header_english(self):
        self.assertEqual(normalize_header("title"), "title")
        self.assertEqual(normalize_header("price"), "unit_price_cny")

    def test_parse_csv_returns_rows(self):
        rows = parse_csv(str(self.tmp))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Silicone Mat")
        self.assertEqual(rows[0]["unit_price_cny"], "8.50")
        self.assertEqual(rows[1]["title"], "Cotton Towel")

    def test_supplier_offers_from_csv(self):
        offers = supplier_offers_from_csv(str(self.tmp))
        self.assertEqual(len(offers), 2)
        self.assertEqual(float(offers[0].unit_price_cny), 8.50)
        self.assertEqual(offers[0].moq, 100)
        self.assertEqual(float(offers[0].domestic_shipping_cny), 60)
        self.assertAlmostEqual(float(offers[0].supplier_score), 4.7)


if __name__ == "__main__":
    main()