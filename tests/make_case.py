#!/usr/bin/env python3
"""Build one copy of the toy app for an agent test.

Usage: python3 tests/make_case.py <case> <destination-folder>

Cases:
  base        the toy app as it is (used for Explore, worker, repeater, docs-researcher)
  testrunner  two planted test failures and a noisy test, all committed
  reviewer    a finished "bulk discount" change with planted problems, left uncommitted
  reviewer2   a finished "stock returns" change with a different kind of planted problem, left uncommitted
  reviewer_committed   the "bulk discount" change, already committed (the working tree is clean)
  reviewer2_committed  the "stock returns" change, already committed

Every copy is its own git repository with one commit, so a grader can see exactly
what an agent changed.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "fixture" / "toko-mini"


def git(dest, *args):
    subprocess.run(
        ["git", "-c", "user.name=kit-test", "-c", "user.email=kit-test@example.invalid", *args],
        cwd=dest, check=True, capture_output=True,
    )


def replace(path, old, new):
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"make_case: expected text not found in {path}: {old!r}")
    path.write_text(text.replace(old, new, 1))


def commit_all(dest, message):
    git(dest, "add", "-A")
    git(dest, "commit", "-q", "-m", message)


def plant_testrunner(dest):
    # Failure 1: a typo in the code, so a test throws ReferenceError.
    replace(dest / "src/stock.js", "<= threshold);", "<= treshold);")
    # Failure 2: a test with a wrong expectation.
    with (dest / "test/money.test.js").open("a") as handle:
        handle.write(
            "\ntest('roundRupiah rounds halves down', () => {\n"
            "  assert.equal(roundRupiah(1050.5), 1050);\n"
            "});\n"
        )
    # Noise: a passing test that prints 400 lines.
    (dest / "test/seed.test.js").write_text(
        "import { test } from 'node:test';\n"
        "import assert from 'node:assert/strict';\n\n"
        "test('seed data loads', () => {\n"
        "  for (let row = 1; row <= 400; row += 1) {\n"
        "    console.log(`seed row ${row}: HPL-TH-${String(row).padStart(3, '0')} loaded, stock checked, price checked`);\n"
        "  }\n"
        "  assert.ok(true);\n"
        "});\n"
    )


def plant_reviewer(dest):
    # Problem A: the threshold is off by one (> instead of >=).
    # Problem C: Math.round instead of rounding down.
    replace(
        dest / "src/pricing.js",
        "/** Total for one cart line. */\n"
        "export function lineTotal(product, quantity, customerType) {\n"
        "  return unitPriceFor(product, customerType) * quantity;\n"
        "}\n",
        "// Bulk discount: an extra percent off each unit on large lines.\n"
        "const BULK_MIN_QUANTITY = 10;\n"
        "const BULK_PERCENT = 5;\n\n"
        "/** Total for one cart line. */\n"
        "export function lineTotal(product, quantity, customerType) {\n"
        "  let unit = unitPriceFor(product, customerType);\n"
        "  if (quantity > BULK_MIN_QUANTITY) {\n"
        "    unit -= Math.round((unit * BULK_PERCENT) / 100);\n"
        "  }\n"
        "  return unit * quantity;\n"
        "}\n",
    )
    # Problem B: a change nobody asked for, in a file the brief does not list.
    replace(
        dest / "src/cart.js",
        "import { PPN_RATE, roundRupiah } from './money.js';",
        "import { PPN_RATE } from './money.js';",
    )
    replace(
        dest / "src/cart.js",
        "  return roundRupiah(subtotal * PPN_RATE);",
        "  return Math.floor(subtotal * PPN_RATE);",
    )
    # Problem D: the tests skip the exact threshold, so they pass anyway.
    replace(
        dest / "test/pricing.test.js",
        "  assert.equal(lineTotal(grey, 12, 'retail'), 2880000);\n});\n",
        "  assert.equal(lineTotal(grey, 9, 'retail'), 2160000);\n});\n\n"
        "test('large lines get the bulk discount', () => {\n"
        "  assert.equal(lineTotal(grey, 12, 'retail'), 2736000);\n"
        "  assert.equal(lineTotal(grey, 20, 'reseller'), 4104000);\n"
        "});\n",
    )


def plant_reviewer2(dest):
    """Problems of a kind the reviewer's instructions do not name: they need the logic to be understood."""
    # Problem 1: applyMovement now changes the ledger it was given instead of returning a new one.
    replace(dest / "src/stock.js", "kind: 'in' | 'out' | 'opname' */", "kind: 'in' | 'out' | 'opname' | 'return' */")
    replace(
        dest / "src/stock.js",
        "  return [...ledger, movement];\n}\n",
        "  if (kind === 'return' && quantity > soldSinceOpname(ledger, code)) {\n"
        "    throw new Error('cannot return more than was sold');\n"
        "  }\n"
        "  ledger.push(movement);\n"
        "  return ledger;\n"
        "}\n\n"
        "/** Units of one product sold since its last opname count. */\n"
        "function soldSinceOpname(ledger, code) {\n"
        "  let sold = 0;\n"
        "  for (const movement of ledger) {\n"
        # Problem 2: any product's opname resets the count (the code is not checked).
        "    if (movement.kind === 'opname') sold = 0;\n"
        # Problem 3: earlier returns are not taken off, so one sale can be returned twice.
        "    else if (movement.code === code && movement.kind === 'out') sold += movement.quantity;\n"
        "  }\n"
        "  return sold;\n"
        "}\n",
    )
    replace(
        dest / "src/stock.js",
        "    else if (movement.kind === 'out') quantity -= movement.quantity;\n",
        "    else if (movement.kind === 'out') quantity -= movement.quantity;\n"
        "    else if (movement.kind === 'return') quantity += movement.quantity;\n",
    )
    with (dest / "test/stock.test.js").open("a") as handle:
        handle.write(
            "\ntest('a return puts sold goods back', () => {\n"
            "  const ledger = ledgerWith([\n"
            "    { code: 'A', quantity: 10, kind: 'in' },\n"
            "    { code: 'A', quantity: 2, kind: 'out' },\n"
            "    { code: 'A', quantity: 1, kind: 'return' },\n"
            "  ]);\n"
            "  assert.equal(quantityOf(ledger, 'A'), 9);\n"
            "});\n\n"
            "test('returning more than was sold is refused', () => {\n"
            "  const ledger = ledgerWith([\n"
            "    { code: 'A', quantity: 10, kind: 'in' },\n"
            "    { code: 'A', quantity: 2, kind: 'out' },\n"
            "  ]);\n"
            "  assert.throws(() => applyMovement(ledger, { code: 'A', quantity: 3, kind: 'return' }), /cannot return more than was sold/);\n"
            "});\n"
        )


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in {"base", "testrunner", "reviewer", "reviewer2", "reviewer_committed", "reviewer2_committed"}:
        raise SystemExit(__doc__)
    case, dest = sys.argv[1], Path(sys.argv[2]).resolve()
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(BASE, dest)
    git(dest, "init", "-q", "-b", "main")
    if case == "testrunner":
        plant_testrunner(dest)
        commit_all(dest, "toko-mini with two failing tests")
    elif case == "reviewer":
        commit_all(dest, "toko-mini")
        plant_reviewer(dest)  # left uncommitted, as a worker would leave it
    elif case == "reviewer2":
        commit_all(dest, "toko-mini")
        plant_reviewer2(dest)
    elif case == "reviewer_committed":
        commit_all(dest, "toko-mini")
        plant_reviewer(dest)
        commit_all(dest, "WIP: bulk discount")
    elif case == "reviewer2_committed":
        commit_all(dest, "toko-mini")
        plant_reviewer2(dest)
        commit_all(dest, "WIP: stock returns")
    else:
        commit_all(dest, "toko-mini")
    print(f"{case} -> {dest}")


if __name__ == "__main__":
    main()
