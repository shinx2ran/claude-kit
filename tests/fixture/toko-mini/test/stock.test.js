import { test } from 'node:test';
import assert from 'node:assert/strict';
import { applyMovement, quantityOf, lowStock } from '../src/stock.js';

function ledgerWith(movements) {
  return movements.reduce((ledger, movement) => applyMovement(ledger, movement), []);
}

test('ins add and outs subtract', () => {
  const ledger = ledgerWith([
    { code: 'A', quantity: 10, kind: 'in' },
    { code: 'A', quantity: 3, kind: 'out' },
    { code: 'B', quantity: 5, kind: 'in' },
  ]);
  assert.equal(quantityOf(ledger, 'A'), 7);
  assert.equal(quantityOf(ledger, 'B'), 5);
});

test('an opname count replaces the running quantity', () => {
  const ledger = ledgerWith([
    { code: 'A', quantity: 10, kind: 'in' },
    { code: 'A', quantity: 8, kind: 'opname' },
    { code: 'A', quantity: 2, kind: 'out' },
  ]);
  assert.equal(quantityOf(ledger, 'A'), 6);
});

test('selling more than the stock is refused', () => {
  const ledger = ledgerWith([{ code: 'A', quantity: 1, kind: 'in' }]);
  assert.throws(() => applyMovement(ledger, { code: 'A', quantity: 2, kind: 'out' }), /not enough stock/);
});

test('lowStock lists codes at or below the threshold', () => {
  const ledger = ledgerWith([
    { code: 'A', quantity: 2, kind: 'in' },
    { code: 'B', quantity: 9, kind: 'in' },
  ]);
  assert.deepEqual(lowStock(ledger, ['A', 'B'], 2), ['A']);
});
