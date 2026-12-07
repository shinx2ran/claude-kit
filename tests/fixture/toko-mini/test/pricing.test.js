import { test } from 'node:test';
import assert from 'node:assert/strict';
import { unitPriceFor, lineTotal } from '../src/pricing.js';

const walnut = { code: 'HPL-TH-014', price: 199900 };
const grey = { code: 'HPL-AC-203', price: 240000 };

test('retail pays the list price', () => {
  assert.equal(unitPriceFor(grey, 'retail'), 240000);
});

test('reseller gets 10 percent off', () => {
  assert.equal(unitPriceFor(grey, 'reseller'), 216000);
  assert.equal(unitPriceFor(walnut, 'reseller'), 179910);
});

test('contractor gets 7 percent off', () => {
  assert.equal(unitPriceFor(walnut, 'contractor'), 185907);
});

test('an unknown customer type pays the list price', () => {
  assert.equal(unitPriceFor(grey, 'walk-in'), 240000);
});

test('lineTotal multiplies the unit price by the quantity', () => {
  assert.equal(lineTotal(grey, 3, 'reseller'), 648000);
  assert.equal(lineTotal(grey, 12, 'retail'), 2880000);
});
