# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class StockBarcodesOptionGroup(models.Model):
    _inherit = "stock.barcodes.option.group"

    only_planned_products = fields.Boolean(
        string="Only Products of the Transfer",
        help="Refuse a product that is not in the transfer or in the batch "
        "being read, as in the assembly guide.",
    )
