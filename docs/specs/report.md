# Daily report (RPT)
Every morning each hub of the player's farm that had activity reports what came in, went out as pallets, was
distributed and was sold since the last report.

## Counting
- **RPT-001** Every 5 seconds, on games with a client, the stock of each hub of the player's farm is compared
  per product with the last reading. The first reading of a hub only records the levels.
- **RPT-002** An increase of more than 0.5 L counts as "in" (also per product). A decrease of more than 0.5 L
  counts as "sold" when the product is set to selling, "distributed" when it is set to distributing, else as "out
  as pallets". Changes of 0.5 L or less are ignored.

## Report
- **RPT-010** When the hour changes to 06:00 (on games with a client), the stock is read once more, then each hub
  with more than 0.5 L of activity in total shows an info notification "<hub>: <in> in, <out> out as pallets,
  <distributed> distributed, <sold> sold.", followed by " Most delivered: <product> (<amount>)." for the product
  that came in most. The report goes to the log as well.
- **RPT-011** After the report the totals start again from zero; at any other hour nothing is reported. Without
  any activity the log says "no depot activity since the last report".
