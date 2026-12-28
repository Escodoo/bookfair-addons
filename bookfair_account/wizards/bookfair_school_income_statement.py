# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date


class BookfairSchoolIncomeStatement(models.TransientModel):
    _name = "bookfair.school.income.statement"
    _description = "Income Statement by School"

    date_from = fields.Date(
        required=True, default=lambda self: fields.Date.today().replace(month=1, day=1)
    )
    date_to = fields.Date(
        required=True,
        default=lambda self: fields.Date.today().replace(month=12, day=31),
    )
    column_by = fields.Selection(
        [("school", "School"), ("group", "School Group")],
        string="One Column per",
        required=True,
        default="school",
    )
    plan_ids = fields.Many2many(
        comodel_name="account.analytic.plan",
        string="School Groups",
        domain=[("is_school_group", "=", True)],
        help="Leave empty to use every school group.",
    )
    analytic_account_ids = fields.Many2many(
        comodel_name="account.analytic.account",
        string="Schools",
        domain="[('plan_id.is_school_group', '=', True)]",
        help="Leave empty to use every school of the selected groups.",
    )
    with_total = fields.Boolean(string="Total Column", default=True)
    target_move = fields.Selection(
        [("posted", "All Posted Entries"), ("all", "All Entries")],
        required=True,
        default="posted",
    )

    @api.onchange("plan_ids")
    def _onchange_plan_ids(self):
        if self.plan_ids:
            self.analytic_account_ids = self.analytic_account_ids.filtered(
                lambda account: account.plan_id in self.plan_ids
            )

    def _get_schools(self):
        self.ensure_one()
        if self.analytic_account_ids:
            return self.analytic_account_ids
        domain = [("plan_id.is_school_group", "=", True)]
        if self.plan_ids:
            domain.append(("plan_id", "in", self.plan_ids.ids))
        return self.env["account.analytic.account"].search(domain)

    def _prepare_period(self, name, sequence, domain):
        return {
            "name": name,
            "sequence": sequence,
            "mode": "fix",
            "manual_date_from": self.date_from,
            "manual_date_to": self.date_to,
            "analytic_domain": repr(domain),
        }

    def _prepare_periods(self, schools):
        periods = []
        if self.column_by == "school":
            for sequence, school in enumerate(schools, start=1):
                periods.append(
                    self._prepare_period(
                        school.name,
                        sequence,
                        [("analytic_account_id", "=", school.id)],
                    )
                )
        else:
            for sequence, plan in enumerate(schools.plan_id, start=1):
                group_schools = schools.filtered(lambda s, p=plan: s.plan_id == p)
                periods.append(
                    self._prepare_period(
                        plan.display_name,
                        sequence,
                        [("analytic_account_id", "in", group_schools.ids)],
                    )
                )
        if self.with_total and len(periods) > 1:
            periods.append(
                self._prepare_period(
                    _("Total"),
                    len(periods) + 1,
                    [("analytic_account_id", "in", schools.ids)],
                )
            )
        return periods

    def _prepare_instance(self, schools):
        report = self.env.ref("bookfair_account.school_income_statement")
        search_view = self.env.ref(
            "bookfair_account.mis_account_analytic_line_view_search"
        )
        return {
            "name": _(
                "Income Statement by School: %(date_from)s to %(date_to)s",
                date_from=format_date(self.env, self.date_from),
                date_to=format_date(self.env, self.date_to),
            ),
            "report_id": report.id,
            "temporary": True,
            "target_move": self.target_move,
            "widget_search_view_id": search_view.id,
            "period_ids": [(0, 0, period) for period in self._prepare_periods(schools)],
        }

    def action_open(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("The start date must be before the end date."))
        schools = self._get_schools()
        if not schools:
            raise UserError(
                _(
                    "There is no school to show. Mark the analytic plans of the "
                    "school groups as School Group."
                )
            )
        instance = self.env["mis.report.instance"].create(
            self._prepare_instance(schools)
        )
        return instance.preview()
