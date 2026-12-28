# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class ContractLine(models.Model):
    _inherit = "contract.line"

    def _bookfair_share_schools(self):
        """Schools of the share: the school analytic accounts of the line,
        or the analytic account of the contract."""
        self.ensure_one()
        accounts = self.env["account.analytic.account"].browse(
            [int(key) for key in (self.analytic_distribution or {})]
        )
        if not accounts and self.contract_id.group_id:
            accounts = self.contract_id.group_id
        return accounts.exists().filtered(lambda a: a.plan_id.is_school_group)

    def _bookfair_share_base(self, date_from, date_to):
        # the formula is checked on an empty line when it is saved
        if not self:
            return 0.0
        self.ensure_one()
        return self.env["bookfair.sale.report"]._school_net_sales(
            self._bookfair_share_schools(),
            date_from,
            date_to,
            company=self.contract_id.company_id,
        )
