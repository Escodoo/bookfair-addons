# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .isbn import is_valid_isbn, normalize_isbn


class ProductTemplate(models.Model):
    _inherit = "product.template"

    isbn = fields.Char(
        string="ISBN",
        copy=False,
        index=True,
        help="ISBN-10 or ISBN-13 of the book, stored without hyphens.",
    )
    publisher_id = fields.Many2one(comodel_name="res.partner", string="Publisher")
    author = fields.Char()

    _sql_constraints = [
        ("isbn_uniq", "unique(isbn)", "There is already a product with this ISBN."),
    ]

    @api.constrains("isbn")
    def _check_isbn(self):
        for template in self:
            if template.isbn and not is_valid_isbn(template.isbn):
                raise ValidationError(_("Invalid ISBN: %s") % template.isbn)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("isbn"):
                vals["isbn"] = normalize_isbn(vals["isbn"])
        templates = super().create(vals_list)
        templates._bookfair_set_barcode_from_isbn()
        return templates

    def write(self, vals):
        if vals.get("isbn"):
            vals["isbn"] = normalize_isbn(vals["isbn"])
        res = super().write(vals)
        if vals.get("isbn"):
            self._bookfair_set_barcode_from_isbn()
        return res

    def _bookfair_set_barcode_from_isbn(self):
        """The EAN-13 printed on a book is its ISBN-13: use it as the barcode
        when the product has none, so a barcode reader finds the book."""
        for template in self:
            if (
                template.isbn
                and len(template.isbn) == 13
                and len(template.product_variant_ids) == 1
                and not template.barcode
            ):
                template.barcode = template.isbn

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
