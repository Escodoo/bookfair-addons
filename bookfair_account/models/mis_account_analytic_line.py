# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models, tools


class MisAccountAnalyticLine(models.Model):
    _inherit = "mis.account.analytic.line"

    plan_id = fields.Many2one(
        comodel_name="account.analytic.plan", string="Analytic Plan"
    )
    is_school_group = fields.Boolean(string="School Group")
    partner_id = fields.Many2one(comodel_name="res.partner", string="Partner")

    def init(self):
        tools.drop_view_if_exists(self._cr, "mis_account_analytic_line")
        self._cr.execute(
            """
            CREATE OR REPLACE VIEW mis_account_analytic_line AS (
                SELECT
                    aal.id AS id,
                    aal.id AS analytic_line_id,
                    aal.date AS date,
                    aal.general_account_id AS account_id,
                    aal.account_id AS analytic_account_id,
                    aaa.plan_id AS plan_id,
                    COALESCE(aap.is_school_group, FALSE) AS is_school_group,
                    aal.partner_id AS partner_id,
                    aal.company_id AS company_id,
                    aal.move_line_id AS move_line_id,
                    'posted'::VARCHAR AS state,
                    CASE
                      WHEN aal.amount >= 0.0 THEN aal.amount
                      ELSE 0.0
                    END AS credit,
                    CASE
                      WHEN aal.amount < 0 THEN (aal.amount * -1)
                      ELSE 0.0
                    END AS debit,
                    aal.amount AS balance
                FROM
                    account_analytic_line aal
                    JOIN account_analytic_account aaa ON aaa.id = aal.account_id
                    LEFT JOIN account_analytic_plan aap ON aap.id = aaa.plan_id
            )"""
        )
