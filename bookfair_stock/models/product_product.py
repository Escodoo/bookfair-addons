# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from .isbn import normalize_isbn


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model
    def _name_search(
        self, name, args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        isbn = normalize_isbn(name or "")
        if isbn and len(isbn) in (10, 13):
            ids = self._search(
                [("isbn", "=", isbn)] + list(args or []),
                limit=limit,
                access_rights_uid=name_get_uid,
            )
            if ids:
                return ids
        return super()._name_search(
            name, args=args, operator=operator, limit=limit, name_get_uid=name_get_uid
        )
