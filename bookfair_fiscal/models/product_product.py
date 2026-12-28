# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from odoo.addons.bookfair_stock.models.isbn import is_valid_isbn, normalize_isbn


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model
    def _search_by_isbn(self, *codes):
        """First product whose ISBN is one of the codes (EAN or product code)."""
        for code in codes:
            isbn = normalize_isbn(code or "")
            if isbn and is_valid_isbn(isbn):
                product = self.search([("isbn", "=", isbn)], limit=1)
                if product:
                    return product
        return self.browse()

    def match_or_create_m2o(self, rec_dict, parent_dict, model=None):
        product = self._search_by_isbn(
            parent_dict.get("nfe40_cEANTrib"),
            parent_dict.get("nfe40_cEAN"),
            parent_dict.get("nfe40_cProd"),
        )
        if product:
            return product.id
        return super().match_or_create_m2o(rec_dict, parent_dict, model=model)
