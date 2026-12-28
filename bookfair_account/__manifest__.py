# Copyright 2026 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Bookfair Account",
    "summary": "Income statement by school and school group for Bookfair",
    "version": "16.0.1.0.0",
    "license": "AGPL-3",
    "author": "Escodoo",
    "website": "https://github.com/Escodoo/bookfair-addons",
    "depends": ["account", "mis_builder_analytic"],
    "data": [
        "security/ir.model.access.csv",
        "data/account_account_tag.xml",
        "data/mis_report.xml",
        "views/account_analytic_plan.xml",
        "views/mis_account_analytic_line.xml",
        "wizards/bookfair_school_income_statement.xml",
    ],
}
