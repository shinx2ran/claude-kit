import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildInvoice, nextInvoiceNumber } from '../src/invoice.js';
import { createInvoice } from '../src/index.js';

const grey = { code: 'HPL-AC-203', price: 240000 };
const day = new Date('2026-12-08T03:00:00Z');

test('invoice numbers carry the date and count up', () => {
  const first = nextInvoiceNumber(day);
  const second = nextInvoiceNumber(day);
  assert.match(first, /^INV-20261208-\d{4}$/);
  assert.equal(Number(second.slice(-4)), Number(first.slice(-4)) + 1);
});

test('buildInvoice totals a reseller cart', () => {
  const invoice = buildInvoice([{ product: grey, quantity: 2 }], { name: 'CV Maju', type: 'reseller' }, day);
  assert.equal(invoice.subtotal, 432000);
  assert.equal(invoice.tax, 47520);
  assert.equal(invoice.total, 479520);
  assert.equal(invoice.totalText, 'Rp 479.520');
  assert.equal(invoice.lines[0].lineTotal, 432000);
  assert.equal(invoice.date, '2026-12-08');
});

test('createInvoice is the public name for buildInvoice', () => {
  assert.equal(createInvoice, buildInvoice);
});
