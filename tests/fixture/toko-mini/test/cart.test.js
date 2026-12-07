import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cartSubtotal, taxFor, cartTotal } from '../src/cart.js';

const grey = { code: 'HPL-AC-203', price: 240000 };
const ply = { code: 'PLY-MR-018', price: 310000 };

const lines = [
  { product: grey, quantity: 2 },
  { product: ply, quantity: 1 },
];

test('cartSubtotal adds up the lines', () => {
  assert.equal(cartSubtotal(lines, 'retail'), 790000);
  assert.equal(cartSubtotal(lines, 'reseller'), 711000);
});

test('taxFor is 11 percent PPN', () => {
  assert.equal(taxFor(100000), 11000);
  assert.equal(taxFor(790000), 86900);
});

test('cartTotal is subtotal plus PPN', () => {
  assert.equal(cartTotal(lines, 'retail'), 876900);
  assert.equal(cartTotal(lines, 'reseller'), 789210);
});

test('an empty cart costs nothing', () => {
  assert.equal(cartTotal([], 'retail'), 0);
});
