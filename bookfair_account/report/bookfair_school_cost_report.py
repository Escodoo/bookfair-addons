# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models, tools

# Measures that are a ratio of two sums: in a group they are computed again
# from the sums, never averaged row by row.
RATIO_FIELDS = {
    "purchase_avg_cost": ("purchase_value", "purchase_qty"),
    "sale_avg_price": ("sale_value", "sale_qty"),
}
DERIVED_FIELDS = ("unit_margin", "margin_percent", "estimated_margin")


class BookfairSchoolCostReport(models.Model):
    _name = "bookfair.school.cost.report"
    _description = "Average Cost and Price by School"
    _auto = False
    _order = "date desc, id desc"

    date = fields.Date(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    move_id = fields.Many2one("account.move", string="Invoice", readonly=True)
    move_line_id = fields.Many2one(
        "account.move.line", string="Invoice Line", readonly=True
    )
    kind = fields.Selection([("purchase", "Purchase"), ("sale", "Sale")], readonly=True)
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        readonly=True,
        help="The publisher on purchases, the customer on sales.",
    )
    product_id = fields.Many2one("product.product", readonly=True)
    product_tmpl_id = fields.Many2one(
        "product.template", string="Product Template", readonly=True
    )
    categ_id = fields.Many2one(
        "product.category", string="Product Category", readonly=True
    )
    school_id = fields.Many2one(
        "account.analytic.account", string="School", readonly=True
    )
    school_group_id = fields.Many2one(
        "account.analytic.plan", string="School Group", readonly=True
    )
    is_school_group = fields.Boolean(readonly=True)
    distribution = fields.Float(
        string="Distribution (%)", readonly=True, group_operator=False
    )
    purchase_qty = fields.Float(string="Purchased Qty", readonly=True)
    purchase_value = fields.Monetary(readonly=True, currency_field="currency_id")
    purchase_avg_cost = fields.Monetary(
        string="Average Cost", readonly=True, currency_field="currency_id"
    )
    sale_qty = fields.Float(string="Sold Qty", readonly=True)
    sale_value = fields.Monetary(readonly=True, currency_field="currency_id")
    sale_avg_price = fields.Monetary(
        string="Average Sale Price", readonly=True, currency_field="currency_id"
    )
    unit_margin = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
        help="Average sale price minus the average cost of the school.",
    )
    margin_percent = fields.Float(
        string="Margin (%)",
        readonly=True,
        help="Unit margin over the average sale price.",
    )
    estimated_margin = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
        help="Sale value minus the sold quantity at the average cost of the " "school.",
    )
    currency_id = fields.Many2one("res.currency", readonly=True)

    def _select(self):
        return """
            SELECT
                row_number() OVER (ORDER BY aml.id, dist.key) AS id,
                aml.date AS date,
                aml.company_id AS company_id,
                company.currency_id AS currency_id,
                aml.move_id AS move_id,
                aml.id AS move_line_id,
                CASE WHEN am.move_type IN ('in_invoice', 'in_refund')
                    THEN 'purchase' ELSE 'sale' END AS kind,
                am.commercial_partner_id AS partner_id,
                aml.product_id AS product_id,
                product.product_tmpl_id AS product_tmpl_id,
                template.categ_id AS categ_id,
                school.id AS school_id,
                school.plan_id AS school_group_id,
                COALESCE(plan.is_school_group, FALSE) AS is_school_group,
                dist.value::numeric AS distribution,
                {purchase_qty} AS purchase_qty,
                {purchase_value} AS purchase_value,
                CASE WHEN am.move_type IN ('in_invoice', 'in_refund')
                    AND aml.quantity <> 0
                    THEN ABS(aml.balance / aml.quantity) ELSE 0 END
                    AS purchase_avg_cost,
                {sale_qty} AS sale_qty,
                {sale_value} AS sale_value,
                CASE WHEN am.move_type IN ('out_invoice', 'out_refund')
                    AND aml.quantity <> 0
                    THEN ABS(aml.balance / aml.quantity) ELSE 0 END
                    AS sale_avg_price,
                0.0 AS unit_margin,
                0.0 AS margin_percent,
                0.0 AS estimated_margin
        """.format(
            purchase_qty=self._signed("aml.quantity", "in"),
            purchase_value=self._signed("ABS(aml.balance)", "in"),
            sale_qty=self._signed("aml.quantity", "out"),
            sale_value=self._signed("ABS(aml.balance)", "out"),
        )

    @api.model
    def _signed(self, expression, direction):
        """The share of the school, negative on refunds, zero on the other side."""
        return """
            CASE
                WHEN am.move_type = '{direction}_invoice'
                    THEN {expression} * dist.value::numeric / 100.0
                WHEN am.move_type = '{direction}_refund'
                    THEN -{expression} * dist.value::numeric / 100.0
                ELSE 0.0
            END
        """.format(
            direction=direction, expression=expression
        )

    def _from(self):
        return """
            FROM account_move_line aml
            JOIN account_move am ON am.id = aml.move_id
            JOIN res_company company ON company.id = aml.company_id
            JOIN product_product product ON product.id = aml.product_id
            JOIN product_template template ON template.id = product.product_tmpl_id
            CROSS JOIN LATERAL jsonb_each_text(aml.analytic_distribution) dist
            JOIN account_analytic_account school ON school.id::text = dist.key
            LEFT JOIN account_analytic_plan plan ON plan.id = school.plan_id
        """

    def _where(self):
        # Services (contract fees, freight) have no cost by school. Lines
        # without value are left out: they are the shipments to the school
        # (CFOP without financial move) and would count the quantity twice.
        return """
            WHERE am.state = 'posted'
                AND am.move_type IN
                    ('in_invoice', 'in_refund', 'out_invoice', 'out_refund')
                AND aml.display_type = 'product'
                AND template.type <> 'service'
                AND aml.analytic_distribution IS NOT NULL
                AND aml.balance <> 0
        """

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            "CREATE OR REPLACE VIEW {} AS ({} {} {})".format(
                self._table, self._select(), self._from(), self._where()
            )
        )

    @api.model
    def read_group(
        self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True
    ):
        names = {field.split(":")[0] for field in fields}
        wanted = names & (set(RATIO_FIELDS) | set(DERIVED_FIELDS))
        if not wanted:
            return super().read_group(
                domain,
                fields,
                groupby,
                offset=offset,
                limit=limit,
                orderby=orderby,
                lazy=lazy,
            )
        sums = ("purchase_qty", "purchase_value", "sale_qty", "sale_value")
        fields = [
            field
            for field in fields
            if field.split(":")[0] not in wanted and field.split(":")[0] not in sums
        ] + ["%s:sum" % name for name in sums]
        groups = super().read_group(
            domain,
            fields,
            groupby,
            offset=offset,
            limit=limit,
            orderby=orderby,
            lazy=lazy,
        )
        for group in groups:
            group.update(self._compute_ratios(group))
        return groups

    @api.model
    def _compute_ratios(self, values):
        purchase_qty = values.get("purchase_qty") or 0.0
        sale_qty = values.get("sale_qty") or 0.0
        sale_value = values.get("sale_value") or 0.0
        avg_cost = (
            (values.get("purchase_value") or 0.0) / purchase_qty
            if (purchase_qty)
            else 0.0
        )
        avg_price = sale_value / sale_qty if sale_qty else 0.0
        unit_margin = avg_price - avg_cost if avg_cost and avg_price else 0.0
        return {
            "purchase_avg_cost": avg_cost,
            "sale_avg_price": avg_price,
            "unit_margin": unit_margin,
            "margin_percent": unit_margin / avg_price * 100.0 if unit_margin else 0.0,
            "estimated_margin": sale_value - sale_qty * avg_cost if avg_cost else 0.0,
        }
