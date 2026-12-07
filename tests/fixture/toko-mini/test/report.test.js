import { test } from 'node:test';
import assert from 'node:assert/strict';
import { salesByBrand } from '../src/report.js';

const invoices = [
  { date: '2026-12-08', lines: [{ code: 'HPL-AC-203', quantity: 2, lineTotal: 480000 }] },
  { date: '2026-12-08', lines: [{ code: 'PLY-MR-018', quantity: 1, lineTotal: 310000 }, { code: 'PLY-MR-012', quantity: 1, lineTotal: 215500 }] },
  { date: '2026-12-07', lines: [{ code: 'HPL-AC-203', quantity: 1, lineTotal: 240000 }] },
];

test('salesByBrand adds up one day per brand', () => {
  assert.deepEqual(salesByBrand(invoices, '2026-12-08'), { Aica: 480000, Meranti: 525500 });
});

test('a day without invoices gives an empty object', () => {
  assert.deepEqual(salesByBrand(invoices, '2026-01-01'), {});
});
