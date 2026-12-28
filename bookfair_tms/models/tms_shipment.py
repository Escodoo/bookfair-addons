# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class TmsShipment(models.Model):
    _inherit = "tms.shipment"

    def _bookfair_invoice_number(self, invoice):
        # With l10n_br the fiscal number of the NF-e is in document_number
        return (
            invoice._fields.get("document_number") and invoice.document_number
        ) or invoice.name

    def _bookfair_freight_mirror(self):
        """Load data of each order of the shipment, for the carrier: the
        customer, the sale order, the invoices (NF-e) of the order, the weight
        and the number of packages of its delivered or reserved goods."""
        self.ensure_one()
        lines = []
        for order in self.order_ids.sorted("shipment_sequence"):
            sale = order.sale_id
            pickings = sale.picking_ids.filtered(
                lambda p: p.picking_type_code == "outgoing" and p.state != "cancel"
            )
            moves = pickings.move_ids.filtered(lambda m: m.state != "cancel")
            weight = sum(
                move.product_id.weight
                * (move.quantity_done if move.state == "done" else move.product_qty)
                for move in moves
            )
            packages = pickings.move_line_ids.result_package_id
            invoices = sale.invoice_ids.filtered(
                lambda inv: inv.state == "posted" and inv.move_type == "out_invoice"
            )
            lines.append(
                {
                    "order": order,
                    "partner": order.partner_id or sale.partner_shipping_id,
                    "sale": sale,
                    "invoices": ", ".join(
                        self._bookfair_invoice_number(inv) for inv in invoices
                    ),
                    "invoice_amount": sum(invoices.mapped("amount_total")),
                    "weight": weight,
                    "packages": len(packages),
                }
            )
        return lines
