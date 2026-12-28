# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from types import SimpleNamespace

from odoo.tests.common import TransactionCase


class TestNfeIsbn(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.book = cls.env["product.product"].create(
            {"name": "Test Book", "isbn": "9788533302273"}
        )
        cls.wizard = cls.env["l10n_br_fiscal.document.import.wizard"]

    def test_wizard_matches_by_isbn_in_ean(self):
        xml_product = SimpleNamespace(cProd="ED-001", cEANTrib="9788533302273")
        self.assertEqual(self.wizard._match_product(xml_product), self.book)

    def test_wizard_matches_by_isbn_in_product_code(self):
        xml_product = SimpleNamespace(cProd="978-85-333-0227-3", cEANTrib="SEM GTIN")
        self.assertEqual(self.wizard._match_product(xml_product), self.book)

    def test_wizard_no_match(self):
        xml_product = SimpleNamespace(cProd="ED-999", cEANTrib="SEM GTIN")
        self.assertFalse(self.wizard._match_product(xml_product))

    def test_binding_matches_by_isbn(self):
        product_id = self.env["product.product"].match_or_create_m2o(
            {}, {"nfe40_cProd": "ED-001", "nfe40_cEANTrib": "9788533302273"}
        )
        self.assertEqual(product_id, self.book.id)
