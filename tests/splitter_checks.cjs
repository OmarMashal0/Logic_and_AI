const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Exercise the real divider's state transitions without a browser dependency.
function element() {
  return {
    style: { setProperty(key, value) { this[key] = value; } }, attributes: {}, events: {}, children: [], dataset: {},
    setAttribute(key, value) { this.attributes[key] = value; },
    addEventListener(key, fn) { this.events[key] = fn; },
    removeEventListener(key) { delete this.events[key]; },
    appendChild(child) { this.children.push(child); },
    focus() {}, setPointerCapture() {},
  };
}
const row = element();
row.children = [element(), element()];
row.children.forEach(c => c.dataset.testid = 'stColumn');
row.children[1].getBoundingClientRect = () => ({ left: 456 });
row.querySelector = () => null;
row.getBoundingClientRect = () => ({ left: 0, width: 1012 });
const root = element();
root.querySelectorAll = () => [row];
root.querySelector = () => null;
root.getBoundingClientRect = () => ({ top: 100 });
const saved = new Map();
const context = {
  window: { innerHeight: 900, addEventListener(key, fn) { this[key] = fn; } },
  document: { querySelector: () => root, createElement: element },
  sessionStorage: { getItem: key => saved.get(key) ?? null, setItem: (key, value) => saved.set(key, value) },
};
const source = fs.readFileSync(path.join(__dirname, '../src/gui/assets/workspace.js'), 'utf8')
  .replace('<script>', '').replace('</script>', '');
vm.runInNewContext(source, context);
const divider = row.children[2];
assert.equal(row.style.height, '100%');
assert.equal(root.style['--grid-left'], '456px');
assert.equal(row.children[0].style.height, '100%');
assert.equal(row.children[1].style.height, '100%');
assert.equal(divider.attributes['aria-valuenow'], '45');
assert.equal(row.children[0].style.gridColumn, '1');
assert.equal(row.children[1].style.gridColumn, '3');
const event = key => ({ key, preventDefault() {} });
divider.events.keydown(event('ArrowRight'));
assert.equal(divider.attributes['aria-valuenow'], '47');
divider.events.keydown(event('Home'));
assert.equal(divider.attributes['aria-valuenow'], '45');
divider.events.pointerdown({ button: 0, pointerId: 1, preventDefault() {} });
divider.events.pointermove({ clientX: 606 });
assert.equal(divider.attributes['aria-valuenow'], '60');
divider.events.pointermove({ clientX: 2000 });
assert.equal(divider.attributes['aria-valuenow'], '70');
divider.events.pointerup();
assert.equal(divider.events.pointermove, undefined);
divider.events.dblclick();
assert.equal(divider.attributes['aria-valuenow'], '45');
assert.equal(saved.get('graph-workspace-ratio'), '0.45');
console.log('Divider checks passed: 45/55, keyboard, drag, limits, cleanup and reset.');
