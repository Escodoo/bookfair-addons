# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

PAYMENT_FORMS = [
    ("cash", "Cash / One Installment"),
    ("6x", "6 Installments"),
    ("7x", "7 Installments"),
    ("12x", "12 Installments"),
]


class BookfairSchoolCycle(models.Model):
    _name = "bookfair.school.cycle"
    _description = "School Cycle"
    _inherit = ["mail.thread"]
    _order = "date_from desc, school_id"

    name = fields.Char(compute="_compute_name", store=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    school_id = fields.Many2one(
        "account.analytic.account",
        string="School",
        required=True,
        domain="[('plan_id.is_school_group', '=', True)]",
        tracking=True,
    )
    date_from = fields.Date(string="Start", required=True, tracking=True)
    date_to = fields.Date(string="End", required=True, tracking=True)
    students = fields.Integer(tracking=True)
    packaging_per_student = fields.Monetary(
        string="Packaging per Student", currency_field="currency_id", tracking=True
    )
    operating_per_student = fields.Monetary(
        string="Operating Cost per Student",
        currency_field="currency_id",
        tracking=True,
    )
    card_fee_ids = fields.One2many(
        "bookfair.school.cycle.card.fee", "cycle_id", string="Card Fees"
    )
    net_sales = fields.Monetary(
        compute="_compute_estimates",
        currency_field="currency_id",
        help="Net sales of the school in the cycle (Sales by Order and Item).",
    )
    packaging_estimate = fields.Monetary(
        compute="_compute_estimates", currency_field="currency_id"
    )
    operating_estimate = fields.Monetary(
        compute="_compute_estimates", currency_field="currency_id"
    )
    card_fee_estimate = fields.Monetary(
        compute="_compute_estimates", currency_field="currency_id"
    )
    analytic_line_ids = fields.One2many(
        "account.analytic.line", "bookfair_cycle_id", string="Estimates"
    )
    state = fields.Selection(
        [("draft", "Draft"), ("estimated", "Estimated")],
        default="draft",
        required=True,
        tracking=True,
    )

    @api.depends("school_id", "date_from", "date_to")
    def _compute_name(self):
        for cycle in self:
            cycle.name = "%s (%s - %s)" % (
                cycle.school_id.name or "",
                cycle.date_from or "",
                cycle.date_to or "",
            )

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for cycle in self:
            if cycle.date_from > cycle.date_to:
                raise ValidationError(_("The cycle must end after it starts."))

    @api.constrains("card_fee_ids")
    def _check_card_share(self):
        for cycle in self:
            if sum(cycle.card_fee_ids.mapped("sales_share")) > 100.0 + 1e-6:
                raise ValidationError(
                    _("The shares of the payment forms add up to more than 100%.")
                )

    @api.depends(
        "school_id",
        "date_from",
        "date_to",
        "students",
        "packaging_per_student",
        "operating_per_student",
        "card_fee_ids.sales_share",
        "card_fee_ids.fee_percent",
    )
    def _compute_estimates(self):
        for cycle in self:
            cycle.net_sales = cycle._get_net_sales()
            cycle.packaging_estimate = cycle.students * cycle.packaging_per_student
            cycle.operating_estimate = cycle.students * cycle.operating_per_student
            cycle.card_fee_estimate = sum(
                cycle.card_fee_ids.mapped(lambda fee: fee._estimate(cycle.net_sales))
            )

    def _get_net_sales(self):
        self.ensure_one()
        if not (self.school_id and self.date_from and self.date_to):
            return 0.0
        return self.env["bookfair.sale.report"]._school_net_sales(
            self.school_id, self.date_from, self.date_to, company=self.company_id
        )

    def _get_tag_account(self, key):
        self.ensure_one()
        tag = self.env.ref("bookfair_account.account_tag_school_%s" % key)
        account = self.env["account.account"].search(
            [("tag_ids", "in", tag.id), ("company_id", "=", self.company_id.id)],
            limit=1,
        )
        if not account:
            raise UserError(
                _(
                    "There is no account with the tag %(tag)s in %(company)s for "
                    "the estimate.",
                    tag=tag.name,
                    company=self.company_id.name,
                )
            )
        return account

    def _prepare_estimate(self, key, amount, label):
        self.ensure_one()
        return {
            "name": _("Estimate: %(label)s - %(cycle)s", label=label, cycle=self.name),
            "date": self.date_to,
            "account_id": self.school_id.id,
            "general_account_id": self._get_tag_account(key).id,
            "amount": -amount,
            "company_id": self.company_id.id,
            "bookfair_cycle_id": self.id,
        }

    def _prepare_estimates(self):
        self.ensure_one()
        values = []
        if self.packaging_estimate:
            values.append(
                self._prepare_estimate(
                    "packaging", self.packaging_estimate, _("Packaging")
                )
            )
        if self.operating_estimate:
            values.append(
                self._prepare_estimate(
                    "operating", self.operating_estimate, _("Operating Cost")
                )
            )
        for fee in self.card_fee_ids:
            amount = fee._estimate(self.net_sales)
            if amount:
                values.append(
                    self._prepare_estimate(
                        "card_%s" % fee.payment_form,
                        amount,
                        _("Card Fee %s", fee._payment_form_label()),
                    )
                )
        return values

    def action_generate_estimates(self):
        """Replace the estimates of the cycle by analytic items on the school.

        The income statement by school reads the analytic items, so the
        estimates show in it without any journal entry.
        """
        for cycle in self:
            cycle.analytic_line_ids.unlink()
            self.env["account.analytic.line"].create(cycle._prepare_estimates())
            cycle.state = "estimated"
        return True

    def action_reset_estimates(self):
        self.analytic_line_ids.unlink()
        self.write({"state": "draft"})
        return True


class BookfairSchoolCycleCardFee(models.Model):
    _name = "bookfair.school.cycle.card.fee"
    _description = "Card Fee of a School Cycle"

    cycle_id = fields.Many2one(
        "bookfair.school.cycle", required=True, ondelete="cascade"
    )
    payment_form = fields.Selection(PAYMENT_FORMS, required=True)
    sales_share = fields.Float(
        string="Share of Sales (%)",
        help="Part of the net sales of the school paid in this form.",
    )
    fee_percent = fields.Float(string="Card Fee (%)")

    _sql_constraints = [
        (
            "payment_form_uniq",
            "unique(cycle_id, payment_form)",
            "Each payment form once per cycle.",
        )
    ]

    def _estimate(self, net_sales):
        self.ensure_one()
        return net_sales * self.sales_share / 100.0 * self.fee_percent / 100.0

    def _payment_form_label(self):
        self.ensure_one()
        return dict(PAYMENT_FORMS)[self.payment_form]
