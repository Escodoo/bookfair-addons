# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models


class SignOcaRequest(models.Model):
    _inherit = "sign.oca.request"

    contract_id = fields.Many2one(
        comodel_name="contract.contract",
        compute="_compute_contract_id",
        store=True,
        index=True,
    )

    @api.depends("record_ref")
    def _compute_contract_id(self):
        for request in self:
            record = request.record_ref
            request.contract_id = (
                record.id if record and record._name == "contract.contract" else False
            )

    def _signed_hook(self):
        res = super()._signed_hook()
        for request in self.filtered("contract_id"):
            attachment = self.env["ir.attachment"].create(
                {
                    "name": "%s.pdf" % request.name,
                    "datas": request.data,
                    "res_model": "contract.contract",
                    "res_id": request.contract_id.id,
                    "mimetype": "application/pdf",
                }
            )
            request.contract_id.message_post(
                body=_("Signed by everyone: %s") % request.name,
                attachment_ids=attachment.ids,
            )
        return res
