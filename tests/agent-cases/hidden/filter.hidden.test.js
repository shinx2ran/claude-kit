// Acceptance test for the worker case. The worker never sees this file;
// the grader copies it into the case folder after the worker has finished.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PRODUCTS, filterByBrand } from '../src/catalog.js';

const codes = (list) => list.map((product) => product.code);

test('matches the brand whatever its case, sorted by code', () => {
  assert.deepEqual(codes(filterByBrand(PRODUCTS, 'Taco')), ['EDG-TC-022', 'HPL-TH-001', 'HPL-TH-014']);
  assert.deepEqual(codes(filterByBrand(PRODUCTS, 'TACO')), ['EDG-TC-022', 'HPL-TH-001', 'HPL-TH-014']);
});

test('ignores spaces around the brand', () => {
  assert.deepEqual(codes(filterByBrand(PRODUCTS, '  meranti ')), ['PLY-MR-012', 'PLY-MR-018']);
});

test('an empty, blank or missing brand returns every product, sorted by code', () => {
  const all = ['EDG-TC-022', 'HPL-AC-203', 'HPL-TH-001', 'HPL-TH-014', 'PLY-MR-012', 'PLY-MR-018'];
  assert.deepEqual(codes(filterByBrand(PRODUCTS, '')), all);
  assert.deepEqual(codes(filterByBrand(PRODUCTS, '   ')), all);
  assert.deepEqual(codes(filterByBrand(PRODUCTS, undefined)), all);
});

test('an unknown brand returns an empty list', () => {
  assert.deepEqual(filterByBrand(PRODUCTS, 'Nippon'), []);
});

test('does not change or reuse the list it was given', () => {
  const before = codes(PRODUCTS);
  const result = filterByBrand(PRODUCTS, '');
  assert.deepEqual(codes(PRODUCTS), before);
  assert.notEqual(result, PRODUCTS);
});

test('a partial brand name is not a match', () => {
  assert.deepEqual(filterByBrand(PRODUCTS, 'Tac'), []);
});
