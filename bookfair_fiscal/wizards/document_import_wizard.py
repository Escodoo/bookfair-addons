# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from odoo.addons.l10n_br_fiscal.constants.fiscal import MODELO_FISCAL_CTE


def _as_list(value):
    if not value:
        return []
    return value if isinstance(value, list) else [value]


class DocumentImportWizard(models.TransientModel):
    _inherit = "l10n_br_fiscal.document.import.wizard"

    @staticmethod
    def _bookfair_cte_data(binding):
        """NF-e keys carried by the CT-e and its total amount."""
        inf_cte = getattr(binding, "CTe", binding).infCte
        inf_doc = getattr(getattr(inf_cte, "infCTeNorm", None), "infDoc", None)
        keys = {
            nfe.chave
            for nfe in _as_list(getattr(inf_doc, "infNFe", None))
            if getattr(nfe, "chave", None)
        }
        amount = float(getattr(getattr(inf_cte, "vPrest", None), "vTPrest", 0) or 0)
        return keys, amount

    def _match_product(self, xml_product):
        product = super()._match_product(xml_product)
        if product:
            return product
        return self.env["product.product"]._search_by_isbn(
            getattr(xml_product, "cEANTrib", None),
            getattr(xml_product, "cEAN", None),
            getattr(xml_product, "cProd", None),
        )

    def _create_edoc_from_file(self):
        res = super()._create_edoc_from_file()
        if self.document_type == MODELO_FISCAL_CTE and res and res[1]:
            binding, edoc = res
            keys, amount = self._bookfair_cte_data(binding)
            if keys:
                edoc._bookfair_match_freight_purchase(keys, amount)
        return res
