Stock customizations for Bookfair.

**Books:** adds the ISBN, the publisher and the author to the product. The ISBN
is stored without hyphens, must be a valid ISBN-10 or ISBN-13 and is unique.
Searching a product by its ISBN (with or without hyphens) finds the book. The
ISBN-13 becomes the barcode of a product that has none.

**Assembly guide reader** (a batch transfer), on top of the OCA
`stock_barcodes_picking_batch`:

- A product whose barcode is not the one read is found by its ISBN, with or
  without hyphens, and then by its internal reference. The barcode is still
  tried first.
- The barcode option group gets the option **Only Products of the Transfer**:
  when set, reading a product that is not in the transfer or in the batch shows
  "*product* is not in this transfer" and nothing is counted.

Set the option on the option group of the operation type of the assembly guide
(Inventory › Configuration › Barcodes options groups).
