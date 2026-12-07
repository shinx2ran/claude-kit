// Stock quantities change only through movements. Never edit a quantity directly.

/** Add one movement and return the new ledger. kind: 'in' | 'out' | 'opname' */
export function applyMovement(ledger, movement) {
  const { code, quantity, kind } = movement;
  if (!Number.isInteger(quantity) || quantity < 0) {
    throw new Error('quantity must be a whole number, zero or more');
  }
  if (kind === 'out' && quantity > quantityOf(ledger, code)) {
    throw new Error(`not enough stock for ${code}`);
  }
  return [...ledger, movement];
}

/** Current quantity of one product: the last opname count, plus ins, minus outs after it. */
export function quantityOf(ledger, code) {
  let quantity = 0;
  for (const movement of ledger) {
    if (movement.code !== code) continue;
    if (movement.kind === 'opname') quantity = movement.quantity;
    else if (movement.kind === 'in') quantity += movement.quantity;
    else if (movement.kind === 'out') quantity -= movement.quantity;
  }
  return quantity;
}

/** Codes whose quantity is at or below the threshold. */
export function lowStock(ledger, codes, threshold) {
  return codes.filter((code) => quantityOf(ledger, code) <= threshold);
}
