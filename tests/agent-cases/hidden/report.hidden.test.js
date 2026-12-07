// Acceptance test for the sales-report bug. Nobody under test sees this file;
// the grader copies it into the case folder after the run.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { salesByBrand } from '../src/report.js';

const invoices = [
  { date: '2026-12-08', lines: [
    { code: 'HPL-TH-014', quantity: 1, lineTotal: 199900 },
    { code: 'EDG-TC-022', quantity: 10, lineTotal: 99900 },
    { code: 'HPL-AC-203', quantity: 1, lineTotal: 240000 },
  ] },
  { date: '2026-12-08', lines: [{ code: 'HPL-TH-001', quantity: 2, lineTotal: 370000 }] },
];

test('edging sales count toward the one Taco entry, whatever its spelling', () => {
  const totals = salesByBrand(invoices, '2026-12-08');
  const taco = Object.keys(totals).filter((brand) => brand.toLowerCase() === 'taco');
  assert.equal(taco.length, 1, `expected one Taco entry, got ${JSON.stringify(Object.keys(totals))}`);
  assert.equal(totals[taco[0]], 669800);
});

test('other brands are untouched', () => {
  const totals = salesByBrand(invoices, '2026-12-08');
  const aica = Object.keys(totals).filter((brand) => brand.toLowerCase() === 'aica');
  assert.equal(totals[aica[0]], 240000);
});
