import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';

const folder = new URL('../src/ui/screens/', import.meta.url);

test('every screen has a title and buttons with an id, a label and a handler', async () => {
  const files = readdirSync(folder).filter((name) => name.endsWith('.js'));
  assert.ok(files.length >= 8);
  for (const file of files) {
    const module = await import(new URL(file, folder));
    const screen = Object.values(module)[0];
    assert.equal(typeof screen.title, 'string', file);
    for (const button of screen.buttons) {
      assert.match(button.id, /^[a-z]+$/, file);
      assert.ok(button.label.length > 0, file);
      assert.match(button.onClick, /^(handle|open)[A-Z]/, file);
    }
  }
});
