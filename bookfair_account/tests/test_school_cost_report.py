# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestSchoolCostReport(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls, chart_template_ref=None):
        super().setUpClass(chart_template_ref=chart_template_ref)
        cls.report_model = cls.env["bookfair.school.cost.report"]
        cls.group = cls.env["account.analytic.plan"].create(
            {"name": "Test School Group", "is_school_group": True}
        )
        cls.school_a = cls.env["account.analytic.account"].create(
            {"name": "School 8050", "plan_id": cls.group.id}
        )
        cls.school_b = cls.env["account.analytic.account"].create(
            {"name": "School 8051", "plan_id": cls.group.id}
        )
        cls.book = cls.env["product.product"].create(
            {"name": "Math Book 6th Grade", "type": "consu"}
        )
        cls.publisher = cls.partner_a
        cls.customer = cls.partner_b

    @classmethod
    def _invoice(cls, move_type, partner, lines):
        move = cls.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": partner.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.book.id,
                            "quantity": quantity,
                            "price_unit": price,
                            "tax_ids": [(6, 0, [])],
                            "analytic_distribution": distribution,
                        },
                    )
                    for quantity, price, distribution in lines
                ],
            }
        )
        move.action_post()
        return move

    def _group(self, school, measures):
        groups = self.report_model.read_group(
            [("school_id", "=", school.id), ("product_id", "=", self.book.id)],
            measures,
            ["school_id"],
        )
        self.assertEqual(len(groups), 1)
        return groups[0]

    def test_average_cost_is_weighted_by_school(self):
        self._invoice(
            "in_invoice", self.publisher, [(10, 100, {str(self.school_a.id): 100})]
        )
        self._invoice(
            "in_invoice", self.publisher, [(10, 110, {str(self.school_a.id): 100})]
        )
        self._invoice(
            "in_invoice", self.publisher, [(20, 92, {str(self.school_b.id): 100})]
        )
        group_a = self._group(self.school_a, ["purchase_qty", "purchase_avg_cost"])
        self.assertAlmostEqual(group_a["purchase_qty"], 20)
        self.assertAlmostEqual(group_a["purchase_avg_cost"], 105)
        group_b = self._group(self.school_b, ["purchase_avg_cost:avg"])
        self.assertAlmostEqual(group_b["purchase_avg_cost"], 92)

    def test_one_bill_split_between_schools(self):
        self._invoice(
            "in_invoice",
            self.publisher,
            [(10, 90, {str(self.school_a.id): 50, str(self.school_b.id): 50})],
        )
        for school in (self.school_a, self.school_b):
            group = self._group(
                school, ["purchase_qty", "purchase_value", "purchase_avg_cost"]
            )
            self.assertAlmostEqual(group["purchase_qty"], 5)
            self.assertAlmostEqual(group["purchase_value"], 450)
            self.assertAlmostEqual(group["purchase_avg_cost"], 90)

    def test_sale_price_and_margin(self):
        self._invoice(
            "in_invoice", self.publisher, [(20, 105, {str(self.school_a.id): 100})]
        )
        self._invoice(
            "out_invoice", self.customer, [(5, 150, {str(self.school_a.id): 100})]
        )
        group = self._group(
            self.school_a,
            ["sale_avg_price", "unit_margin", "margin_percent", "estimated_margin"],
        )
        self.assertAlmostEqual(group["sale_avg_price"], 150)
        self.assertAlmostEqual(group["unit_margin"], 45)
        self.assertAlmostEqual(group["margin_percent"], 30)
        self.assertAlmostEqual(group["estimated_margin"], 225)

    def test_refund_reduces_the_quantity(self):
        self._invoice(
            "in_invoice", self.publisher, [(10, 100, {str(self.school_a.id): 100})]
        )
        self._invoice(
            "in_refund", self.publisher, [(2, 100, {str(self.school_a.id): 100})]
        )
        group = self._group(self.school_a, ["purchase_qty", "purchase_avg_cost"])
        self.assertAlmostEqual(group["purchase_qty"], 8)
        self.assertAlmostEqual(group["purchase_avg_cost"], 100)

    def test_line_without_school_is_left_out(self):
        self._invoice("in_invoice", self.publisher, [(10, 100, False)])
        self.assertFalse(self.report_model.search([("product_id", "=", self.book.id)]))

    def test_rows_show_their_own_side(self):
        self._invoice(
            "out_invoice", self.customer, [(4, 150, {str(self.school_b.id): 100})]
        )
        row = self.report_model.search(
            [("product_id", "=", self.book.id), ("school_id", "=", self.school_b.id)]
        )
        self.assertEqual(row.kind, "sale")
        self.assertEqual(row.partner_id, self.customer)
        self.assertAlmostEqual(row.sale_avg_price, 150)
        self.assertFalse(row.purchase_avg_cost)

    def test_service_is_left_out(self):
        fee = self.env["product.product"].create(
            {"name": "Contract Fee", "type": "service"}
        )
        move = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.customer.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": fee.id,
                            "quantity": 1,
                            "price_unit": 1500,
                            "tax_ids": [(6, 0, [])],
                            "analytic_distribution": {str(self.school_a.id): 100},
                        },
                    )
                ],
            }
        )
        move.action_post()
        self.assertFalse(self.report_model.search([("product_id", "=", fee.id)]))
