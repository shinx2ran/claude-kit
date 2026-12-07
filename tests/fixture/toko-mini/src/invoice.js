import { cartSubtotal, taxFor } from './cart.js';
import { lineTotal } from './pricing.js';
import { formatRupiah } from './money.js';

let counter = 0;

/** INV-20261208-0001, counting up for as long as the app runs. */
export function nextInvoiceNumber(date) {
  counter += 1;
  const ymd = date.toISOString().slice(0, 10).replaceAll('-', '');
  return `INV-${ymd}-${String(counter).padStart(4, '0')}`;
}

/** Build the invoice for a cart. customer: { name, type } */
export function buildInvoice(lines, customer, date) {
  const subtotal = cartSubtotal(lines, customer.type);
  const tax = taxFor(subtotal);
  const total = subtotal + tax;
  return {
    number: nextInvoiceNumber(date),
    date: date.toISOString().slice(0, 10),
    customer: customer.name,
    lines: lines.map((line) => ({
      code: line.product.code,
      quantity: line.quantity,
      lineTotal: lineTotal(line.product, line.quantity, customer.type),
    })),
    subtotal,
    tax,
    total,
    totalText: formatRupiah(total),
  };
}
