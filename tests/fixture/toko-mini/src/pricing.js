import { percentOf } from './money.js';

// Discount percent by customer type.
export const DISCOUNT_BY_TYPE = {
  retail: 0,
  reseller: 10,
  contractor: 7,
};

/** Price of one unit for this customer type. */
export function unitPriceFor(product, customerType) {
  const percent = DISCOUNT_BY_TYPE[customerType] ?? 0;
  return product.price - percentOf(product.price, percent);
}

/** Total for one cart line. */
export function lineTotal(product, quantity, customerType) {
  return unitPriceFor(product, customerType) * quantity;
}
