# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestSchoolIncomeStatement(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["account.analytic.plan"].search([]).write({"is_school_group": False})
        cls.group = cls.env["account.analytic.plan"].create(
            {"name": "Test Group", "is_school_group": True}
        )
        cls.other_plan = cls.env["account.analytic.plan"].create({"name": "Sector"})
        cls.school_a = cls.env["account.analytic.account"].create(
            {"name": "School A", "plan_id": cls.group.id}
        )
        cls.school_b = cls.env["account.analytic.account"].create(
            {"name": "School B", "plan_id": cls.group.id}
        )
        cls.sector = cls.env["account.analytic.account"].create(
            {"name": "Logistics", "plan_id": cls.other_plan.id}
        )
        cls.wizard_model = cls.env["bookfair.school.income.statement"]

    def test_one_column_per_school_and_total(self):
        wizard = self.wizard_model.create({})
        action = wizard.action_open()
        instance = self.env["mis.report.instance"].browse(action["res_id"])
        self.assertTrue(instance.temporary)
        self.assertEqual(
            instance.period_ids.mapped("name"), ["School A", "School B", "Total"]
        )
        self.assertNotIn(str(self.sector.id), instance.period_ids[2].analytic_domain)

    def test_one_column_per_group(self):
        wizard = self.wizard_model.create({"column_by": "group"})
        action = wizard.action_open()
        instance = self.env["mis.report.instance"].browse(action["res_id"])
        self.assertEqual(instance.period_ids.mapped("name"), ["Test Group"])

    def test_no_school(self):
        self.group.is_school_group = False
        with self.assertRaises(UserError):
            self.wizard_model.create({}).action_open()
