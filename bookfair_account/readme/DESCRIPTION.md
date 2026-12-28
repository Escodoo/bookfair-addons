Financial customizations for Bookfair, by school. Mark the analytic plans of the
school groups as **School Group**: the analytic accounts of these plans are the
schools.

**Income Statement by School** (Accounting › Reporting › MIS Reporting): built on
MIS Builder over the analytic items. It asks for the period, the school groups or
schools, and whether to show one column per school or per school group, with an
optional total column. The lines read the accounts by the *DRE Colégio* account
tags created by this module.

**School Cycles** (same menu): number of students, packaging and operating cost
per student and card fees by payment form. **Generate Estimates** replaces the
estimates of the cycle by analytic items on the school, dated the end of the
cycle, so they show in the income statement; no journal entry is posted.
**Remove Estimates** takes them out. The card fee of a form is the net sales of
the school in the cycle × share of the form × fee of the form.

**Sales by Order and Item** (Sales › Reporting and Invoicing › Reporting ›
Management): one row per posted customer invoice line, split between the schools
by its analytic distribution, with gross value, discount, courtesy (CFOP
5910/6910 or zero value), return, freight, net value, final value, cost of goods
sold and margin. A line without school shows once with the school empty.
Shipments to the school (CFOP without financial move) are left out.

**Average Cost by School** (Inventory › Reporting and Invoicing › Reporting ›
Management): average purchase cost, average sale price and margin of each product
by school, from the posted invoices and weighted by quantity. The stock valuation
of Odoo is not changed: it keeps one average cost per product and company. Lines
without value are left out.

**Share of the school (repasse):** the quantity formula *Share: net sales of the
school in the period* can be used on contract lines with variable quantity. The
school is the analytic account of the contract line or, without one, of the
contract.
