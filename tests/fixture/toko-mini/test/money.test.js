import { test } from 'node:test';
import assert from 'node:assert/strict';
import { roundRupiah, percentOf, formatRupiah } from '../src/money.js';

test('roundRupiah gives whole rupiah', () => {
  assert.equal(roundRupiah(1050.4), 1050);
  assert.equal(roundRupiah(1050.6), 1051);
  assert.equal(roundRupiah(2000), 2000);
});

test('percentOf gives whole rupiah', () => {
  assert.equal(percentOf(200000, 10), 20000);
  assert.equal(percentOf(9990, 10), 999);
  assert.equal(percentOf(199900, 7), 13993);
});

test('formatRupiah groups thousands with dots', () => {
  assert.equal(formatRupiah(1250000), 'Rp 1.250.000');
  assert.equal(formatRupiah(999), 'Rp 999');
});
