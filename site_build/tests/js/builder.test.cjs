'use strict';
// builder.js pure helpers (no DOM). Needs BUILDER_DATA_JSON like the pricing suite.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const js = path.join(__dirname, '..', '..', 'static', 'js');
const P = require(path.join(js, 'pricing.js'));
const B = require(path.join(js, 'builder.js'));
const data = JSON.parse(fs.readFileSync(process.env.BUILDER_DATA_JSON, 'utf8'));
const quote = (id, o) => P.quote(data, P.normalize(data, Object.assign(P.startState(data, id), o || {})));

test('liveText announces only the total and price mode', () => {
  assert.equal(B.liveText(P, quote('gold')), 'Total $800. You save $90 (about 10%) with the Gold package.');
  assert.equal(B.liveText(P, quote('gold', { hours: 5 })), 'Total $935. Custom build: based on Gold.');
  assert.equal(B.liveText(P, quote('ready-set-booth')), 'Total $250. Ready-Set-Booth $250 + extras.');
  assert.equal(B.liveText(P, quote('custom')), 'Total $0. Build your own (à la carte).');
});

test('modeText', () => {
  assert.equal(B.modeText(P, quote('silver')), 'Silver package price');
  assert.equal(B.modeText(P, quote('silver', { filters: false })), 'Custom build: based on Silver');
});

test('IDS', () => {
  assert.deepEqual(B.IDS, ['start', 'hours', 'backdrop', 'capture', 'guest-photos', 'extras', 'summary']);
});

test('needText', () => {
  assert.equal(B.needText('hours', 'custom'), 'Use the slider to choose a rental length to continue.');
  assert.equal(B.needText('capture', 'gold'), 'Choose at least one capture type to continue.');
  assert.equal(B.needText('guest-photos', 'gold'), 'Choose a Guest Photos option to continue.');
  assert.equal(B.needText('backdrop', 'custom'), 'Choose a backdrop, or No backdrop, to continue.');
  assert.equal(B.needText('backdrop', 'gold'), 'Choose a backdrop to continue.');
  assert.equal(B.needText('summary', 'gold'), '');
});

test('allowedIndex limits step navigation to the first incomplete step', () => {
  assert.equal(B.allowedIndex(['start', 'hours']), 0);
  assert.equal(B.allowedIndex(['hours', 'backdrop', 'capture']), 1);
  assert.equal(B.allowedIndex(['capture']), 3);
  assert.equal(B.allowedIndex(['guest-photos']), 4);
  assert.equal(B.allowedIndex([]), 6);
  assert.equal(B.IDS.length, 7);
});

test('hoursValueText', () => {
  const v = (id, hours) => B.hoursValueText(P, data, P.normalize(data, Object.assign(P.startState(data, id), { hours })));
  assert.equal(v('ready-set-booth', 4), '4 hours, +$90');
  assert.equal(v('ready-set-booth', 2), '2 hours, included');
  assert.equal(v('custom', 4), '4 hours, $345');
  assert.equal(v('gold', 2), '2 hours, \u2212$55');
  assert.equal(B.hoursValueText(P, data, P.startState(data, 'custom')), 'Not chosen yet');
});

test('visibleTiers', () => {
  const all = ['bronze', 'silver', 'gold', 'platinum'];
  assert.deepEqual(B.visibleTiers(P, data, 'bronze'), ['bronze']);
  assert.deepEqual(B.visibleTiers(P, data, 'silver'), ['bronze', 'silver']);
  assert.deepEqual(B.visibleTiers(P, data, 'gold'), ['bronze', 'silver', 'gold']);
  ['platinum', 'custom', 'ready-set-booth', 'your-booth'].forEach((id) => assert.deepEqual(B.visibleTiers(P, data, id), all, id));
});
