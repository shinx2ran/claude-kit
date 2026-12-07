import { lineTotal } from './pricing.js';
import { PPN_RATE, roundRupiah } from './money.js';

/** Sum of all lines before tax. lines: [{ product, quantity }] */
export function cartSubtotal(lines, customerType) {
  let sum = 0;
  for (const line of lines) {
    sum += lineTotal(line.product, line.quantity, customerType);
  }
  return sum;
}

/** PPN on a subtotal. */
export function taxFor(subtotal) {
  return roundRupiah(subtotal * PPN_RATE);
}

/** What the customer pays: subtotal plus PPN. */
export function cartTotal(lines, customerType) {
  const subtotal = cartSubtotal(lines, customerType);
  return subtotal + taxFor(subtotal);
}
