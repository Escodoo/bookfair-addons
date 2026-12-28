Fiscal customizations for Bookfair.

**Publisher NF-e:** when it is imported, a line that matches no product by the
purchase order, the supplier code, the internal reference or the barcode is
matched by the ISBN of the book (taken from the EAN or from the product code).

**CT-e of the freight:** when the XML of a CT-e is imported, the NF-e keys it
carries are used to find the freight purchase: invoice → sale order → TMS order →
shipment → purchase. The CT-e gets the purchase, the quoted amount and the
difference. When the CT-e amount differs from the quotation, a message and a
to-do activity for the buyer are created on the CT-e, so the freight is checked
before the bill is paid.
