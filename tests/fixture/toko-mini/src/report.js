import { PRODUCTS, findByCode } from './catalog.js';

/** Sales per brand for one day (YYYY-MM-DD). Returns { brand: rupiah }. */
export function salesByBrand(invoices, day) {
  const totals = {};
  for (const invoice of invoices) {
    if (invoice.date !== day) continue;
    for (const line of invoice.lines) {
      const product = findByCode(PRODUCTS, line.code);
      const brand = product ? product.brand : 'unknown';
      totals[brand] = (totals[brand] ?? 0) + line.lineTotal;
    }
  }
  return totals;
}
