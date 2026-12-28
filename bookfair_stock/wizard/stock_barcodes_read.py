# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from ..models.isbn import normalize_isbn


class WizStockBarcodesRead(models.AbstractModel):
    _inherit = "wiz.stock.barcodes.read"

    def process_barcode_product_id(self):
        return super(
            WizStockBarcodesRead, self.with_context(bookfair_stock_barcode=True)
        ).process_barcode_product_id()

    def _barcode_domain(self, barcode):
        """A product without the barcode read is found by its ISBN, with or
        without hyphens, or by its internal reference."""
        domain = super()._barcode_domain(barcode)
        if (
            not self.env.context.get("bookfair_stock_barcode")
            or self.env.context.get("barcode_domain_field")
            or self.env["product.product"].search_count(domain)
        ):
            return domain
        isbn = normalize_isbn(barcode or "")
        if (
            isbn
            and len(isbn) in (10, 13)
            and (self.env["product.product"].search_count([("isbn", "=", isbn)]))
        ):
            return [("isbn", "=", isbn)]
        return [("default_code", "=", barcode)]
