# Copyright 2026 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Bookfair Account",
    "summary": "Income statement, sales, average cost, cycle estimates and share "
    "(repasse) by school for Bookfair",
    "version": "16.0.1.0.0",
    "license": "AGPL-3",
    "author": "Escodoo",
    "maintainers": ["WesleyOliveira98"],
    "website": "https://github.com/Escodoo/bookfair-addons",
    "depends": [
        "contract_variable_quantity",
        "l10n_br_account",
        "mis_builder_analytic",
        "sale",
        "stock_account",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/account_account_tag.xml",
        "data/contract_line_qty_formula.xml",
        "data/mis_report.xml",
        "views/account_analytic_plan.xml",
        "views/bookfair_school_cycle.xml",
        "views/mis_account_analytic_line.xml",
        "report/bookfair_sale_report.xml",
        "report/bookfair_school_cost_report.xml",
        "wizards/bookfair_school_income_statement.xml",
    ],
}
