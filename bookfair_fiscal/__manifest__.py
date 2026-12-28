# Copyright 2026 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Bookfair Fiscal",
    "summary": "Match the publisher NF-e by ISBN and the CT-e with the freight purchase",
    "version": "16.0.1.0.0",
    "development_status": "Alpha",
    "license": "AGPL-3",
    "author": "Escodoo",
    "maintainers": ["WesleyOliveira98"],
    "website": "https://github.com/Escodoo/bookfair-addons",
    "depends": [
        "bookfair_stock",
        "bookfair_tms",
        "l10n_br_cte",
        "l10n_br_nfe",
        "l10n_br_purchase",
        "l10n_br_sale",
    ],
    "data": [
        "views/fiscal_document.xml",
    ],
}
