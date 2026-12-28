# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestFreightMirror(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Colégio Teste"})
        cls.book = cls.env["product.product"].create(
            {"name": "Livro Teste", "type": "product", "weight": 0.5}
        )
        cls.sale = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    (0, 0, {"product_id": cls.book.id, "product_uom_qty": 40})
                ],
            }
        )
        cls.sale.action_confirm()
        cls.shipment = cls.env["tms.shipment"].create({"name": "Remessa Teste"})
        cls.order = cls.env["tms.order"].create(
            {
                "partner_id": cls.partner.id,
                "sale_id": cls.sale.id,
                "shipment_id": cls.shipment.id,
            }
        )
        cls.purchase = cls.env["purchase.order"].create(
            {"partner_id": cls.partner.id, "tms_shipment_id": cls.shipment.id}
        )

    def test_mirror(self):
        mirror = self.shipment._bookfair_freight_mirror()
        self.assertEqual(len(mirror), 1)
        self.assertEqual(mirror[0]["sale"], self.sale)
        self.assertAlmostEqual(mirror[0]["weight"], 20.0)

    def test_quotation_report(self):
        html = self.env["ir.actions.report"]._render_qweb_html(
            "purchase.report_purchasequotation", self.purchase.ids
        )[0]
        self.assertIn(b"Remessa Teste", html)
        self.assertIn(self.sale.name.encode(), html)
