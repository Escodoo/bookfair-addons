# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger


class TestIsbn(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # the company partner avoids fields that l10n-brazil makes required
        # on res.partner
        cls.publisher = cls.env.company.partner_id
        cls.book = cls.env["product.template"].create(
            {
                "name": "Test Book",
                "isbn": "978-85-333-0227-3",
                "publisher_id": cls.publisher.id,
                "author": "Test Author",
            }
        )

    def test_isbn_is_normalized(self):
        self.assertEqual(self.book.isbn, "9788533302273")
        self.book.write({"isbn": "0-306-40615-2"})
        self.assertEqual(self.book.isbn, "0306406152")

    def test_isbn_10_with_x(self):
        book = self.env["product.template"].create(
            {"name": "Book X", "isbn": "0-8044-2957-X"}
        )
        self.assertEqual(book.isbn, "080442957X")

    def test_invalid_isbn(self):
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {"name": "Bad Book", "isbn": "978-85-333-0227-4"}
            )
        with self.assertRaises(ValidationError):
            self.env["product.template"].create({"name": "Bad Book", "isbn": "12345"})

    def test_isbn_unique(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError):
            with self.cr.savepoint():
                self.env["product.template"].create(
                    {"name": "Same Book", "isbn": "9788533302273"}
                )

    def test_search_by_isbn(self):
        variant = self.book.product_variant_id
        for term in ("978-85-333-0227-3", "9788533302273"):
            found = self.env["product.product"].name_search(term)
            self.assertEqual([res[0] for res in found], [variant.id])
            found = self.env["product.template"].name_search(term)
            self.assertEqual([res[0] for res in found], [self.book.id])
        self.assertEqual(
            self.env["product.template"].search([("isbn", "=", "9788533302273")]),
            self.book,
        )

    def test_name_search_keeps_default_behavior(self):
        found = self.env["product.template"].name_search("Test Book")
        self.assertIn(self.book.id, [res[0] for res in found])

    def test_barcode_from_isbn13(self):
        template = self.env["product.template"].create(
            {"name": "Livro EAN", "isbn": "978-0-306-40615-7"}
        )
        self.assertEqual(template.barcode, "9780306406157")

    def test_barcode_kept(self):
        template = self.env["product.template"].create(
            {"name": "Livro com EAN", "barcode": "7890000000017"}
        )
        template.isbn = "978-0-306-40615-7"
        self.assertEqual(template.barcode, "7890000000017")
        isbn10 = self.env["product.template"].create(
            {"name": "Livro ISBN-10", "isbn": "0-306-40615-2"}
        )
        self.assertFalse(isbn10.barcode)
