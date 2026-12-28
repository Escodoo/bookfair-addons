# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ContractTemplate(models.Model):
    _inherit = "contract.template"

    sign_template_id = fields.Many2one(
        comodel_name="sign.oca.template",
        string="Sign Template",
        domain="[('model_id.model', '=', 'contract.contract')]",
        help="Document sent for signature by the contracts of this template.",
    )
