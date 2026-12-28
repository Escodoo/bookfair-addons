# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestSaleReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.report = cls.env["bookfair.sale.report"]
        plan_model = cls.env["account.analytic.plan"]
        analytic = cls.env["account.analytic.account"]
        cls.group = plan_model.create({"name": "Test Group", "is_school_group": True})
        cls.sector_plan = plan_model.create({"name": "Test Sector"})
        cls.school_a = analytic.create({"name": "School 8050", "plan_id": cls.group.id})
        cls.school_b = analytic.create({"name": "School 8051", "plan_id": cls.group.id})
        cls.sector = analytic.create(
            {"name": "Logistics", "plan_id": cls.sector_plan.id}
        )
        cls.book = cls.env["product.product"].create(
            {"name": "Math Book 6th Grade", "type": "consu"}
        )
        cls.customer = cls.env["res.partner"].create({"name": "Parent (Layers)"})

    def _invoice(self, lines, move_type="out_invoice"):
        move = self.env["account.move"].create(
            {
                "move_type": move_type,
                "partner_id": self.customer.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        dict(
                            {
                                "product_id": self.book.id,
                                "tax_ids": [(6, 0, [])],
                            },
                            **line
                        ),
                    )
                    for line in lines
                ],
            }
        )
        move.action_post()
        return move

    def _rows(self, move):
        return self.report.search([("move_id", "=", move.id)])

    def _set_subtotal(self, move, subtotal):
        """The fiscal discount lives on the fiscal document line; without a
        fiscal operation in the test, write the subtotal it would give."""
        line = move.invoice_line_ids
        self.env.cr.execute(
            "UPDATE account_move_line SET price_subtotal = %s WHERE id = %s",
            (subtotal, line.id),
        )
        line.invalidate_recordset()

    def test_discount_and_net_value(self):
        move = self._invoice(
            [
                {
                    "quantity": 10,
                    "price_unit": 100,
                    "analytic_distribution": {str(self.school_a.id): 100},
                }
            ]
        )
        self._set_subtotal(move, 900)
        row = self._rows(move)
        self.assertEqual(row.kind, "sale")
        self.assertEqual(row.school_id, self.school_a)
        self.assertAlmostEqual(row.quantity, 10)
        self.assertAlmostEqual(row.gross_value, 1000)
        self.assertAlmostEqual(row.discount_value, 100)
        self.assertAlmostEqual(row.net_value, 900)
        self.assertAlmostEqual(row.margin_value, 900)
        self.assertFalse(row.is_courtesy)

    def test_return_is_negative(self):
        move = self._invoice(
            [
                {
                    "quantity": 2,
                    "price_unit": 100,
                    "analytic_distribution": {str(self.school_a.id): 100},
                }
            ],
            move_type="out_refund",
        )
        row = self._rows(move)
        self.assertEqual(row.kind, "refund")
        self.assertAlmostEqual(row.quantity, -2)
        self.assertAlmostEqual(row.net_value, -200)
        self.assertAlmostEqual(row.refund_value, 200)

    def test_courtesy_has_no_net_value(self):
        move = self._invoice(
            [
                {
                    "quantity": 3,
                    "price_unit": 100,
                    "analytic_distribution": {str(self.school_a.id): 100},
                }
            ]
        )
        self._set_subtotal(move, 0)
        row = self._rows(move)
        self.assertTrue(row.is_courtesy)
        self.assertAlmostEqual(row.courtesy_value, 300)
        self.assertAlmostEqual(row.discount_value, 0)
        self.assertAlmostEqual(row.net_value, 0)

    def test_split_between_schools_ignores_the_sector(self):
        move = self._invoice(
            [
                {
                    "quantity": 10,
                    "price_unit": 100,
                    "analytic_distribution": {
                        str(self.school_a.id): 60,
                        str(self.school_b.id): 40,
                        str(self.sector.id): 100,
                    },
                }
            ]
        )
        rows = self._rows(move)
        self.assertEqual(rows.school_id, self.school_a | self.school_b)
        self.assertAlmostEqual(sum(rows.mapped("net_value")), 1000)
        row_a = rows.filtered(lambda r: r.school_id == self.school_a)
        self.assertAlmostEqual(row_a.quantity, 6)
        self.assertAlmostEqual(row_a.net_value, 600)

    def test_line_without_school_counts_once(self):
        move = self._invoice(
            [
                {
                    "quantity": 1,
                    "price_unit": 100,
                    "analytic_distribution": {str(self.sector.id): 100},
                }
            ]
        )
        row = self._rows(move)
        self.assertEqual(len(row), 1)
        self.assertFalse(row.school_id)
        self.assertFalse(row.is_school_group)
        self.assertAlmostEqual(row.net_value, 100)

    def test_sale_order_of_the_line(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "order_line": [
                    (0, 0, {"product_id": self.book.id, "product_uom_qty": 1})
                ],
            }
        )
        move = self._invoice(
            [
                {
                    "quantity": 1,
                    "price_unit": 100,
                    "sale_line_ids": [(6, 0, order.order_line.ids)],
                }
            ]
        )
        self.assertEqual(self._rows(move).order_id, order)

    def test_read_group_by_school(self):
        self._invoice(
            [
                {
                    "quantity": 4,
                    "price_unit": 50,
                    "analytic_distribution": {str(self.school_b.id): 100},
                }
            ]
        )
        groups = self.report.read_group(
            [("school_id", "=", self.school_b.id)],
            ["net_value:sum", "gross_value:sum"],
            ["school_id"],
        )
        self.assertAlmostEqual(groups[0]["net_value"], 200)
