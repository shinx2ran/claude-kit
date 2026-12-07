import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PRODUCTS, findByCode, groupByBrand, searchByName } from '../src/catalog.js';

test('findByCode returns the product or undefined', () => {
  assert.equal(findByCode(PRODUCTS, 'HPL-AC-203').brand, 'Aica');
  assert.equal(findByCode(PRODUCTS, 'NOPE'), undefined);
});

test('groupByBrand keeps brands as written', () => {
  const groups = groupByBrand(PRODUCTS);
  assert.equal(groups.Meranti.length, 2);
  assert.equal(groups.Taco.length, 2);
  assert.equal(groups.taco.length, 1);
});

test('searchByName ignores case', () => {
  assert.equal(searchByName(PRODUCTS, 'walnut').length, 1);
  assert.equal(searchByName(PRODUCTS, ' MULTIPLEK ').length, 2);
});
