/* Runs the shipped web/app.js against a minimal DOM stub and checks what it
   actually renders. Node has no DOM, so this stub implements just the handful
   of methods app.js uses. Run: node test_app.js */
'use strict';
const fs = require('fs');

function makeEl(tag) {
  const el = {
    tagName: tag, className: '', dataset: {}, style: {}, children: [],
    _html: '', value: '', options: [], onclick: null, onchange: null, oninput: null,
    get innerHTML() { return this._html; },
    set innerHTML(v) { this._html = v; },
    get innerText() {
      return this._html.replace(/<br\s*\/?>/gi, '\n').replace(/<\/(div|tr|p|table)>/gi, '\n')
        .replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ');
    },
    appendChild(c) { this.children.push(c); return c; },
    insertAdjacentHTML(_, h) { this._html += h; if (this.tagName === 'select') this._parseOpts(); },
    _parseOpts() {
      this.options = [...this._html.matchAll(/<option value="([^"]+)"([^>]*)>/g)]
        .map(m => ({ value: m[1], selected: /selected/.test(m[2]) }));
      const sel = this.options.find(o => o.selected);
      if (sel) this.value = sel.value;
    },
    dispatchEvent(e) { const h = this['on' + e.type]; if (h) h.call(this); },
    classList: { toggle() {}, add() {}, remove() {}, contains() { return false; } },
    querySelector(sel) { return findIn(this._html, sel); },
    querySelectorAll() { return []; },
    getBoundingClientRect() { return { width: 0, height: 0 }; },
    focus() {}, click() { if (this.onclick) this.onclick(); },
  };
  return el;
}
function findIn() { return null; }

const els = {};
function el(id) { if (!els[id]) { els[id] = makeEl(id === 'smonth' || id === 'sday' ? 'select' : 'div'); } return els[id]; }

const tabs = ['today', 'week', 'month', 'year', 'convert', 'about'].map(t => {
  const b = makeEl('button'); b.dataset.tab = t; return b;
});

global.window = { STELLAR_DATA: null, scrollTo() {} };
// Node 24 defines navigator as a getter-only global; app.js only feature-tests it
Object.defineProperty(globalThis, 'navigator', { value: {}, configurable: true });
global.location = { protocol: 'file:' };
global.document = {
  getElementById: el,
  createElement: makeEl,
  createDocumentFragment: () => makeEl('frag'),
  querySelector(sel) {
    const m = /data-tab="([^"]+)"/.exec(sel);
    if (m) return tabs.find(t => t.dataset.tab === m[1]);
    const id = /^#(\w+)/.exec(sel);
    if (id) return el(id[1]);
    return null;
  },
  querySelectorAll(sel) { return sel.includes('#tabs') ? tabs : []; },
};
global.Event = class { constructor(t) { this.type = t; } };

eval(fs.readFileSync('web/data.js', 'utf8'));
global.window.STELLAR_DATA = window.STELLAR_DATA;
eval(fs.readFileSync('web/app.js', 'utf8'));

const view = el('view');
const go = t => tabs.find(x => x.dataset.tab === t).click();
const text = () => view.innerText.split('\n').map(s => s.trim()).filter(Boolean);

let fail = 0;
const ok = (c, label, got) => {
  if (!c) { fail++; console.log('  FAIL', label, '->', got); }
  else console.log('  ok  ', label, got === undefined ? '' : '-> ' + got);
};

console.log('Rendering the shipped app.js\n');
console.log('EPOCH in data.js:', window.STELLAR_DATA.epoch);
ok(window.STELLAR_DATA.epoch === 2793, 'epoch is 2793', window.STELLAR_DATA.epoch);

// --- converter: Stellar -> Gregorian
go('convert');
const sy = el('syear'), sm = el('smonth'), sd = el('sday'), gi = el('gdate');
function stellarToG(year, monthIndex, day) {
  sy.value = String(year); sy.dispatchEvent(new Event('input'));
  sm.value = String(monthIndex); sm.dispatchEvent(new Event('change'));
  sd.value = String(day); sd.dispatchEvent(new Event('change'));
  return el('sres').innerText.split('\n').map(s => s.trim()).filter(Boolean)[0];
}
function gToStellar(isoStr) {
  gi.value = isoStr; gi.dispatchEvent(new Event('change'));
  return el('gres').innerText.split('\n').map(s => s.trim()).filter(Boolean)[0];
}

console.log('\nTHE ANCHOR');
ok(stellarToG(1, 0, 1) === 'December 21, 2793 BCE',
   'Sirius 1, Year 1 = December 21, 2793 BCE', stellarToG(1, 0, 1));

console.log('\nTHE 1 BCE -> 1 CE TRANSITION');
ok(stellarToG(2793, 0, 1) === 'December 21, 1 BCE', 'Sirius 1, Year 2793', stellarToG(2793, 0, 1));
ok(stellarToG(2793, 0, 11) === 'December 31, 1 BCE', 'Sirius 11, Year 2793', stellarToG(2793, 0, 11));
ok(stellarToG(2793, 0, 12) === 'January 1, 1 CE', 'Sirius 12, Year 2793', stellarToG(2793, 0, 12));
ok(gToStellar('0001-01-01') === 'Sirius 12 Year 2793', 'Jan 1, 1 CE -> Sirius 12', gToStellar('0001-01-01'));

console.log('\nMODERN DATES');
ok(gToStellar('2026-12-21') === 'Sirius 1 Year 4819', 'Dec 21, 2026', gToStellar('2026-12-21'));
ok(gToStellar('2027-12-21') === 'Orion 6 Year 4819', 'Dec 21, 2027 = the leap feast', gToStellar('2027-12-21'));
ok(gToStellar('2027-12-22') === 'Sirius 1 Year 4820', 'Dec 22, 2027 opens Year 4820', gToStellar('2027-12-22'));
ok(gToStellar('2028-02-29') === 'Leo 7 Year 4820', 'Feb 29, 2028', gToStellar('2028-02-29'));
ok(gToStellar('2028-03-01') === 'Leo 8 Year 4820', 'Mar 1, 2028 (realigned)', gToStellar('2028-03-01'));
ok(gToStellar('1582-10-15') === 'Pegasus 20 Year 4374', 'Oct 15, 1582', gToStellar('1582-10-15'));

console.log('\nORION IN A LONG YEAR');
ok(sd.options.length === 6 || stellarToG(4819, 12, 6) === 'December 21, 2027',
   'Orion of Year 4819 has 6 days', stellarToG(4819, 12, 6));
ok(stellarToG(4820, 12, 5) === 'December 20, 2028', 'Year 4820 Orion has 5, ending Dec 20',
   stellarToG(4820, 12, 5));

console.log('\nVIEWS RENDER');
for (const t of ['today', 'week', 'month', 'year', 'about']) {
  go(t);
  const lines = text();
  ok(lines.length > 3, t + ' view renders', lines.length + ' lines');
}
go('about');
const about = view.innerText;
ok(/December 21, 2793 BCE/.test(about), 'About states the epoch');
ok(/Year 4819/.test(about), 'About states the current year number');
ok(!/placeholder|open decision|TODO|approx/i.test(about), 'About carries no work-in-progress language');

console.log(fail ? `\n${fail} FAILURES` : '\nALL CHECKS PASSED');
process.exit(fail ? 1 : 0);
