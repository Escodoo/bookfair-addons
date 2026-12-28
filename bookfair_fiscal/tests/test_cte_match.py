# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from types import SimpleNamespace

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCteMatch(TransactionCase):
    def test_cte_data(self):
        binding = SimpleNamespace(
            infCte=SimpleNamespace(
                infCTeNorm=SimpleNamespace(
                    infDoc=SimpleNamespace(
                        infNFe=[
                            SimpleNamespace(chave="1" * 44),
                            SimpleNamespace(chave="2" * 44),
                        ]
                    )
                ),
                vPrest=SimpleNamespace(vTPrest="350.50"),
            )
        )
        keys, amount = self.env[
            "l10n_br_fiscal.document.import.wizard"
        ]._bookfair_cte_data(binding)
        self.assertEqual(keys, {"1" * 44, "2" * 44})
        self.assertEqual(amount, 350.5)

    def test_no_purchase_found(self):
        document = self.env["l10n_br_fiscal.document"].create(
            {"document_type_id": self.env.ref("l10n_br_fiscal.document_57").id}
        )
        purchases = document._bookfair_match_freight_purchase({"9" * 44}, 100.0)
        self.assertFalse(purchases)
        self.assertFalse(document.bookfair_freight_purchase_id)
        self.assertTrue(document.message_ids)

    def _freight(self):
        partner = self.env["res.partner"].create({"name": "Colégio Teste"})
        carrier = self.env["res.partner"].create({"name": "Transportadora Teste"})
        book = self.env["product.product"].create({"name": "Livro", "type": "consu"})
        freight = self.env["product.product"].create(
            {"name": "Frete", "type": "service"}
        )
        sale = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "order_line": [(0, 0, {"product_id": book.id, "product_uom_qty": 10})],
            }
        )
        sale.action_confirm()
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": partner.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": book.id,
                            "quantity": 10,
                            "price_unit": 50.0,
                            "sale_line_ids": [(6, 0, sale.order_line.ids)],
                        },
                    )
                ],
            }
        )
        shipment = self.env["tms.shipment"].create({"name": "Remessa CT-e"})
        self.env["tms.order"].create(
            {"partner_id": partner.id, "sale_id": sale.id, "shipment_id": shipment.id}
        )
        purchase = self.env["purchase.order"].create(
            {
                "partner_id": carrier.id,
                "tms_shipment_id": shipment.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": freight.id,
                            "product_qty": 1,
                            "price_unit": 300.0,
                            "taxes_id": [(6, 0, [])],
                        },
                    )
                ],
            }
        )
        return invoice, purchase

    def test_freight_difference(self):
        invoice, purchase = self._freight()
        Document = self.env["l10n_br_fiscal.document"]
        self.assertEqual(Document._bookfair_freight_purchases(invoice), purchase)
        document = Document.create(
            {"document_type_id": self.env.ref("l10n_br_fiscal.document_57").id}
        )
        document._bookfair_link_freight_purchase(purchase, 350.0, invoice)
        self.assertEqual(document.bookfair_freight_purchase_id, purchase)
        self.assertEqual(document.bookfair_freight_difference, 50.0)
        self.assertTrue(document.activity_ids)

    def test_freight_matches(self):
        invoice, purchase = self._freight()
        document = self.env["l10n_br_fiscal.document"].create(
            {"document_type_id": self.env.ref("l10n_br_fiscal.document_57").id}
        )
        document._bookfair_link_freight_purchase(purchase, 300.0, invoice)
        self.assertEqual(document.bookfair_freight_difference, 0.0)
        self.assertFalse(document.activity_ids)
