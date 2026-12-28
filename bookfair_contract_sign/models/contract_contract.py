# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ContractContract(models.Model):
    _inherit = "contract.contract"

    sign_request_ids = fields.One2many(
        comodel_name="sign.oca.request",
        inverse_name="contract_id",
        string="Sign Requests",
    )
    sign_request_count = fields.Integer(compute="_compute_sign_state")
    sign_state = fields.Selection(
        [
            ("none", "Not Sent"),
            ("sent", "Waiting for Signature"),
            ("signed", "Signed"),
        ],
        string="Signature",
        compute="_compute_sign_state",
        store=True,
    )
    sign_date = fields.Datetime(
        string="Signed on",
        compute="_compute_sign_state",
        store=True,
        help="When the last signer signed the latest request.",
    )

    @api.depends("sign_request_ids.state", "sign_request_ids.signer_ids.signed_on")
    def _compute_sign_state(self):
        for contract in self:
            requests = contract.sign_request_ids.filtered(
                lambda r: r.state != "3_cancel"
            )
            contract.sign_request_count = len(contract.sign_request_ids)
            last = requests.sorted("id")[-1:]
            if not last:
                contract.sign_state = "none"
                contract.sign_date = False
            elif last.state == "2_signed":
                contract.sign_state = "signed"
                contract.sign_date = max(last.signer_ids.mapped("signed_on"))
            else:
                contract.sign_state = "sent"
                contract.sign_date = False

    def _get_sign_template(self):
        self.ensure_one()
        return self.contract_template_id.sign_template_id

    def action_send_for_signature(self):
        requests = self.env["sign.oca.request"]
        for contract in self:
            template = contract._get_sign_template()
            if not template:
                raise UserError(
                    _(
                        "Set the sign template on the contract template of %s.",
                        contract.display_name,
                    )
                )
            if contract.sign_request_ids.filtered(lambda r: r.state == "0_sent"):
                raise UserError(
                    _("%s already has a request waiting for signature.")
                    % contract.display_name
                )
            vals = template._prepare_sign_oca_request_vals_from_record(contract)
            missing = [
                signer for signer in vals["signer_ids"] if not signer[2]["partner_id"]
            ]
            if missing:
                raise UserError(
                    _(
                        "The sign template %s has a role without signer for this "
                        "contract. Check the partner of the roles.",
                        template.display_name,
                    )
                )
            request = self.env["sign.oca.request"].create(vals)
            request.action_send()
            requests |= request
        return requests

    def action_view_sign_requests(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "sign_oca.sign_oca_request_act_window"
        )
        action["domain"] = [("id", "in", self.sign_request_ids.ids)]
        action["context"] = {"create": False}
        return action
