# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class AccountAnalyticPlan(models.Model):
    _inherit = "account.analytic.plan"

    is_school_group = fields.Boolean(
        string="School Group",
        help="The analytic accounts of this plan are the schools (units) of a "
        "school group. Used by the income statement by school.",
    )
