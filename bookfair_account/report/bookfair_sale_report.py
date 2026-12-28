# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models, tools

# CFOP of free goods (bonificação, doação, brinde): the item goes out without
# financial value and counts as courtesy.
COURTESY_CFOPS = ("5910", "6910")


class BookfairSaleReport(models.Model):
    _name = "bookfair.sale.report"
    _description = "Bookfair Sales by Order and Item"
    _auto = False
    _order = "date desc, id desc"

    date = fields.Date(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    currency_id = fields.Many2one("res.currency", readonly=True)
    move_id = fields.Many2one("account.move", string="Invoice", readonly=True)
    move_line_id = fields.Many2one(
        "account.move.line", string="Invoice Line", readonly=True
    )
    kind = fields.Selection([("sale", "Sale"), ("refund", "Return")], readonly=True)
    order_id = fields.Many2one("sale.order", string="Sale Order", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Customer", readonly=True)
    user_id = fields.Many2one("res.users", string="Salesperson", readonly=True)
    product_id = fields.Many2one("product.product", readonly=True)
    product_tmpl_id = fields.Many2one(
        "product.template", string="Product Template", readonly=True
    )
    categ_id = fields.Many2one(
        "product.category", string="Product Category", readonly=True
    )
    cfop_id = fields.Many2one("l10n_br_fiscal.cfop", string="CFOP", readonly=True)
    school_id = fields.Many2one(
        "account.analytic.account", string="School", readonly=True
    )
    school_group_id = fields.Many2one(
        "account.analytic.plan", string="School Group", readonly=True
    )
    is_school_group = fields.Boolean(readonly=True)
    is_courtesy = fields.Boolean(string="Courtesy", readonly=True)
    quantity = fields.Float(readonly=True)
    gross_value = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
        help="Quantity times the unit price, before discount.",
    )
    discount_value = fields.Monetary(readonly=True, currency_field="currency_id")
    courtesy_value = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
        help="Gross value of the items given for free.",
    )
    refund_value = fields.Monetary(
        string="Return Value",
        readonly=True,
        currency_field="currency_id",
        help="Net value of the returned items (customer credit notes).",
    )
    freight_value = fields.Monetary(readonly=True, currency_field="currency_id")
    net_value = fields.Monetary(
        readonly=True,
        currency_field="currency_id",
        help="Value of the sale after discounts, negative on returns and zero "
        "on courtesies: the base of the share of the school.",
    )
    total_value = fields.Monetary(
        string="Final Value",
        readonly=True,
        currency_field="currency_id",
        help="Value of the line on the invoice, with taxes and freight.",
    )
    cogs_value = fields.Monetary(
        string="Cost of Goods Sold", readonly=True, currency_field="currency_id"
    )
    margin_value = fields.Monetary(
        string="Margin",
        readonly=True,
        currency_field="currency_id",
        help="Net value minus the cost of goods sold.",
    )

    def _query(self):
        courtesy = (
            "(cfop.code IN %s OR (aml.price_subtotal = 0 AND aml.price_unit > 0))"
            % (str(COURTESY_CFOPS),)
        )
        return """
            WITH cogs AS (
                SELECT cogs_line.move_id, cogs_line.product_id,
                    SUM(cogs_line.balance) AS amount
                FROM account_move_line cogs_line
                JOIN account_account account ON account.id = cogs_line.account_id
                WHERE cogs_line.display_type = 'cogs'
                    AND account.account_type IN ('expense', 'expense_direct_cost')
                GROUP BY cogs_line.move_id, cogs_line.product_id
            ),
            product_qty AS (
                SELECT move_id, product_id, SUM(quantity) AS quantity
                FROM account_move_line
                WHERE display_type = 'product'
                GROUP BY move_id, product_id
            ),
            lines AS (
                SELECT
                    aml.id,
                    aml.date,
                    aml.company_id,
                    aml.move_id,
                    aml.product_id,
                    aml.quantity,
                    aml.price_unit,
                    aml.price_subtotal,
                    aml.price_total,
                    aml.analytic_distribution,
                    am.move_type,
                    am.invoice_user_id AS move_user_id,
                    am.commercial_partner_id AS customer_id,
                    CASE WHEN am.move_type = 'out_refund' THEN -1 ELSE 1 END AS sign,
                    {courtesy} AS courtesy,
                    fdl.cfop_id AS line_cfop_id,
                    COALESCE(fdl.freight_value, 0.0) AS line_freight,
                    -- the fiscal discount and any other one: what the
                    -- subtotal lost from quantity times unit price
                    aml.price_unit * aml.quantity - aml.price_subtotal
                        AS line_discount,
                    COALESCE(cogs.amount * aml.quantity
                        / NULLIF(product_qty.quantity, 0), 0.0) AS line_cogs
                FROM account_move_line aml
                JOIN account_move am ON am.id = aml.move_id
                LEFT JOIN l10n_br_fiscal_document_line fdl
                    ON fdl.id = aml.fiscal_document_line_id
                LEFT JOIN l10n_br_fiscal_cfop cfop ON cfop.id = fdl.cfop_id
                LEFT JOIN cogs ON cogs.move_id = aml.move_id
                    AND cogs.product_id = aml.product_id
                LEFT JOIN product_qty ON product_qty.move_id = aml.move_id
                    AND product_qty.product_id = aml.product_id
                WHERE am.state = 'posted'
                    AND am.move_type IN ('out_invoice', 'out_refund')
                    AND aml.display_type = 'product'
                    AND aml.product_id IS NOT NULL
                    -- shipments to the school (CFOP without financial move)
                    AND (aml.balance <> 0 OR {courtesy})
            )
            SELECT
                row_number() OVER (ORDER BY lines.id, dist.school_id) AS id,
                lines.date,
                lines.company_id,
                company.currency_id,
                lines.move_id,
                lines.id AS move_line_id,
                CASE WHEN lines.move_type = 'out_refund'
                    THEN 'refund' ELSE 'sale' END AS kind,
                (
                    SELECT sol.order_id
                    FROM sale_order_line_invoice_rel rel
                    JOIN sale_order_line sol ON sol.id = rel.order_line_id
                    WHERE rel.invoice_line_id = lines.id
                    ORDER BY sol.order_id
                    LIMIT 1
                ) AS order_id,
                lines.customer_id AS partner_id,
                lines.move_user_id AS user_id,
                lines.product_id,
                product.product_tmpl_id,
                template.categ_id,
                lines.line_cfop_id AS cfop_id,
                dist.school_id,
                dist.plan_id AS school_group_id,
                dist.school_id IS NOT NULL AS is_school_group,
                lines.courtesy AS is_courtesy,
                {share} * lines.sign * lines.quantity AS quantity,
                {share} * lines.sign * lines.price_unit * lines.quantity
                    AS gross_value,
                CASE WHEN lines.courtesy THEN 0.0
                    ELSE {share} * lines.sign * lines.line_discount END
                    AS discount_value,
                CASE WHEN lines.courtesy
                    THEN {share} * lines.sign * lines.price_unit * lines.quantity
                    ELSE 0.0 END AS courtesy_value,
                CASE WHEN lines.move_type = 'out_refund'
                    THEN {share} * lines.price_subtotal ELSE 0.0 END
                    AS refund_value,
                {share} * lines.sign * lines.line_freight AS freight_value,
                CASE WHEN lines.courtesy THEN 0.0
                    ELSE {share} * lines.sign * lines.price_subtotal END
                    AS net_value,
                {share} * lines.sign * lines.price_total AS total_value,
                {share} * lines.sign * lines.line_cogs AS cogs_value,
                CASE WHEN lines.courtesy THEN 0.0
                    ELSE {share} * lines.sign * lines.price_subtotal END
                    - {share} * lines.sign * lines.line_cogs AS margin_value
            FROM lines
            JOIN res_company company ON company.id = lines.company_id
            JOIN product_product product ON product.id = lines.product_id
            JOIN product_template template ON template.id = product.product_tmpl_id
            LEFT JOIN LATERAL (
                -- one row per school of the distribution (sector plans are
                -- left out, so a line with school and sector counts once)
                SELECT school.id AS school_id, school.plan_id,
                    dist.value::numeric / 100.0 AS share
                FROM jsonb_each_text(lines.analytic_distribution) dist
                JOIN account_analytic_account school ON school.id::text = dist.key
                JOIN account_analytic_plan plan ON plan.id = school.plan_id
                    AND plan.is_school_group
                UNION ALL
                SELECT NULL, NULL, 1.0
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM jsonb_each_text(lines.analytic_distribution) dist
                    JOIN account_analytic_account school
                        ON school.id::text = dist.key
                    JOIN account_analytic_plan plan ON plan.id = school.plan_id
                        AND plan.is_school_group
                )
            ) dist ON TRUE
        """.format(
            courtesy=courtesy, share="dist.share"
        )

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            "CREATE OR REPLACE VIEW {} AS ({})".format(self._table, self._query())
        )

    @api.model
    def _school_net_sales(self, schools, date_from, date_to, company=None):
        """Net sales of the schools in the period (the base of their share).

        Net value = sales after discounts, minus the returns; courtesies (zero
        net value) and freight (outside the net value) do not count.
        """
        if not schools:
            return 0.0
        self.env.flush_all()
        domain = [
            ("school_id", "in", schools.ids),
            ("date", ">=", date_from),
            ("date", "<=", date_to),
        ]
        if company:
            domain.append(("company_id", "=", company.id))
        groups = self.read_group(domain, ["net_value:sum"], [])
        return (groups[0]["net_value"] or 0.0) if groups else 0.0
