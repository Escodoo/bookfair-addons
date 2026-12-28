# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestContractShare(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        plan = cls.env["account.analytic.plan"].create(
            {"name": "Share Group", "is_school_group": True}
        )
        analytic = cls.env["account.analytic.account"]
        cls.school = analytic.create({"name": "School 8050", "plan_id": plan.id})
        cls.other_school = analytic.create({"name": "School 8051", "plan_id": plan.id})
        cls.book = cls.env["product.product"].create({"name": "Book", "type": "consu"})
        cls.parent = cls.env["res.partner"].create({"name": "Parent"})
        cls.formula = cls.env.ref("bookfair_account.formula_school_net_sales")
        share_product = cls.env["product.product"].create(
            {"name": "School Share", "type": "service"}
        )
        cls.contract = cls.env["contract.contract"].create(
            {
                "name": "Share of School 8050",
                "partner_id": cls.parent.id,
                "contract_type": "purchase",
                "contract_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": share_product.id,
                            "name": "Share 15%",
                            "qty_type": "variable",
                            "qty_formula_id": cls.formula.id,
                            "price_unit": 0.15,
                            "recurring_rule_type": "monthly",
                            "recurring_interval": 1,
                            "date_start": date(2026, 11, 1),
                            "analytic_distribution": {str(cls.school.id): 100},
                        },
                    )
                ],
            }
        )
        cls.line = cls.contract.contract_line_ids

    def _invoice(self, amount, school, when, move_type="out_invoice"):
        move = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.parent.id,
                "invoice_date": when,
                "date": when,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.book.id,
                            "quantity": 1,
                            "price_unit": amount,
                            "tax_ids": [(6, 0, [])],
                            "analytic_distribution": {str(school.id): 100},
                        },
                    )
                ],
            }
        )
        move.action_post()
        return move

    def _quantity(self):
        return self.line._get_quantity_to_invoice(
            date(2026, 11, 1), date(2026, 11, 30), date(2026, 12, 1)
        )

    def test_net_sales_of_the_school_in_the_period(self):
        self._invoice(3000, self.school, date(2026, 11, 10))
        self._invoice(1500, self.school, date(2026, 11, 20))
        self._invoice(999, self.other_school, date(2026, 11, 20))
        self._invoice(777, self.school, date(2026, 10, 31))
        self.assertAlmostEqual(self._quantity(), 4500)

    def test_returns_reduce_the_base(self):
        self._invoice(4500, self.school, date(2026, 11, 10))
        self._invoice(500, self.school, date(2026, 11, 15), move_type="out_refund")
        self.assertAlmostEqual(self._quantity(), 4000)

    def test_invoice_of_the_share(self):
        """The example of the validation: 4,500 of sales at 15% = 675."""
        self._invoice(4500, self.school, date(2026, 11, 10))
        quantity = self._quantity()
        self.assertAlmostEqual(quantity * self.line.price_unit, 675)

    def test_school_from_the_contract(self):
        self.line.analytic_distribution = False
        self.contract.group_id = self.school
        self._invoice(1000, self.school, date(2026, 11, 10))
        self.assertAlmostEqual(self._quantity(), 1000)

    def test_no_school_no_base(self):
        self.line.analytic_distribution = False
        self._invoice(1000, self.school, date(2026, 11, 10))
        self.assertAlmostEqual(self._quantity(), 0)
