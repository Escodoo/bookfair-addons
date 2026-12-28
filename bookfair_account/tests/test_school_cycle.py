# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestSchoolCycle(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        plan = cls.env["account.analytic.plan"].create(
            {"name": "Cycle Group", "is_school_group": True}
        )
        cls.school = cls.env["account.analytic.account"].create(
            {"name": "School 8050", "plan_id": plan.id}
        )
        cls.accounts = {}
        for index, key in enumerate(("packaging", "operating", "card_cash", "card_6x")):
            tag = cls.env.ref("bookfair_account.account_tag_school_%s" % key)
            cls.accounts[key] = cls.env["account.account"].create(
                {
                    "code": "5199%02d" % index,
                    "name": "Estimate %s" % key,
                    "account_type": "expense",
                    "tag_ids": [(6, 0, tag.ids)],
                }
            )
        cls.book = cls.env["product.product"].create({"name": "Book", "type": "consu"})
        cls.parent = cls.env["res.partner"].create({"name": "Parent"})
        move = cls.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": cls.parent.id,
                "invoice_date": date(2027, 2, 10),
                "date": date(2027, 2, 10),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.book.id,
                            "quantity": 1,
                            "price_unit": 10000,
                            "tax_ids": [(6, 0, [])],
                            "analytic_distribution": {str(cls.school.id): 100},
                        },
                    )
                ],
            }
        )
        move.action_post()

    def _cycle(self, **vals):
        return self.env["bookfair.school.cycle"].create(
            dict(
                {
                    "school_id": self.school.id,
                    "date_from": date(2027, 1, 1),
                    "date_to": date(2027, 6, 30),
                    "students": 300,
                    "packaging_per_student": 2.5,
                    "operating_per_student": 4.0,
                    "card_fee_ids": [
                        (
                            0,
                            0,
                            {
                                "payment_form": "cash",
                                "sales_share": 40,
                                "fee_percent": 2,
                            },
                        ),
                        (
                            0,
                            0,
                            {"payment_form": "6x", "sales_share": 60, "fee_percent": 5},
                        ),
                    ],
                },
                **vals
            )
        )

    def _amount(self, cycle, key):
        return sum(
            cycle.analytic_line_ids.filtered(
                lambda line: line.general_account_id == self.accounts[key]
            ).mapped("amount")
        )

    def test_estimates(self):
        cycle = self._cycle()
        self.assertAlmostEqual(cycle.net_sales, 10000)
        self.assertAlmostEqual(cycle.packaging_estimate, 750)
        self.assertAlmostEqual(cycle.operating_estimate, 1200)
        # 10,000 x 40% x 2% + 10,000 x 60% x 5%
        self.assertAlmostEqual(cycle.card_fee_estimate, 80 + 300)

    def test_generate_analytic_items_on_the_school(self):
        cycle = self._cycle()
        cycle.action_generate_estimates()
        self.assertEqual(cycle.state, "estimated")
        self.assertEqual(cycle.analytic_line_ids.account_id, self.school)
        self.assertEqual(
            set(cycle.analytic_line_ids.mapped("date")), {date(2027, 6, 30)}
        )
        self.assertAlmostEqual(self._amount(cycle, "packaging"), -750)
        self.assertAlmostEqual(self._amount(cycle, "operating"), -1200)
        self.assertAlmostEqual(self._amount(cycle, "card_cash"), -80)
        self.assertAlmostEqual(self._amount(cycle, "card_6x"), -300)
        self.assertFalse(cycle.analytic_line_ids.move_line_id)

    def test_generate_again_replaces(self):
        cycle = self._cycle()
        cycle.action_generate_estimates()
        cycle.students = 100
        cycle.action_generate_estimates()
        self.assertAlmostEqual(self._amount(cycle, "packaging"), -250)
        self.assertEqual(len(cycle.analytic_line_ids), 4)

    def test_estimates_reach_the_income_statement_source(self):
        cycle = self._cycle()
        cycle.action_generate_estimates()
        self.env.flush_all()
        rows = self.env["mis.account.analytic.line"].search(
            [("analytic_line_id", "in", cycle.analytic_line_ids.ids)]
        )
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(rows.mapped("is_school_group")))

    def test_reset(self):
        cycle = self._cycle()
        cycle.action_generate_estimates()
        cycle.action_reset_estimates()
        self.assertFalse(cycle.analytic_line_ids)
        self.assertEqual(cycle.state, "draft")

    def test_missing_account(self):
        self.accounts["card_6x"].tag_ids = False
        with self.assertRaises(UserError):
            self._cycle().action_generate_estimates()

    def test_shares_over_100(self):
        with self.assertRaises(ValidationError):
            self._cycle(
                card_fee_ids=[
                    (
                        0,
                        0,
                        {"payment_form": "cash", "sales_share": 70, "fee_percent": 2},
                    ),
                    (0, 0, {"payment_form": "6x", "sales_share": 40, "fee_percent": 5}),
                ]
            )

    def test_end_before_start(self):
        with self.assertRaises(ValidationError):
            self._cycle(date_from=date(2027, 7, 1))
