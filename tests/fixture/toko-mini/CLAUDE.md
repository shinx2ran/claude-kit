# toko-mini

Small sales helper for a building-materials store: prices, cart totals, invoices and a stock ledger. It is the test app for claude-kit, not a real product.

## Stack

- Language: JavaScript (ES modules), Node 22, no dependencies
- Runs on: Node

## Commands

- Test: `npm test`
- Run one test file: `node --test test/money.test.js`

## Throwaway tests for reviewers

- Where they go: `test/tmp_<name>.test.js`
- Start from: `test/stock.test.js` (imports and a small ledger helper)
- Run one file: `node --test test/tmp_<name>.test.js`
- See its output: it prints to the terminal; failing assertions show both values
- Clean up: delete only the files you created, by name

## Where things are

| Folder | What's in it |
|---|---|
| `src/` | Money, pricing, cart, invoice, stock, catalog, report |
| `src/ui/screens/` | Screen definitions: titles and buttons |
| `test/` | Tests, one file per module |

## Sensitive areas

- **Money and stock logic:** `src/money.js`, `src/pricing.js`, `src/cart.js`, `src/invoice.js`, `src/stock.js`

## Project rules

- Money: whole rupiah stored as integers; discounts round down; tax rounds to the nearest rupiah
- Stock: a quantity changes only through a movement, never by editing the quantity
- UI text: Bahasa Indonesia

## Branches and deploys

- Default branch: `main`
- Merging to it triggers: nothing (test app)

## Done means

- `npm test` passes
