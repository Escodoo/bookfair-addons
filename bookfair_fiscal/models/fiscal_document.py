# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.tools import float_compare


class FiscalDocument(models.Model):
    _inherit = "l10n_br_fiscal.document"

    bookfair_freight_purchase_id = fields.Many2one(
        "purchase.order",
        string="Freight Purchase",
        copy=False,
        help="Purchase of the freight (TMS shipment) that carried the invoices "
        "listed in this CT-e.",
    )
    bookfair_freight_quoted = fields.Monetary(
        string="Quoted Freight",
        related="bookfair_freight_purchase_id.amount_total",
    )
    bookfair_freight_difference = fields.Monetary(
        string="Freight Difference",
        copy=False,
        help="CT-e amount minus the quoted amount of the freight purchase.",
    )

    @api.model
    def _bookfair_freight_purchases(self, invoices):
        """Freight purchases of the shipments that carried the invoices:
        invoice -> sale order -> TMS order -> shipment -> purchase."""
        sales = invoices.line_ids.sale_line_ids.order_id
        shipments = (
            self.env["tms.order"].search([("sale_id", "in", sales.ids)]).shipment_id
        )
        return shipments.purchase_ids.filtered(lambda p: p.state != "cancel")

    def _bookfair_match_freight_purchase(self, nfe_keys, cte_amount):
        """Find the freight purchase from the invoices carried by the CT-e, log
        the result and warn when the CT-e amount differs from the quotation."""
        self.ensure_one()
        invoices = self.env["account.move"].search(
            [("document_key", "in", list(nfe_keys)), ("move_type", "=", "out_invoice")]
        )
        purchases = self._bookfair_freight_purchases(invoices)
        return self._bookfair_link_freight_purchase(purchases, cte_amount, invoices)

    def _bookfair_link_freight_purchase(self, purchases, cte_amount, invoices):
        self.ensure_one()
        if len(purchases) != 1:
            self.message_post(
                body=_(
                    "Freight purchase not found for this CT-e: %(count)s purchase(s) "
                    "for the shipments of the carried invoices (%(invoices)s).",
                    count=len(purchases),
                    invoices=", ".join(invoices.mapped("name")) or "-",
                )
            )
            return purchases
        difference = cte_amount - purchases.amount_total
        self.write(
            {
                "bookfair_freight_purchase_id": purchases.id,
                "bookfair_freight_difference": difference,
            }
        )
        if float_compare(difference, 0.0, precision_rounding=0.01):
            self.message_post(
                body=_(
                    "Freight amount differs from the quotation: CT-e %(cte)s, "
                    "purchase %(purchase)s quoted %(quoted)s, difference %(diff)s.",
                    cte=cte_amount,
                    purchase=purchases.name,
                    quoted=purchases.amount_total,
                    diff=difference,
                )
            )
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                summary=_("Check freight difference"),
                user_id=purchases.user_id.id or self.env.uid,
            )
        else:
            self.message_post(
                body=_(
                    "CT-e matches the quotation of the freight purchase %s.",
                    purchases.name,
                )
            )
        purchases.message_post(
            body=_("CT-e %s imported for this freight.", self.document_key or self.name)
        )
        return purchases
