# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64

from odoo import fields
from odoo.exceptions import UserError
from odoo.modules.module import get_module_resource
from odoo.tests.common import TransactionCase


class TestContractSign(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        with open(get_module_resource("sign_oca", "tests", "empty.pdf"), "rb") as pdf:
            data = base64.b64encode(pdf.read())
        cls.school_role = cls.env.ref("bookfair_contract_sign.sign_role_school")
        cls.bookfair_role = cls.env.ref("bookfair_contract_sign.sign_role_bookfair")
        cls.sign_template = cls.env["sign.oca.template"].create(
            {
                "name": "School contract",
                "data": data,
                "filename": "contract.pdf",
                "model_id": cls.env.ref("contract.model_contract_contract").id,
                "item_ids": [
                    (
                        0,
                        0,
                        {
                            "role_id": role.id,
                            "field_id": cls.env.ref("sign_oca.sign_field_signature").id,
                            "page": 1,
                            "position_x": 10 + index * 40,
                            "position_y": 80,
                            "width": 20,
                            "height": 5,
                        },
                    )
                    for index, role in enumerate((cls.school_role, cls.bookfair_role))
                ],
            }
        )
        cls.contract_template = cls.env["contract.template"].create(
            {"name": "School cycle 2027", "sign_template_id": cls.sign_template.id}
        )
        cls.school = cls.env["res.partner"].create(
            {"name": "School 8050", "email": "school@example.com"}
        )
        cls.contract = cls.env["contract.contract"].create(
            {
                "name": "School 8050 - cycle 2027",
                "partner_id": cls.school.id,
                "contract_template_id": cls.contract_template.id,
            }
        )

    def _sign_all(self, request):
        request.signer_ids.write({"signed_on": fields.Datetime.now()})
        request._check_signed()

    def test_send_creates_request_with_both_signers(self):
        request = self.contract.action_send_for_signature()
        self.assertEqual(request.state, "0_sent")
        self.assertEqual(request.contract_id, self.contract)
        self.assertEqual(
            set(request.signer_ids.mapped("partner_id").ids),
            {self.school.id, self.contract.company_id.partner_id.id},
        )
        self.assertEqual(self.contract.sign_state, "sent")
        self.assertEqual(self.contract.sign_request_count, 1)

    def test_signed_by_everyone(self):
        request = self.contract.action_send_for_signature()
        self._sign_all(request)
        self.assertEqual(request.state, "2_signed")
        self.assertEqual(self.contract.sign_state, "signed")
        self.assertTrue(self.contract.sign_date)
        attachment = self.env["ir.attachment"].search(
            [
                ("res_model", "=", "contract.contract"),
                ("res_id", "=", self.contract.id),
            ]
        )
        self.assertEqual(attachment.name, "%s.pdf" % request.name)
        self.assertIn(attachment, self.contract.message_ids.attachment_ids)

    def test_partially_signed_is_still_waiting(self):
        request = self.contract.action_send_for_signature()
        request.signer_ids[:1].signed_on = fields.Datetime.now()
        request._check_signed()
        self.assertEqual(self.contract.sign_state, "sent")

    def test_no_second_request_while_waiting(self):
        self.contract.action_send_for_signature()
        with self.assertRaises(UserError):
            self.contract.action_send_for_signature()

    def test_resend_after_cancel(self):
        request = self.contract.action_send_for_signature()
        request.cancel()
        self.assertEqual(self.contract.sign_state, "none")
        self.contract.action_send_for_signature()
        self.assertEqual(self.contract.sign_state, "sent")
        self.assertEqual(self.contract.sign_request_count, 2)

    def test_template_without_sign_template(self):
        self.contract_template.sign_template_id = False
        with self.assertRaisesRegex(UserError, "sign template"):
            self.contract.action_send_for_signature()

    def test_role_without_signer(self):
        self.bookfair_role.write(
            {"partner_selection_policy": "default", "default_partner_id": False}
        )
        with self.assertRaisesRegex(UserError, "role without signer"):
            self.contract.action_send_for_signature()
