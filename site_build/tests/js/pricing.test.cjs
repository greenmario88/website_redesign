'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const P = require(path.join(__dirname, '..', '..', 'static', 'js', 'pricing.js'));
const data = JSON.parse(fs.readFileSync(process.env.BUILDER_DATA_JSON, 'utf8'));

function st(start, o) {
  return P.normalize(data, Object.assign(P.startState(data, start), o || {}));
}
const total = (s) => P.quote(data, s).total;
const idsOf = (level) => data.backdrops.filter((b) => b.level === level).map((b) => b.id);
const first = (level) => idsOf(level)[0];
const PRICED = data.backdrops.filter((b) => b.level !== null).map((b) => b.id);
const BASE = { hours: 2, backdrop: 'antique-white-wood', overlay: 'none', photo: ['photo'] };
const base = (o) => st('custom', Object.assign({}, BASE, o || {}));
const PRESETS = ['bronze', 'silver', 'gold', 'platinum'];

test('1 hoursPrice', () => {
  [[2, 200], [3, 300], [4, 345], [5, 390], [6, 435]].forEach(([h, v]) => assert.equal(P.hoursPrice(data, h), v));
  [1, 7, 4.5].forEach((h) => assert.throws(() => P.hoursPrice(data, h), RangeError));
});

test('2 normalize hours', () => {
  assert.equal(st('gold', { hours: 1 }).hours, 2);
  assert.equal(st('gold', { hours: 9 }).hours, 6);
  assert.equal(st('ready-set-booth', { hours: 1 }).hours, 2);
  assert.equal(st('your-booth', { hours: 9 }).hours, 6);
  assert.equal(st('custom').hours, null);
});

test('3 presets are package priced', () => {
  [400, 600, 800, 1000].forEach((t, i) => {
    const q = P.quote(data, st(PRESETS[i]));
    assert.equal(q.mode, 'package');
    assert.equal(q.total, t);
  });
});

test('4 equivalents and savings', () => {
  [445, 665, 890, 1110].forEach((v, i) => assert.equal(P.alacarteEquivalent(data, PRESETS[i]), v));
  [45, 65, 90, 110].forEach((v, i) => {
    const q = P.quote(data, st(PRESETS[i]));
    assert.equal(q.savings.amount, v);
    assert.equal(q.savings.percent, 10);
    const ratio = q.savings.amount / q.savings.equivalent;
    assert.ok(ratio >= 0.09 && ratio <= 0.11, PRESETS[i] + ' ratio ' + ratio);
  });
});

test('5 changes fall back to a la carte', () => {
  const g5 = P.quote(data, st('gold', { hours: 5 }));
  assert.equal(g5.mode, 'custom');
  assert.equal(g5.total, 935);
  assert.equal(total(st('bronze', { filters: true })), 565);
  assert.equal(total(st('silver', { photo: ['photo', 'gif'] })), 565);
  assert.equal(total(st('platinum', { extras: ['live_gallery', 'slideshow', 'screens', 'virtual_props'] })), 890);
  assert.equal(total(st('gold', { extras: ['live_gallery', 'slideshow', 'screens'] })), 865);
  const off = st('gold', { extras: ['live_gallery', 'screens', 'virtual_props'] });
  assert.equal(P.quote(data, off).mode, 'custom');
  const on = st('gold', { extras: ['live_gallery', 'slideshow', 'screens', 'virtual_props'] });
  const q = P.quote(data, on);
  assert.equal(q.mode, 'package');
  assert.equal(q.total, 800);
});

test('6 backdrop level rules', () => {
  const ok = (start, ids, tot) => ids.forEach((b) => {
    const q = P.quote(data, st(start, { backdrop: b }));
    assert.equal(q.mode, 'package', start + ' ' + b);
    assert.equal(q.total, tot, start + ' ' + b);
  });
  const none = (start, ids) => ids.forEach((b) => {
    const s = st(start, { backdrop: b });
    assert.equal(s.backdrop, null, start + ' ' + b);
    assert.deepEqual(P.missing(data, s), ['backdrop'], start + ' ' + b);
    assert.notEqual(P.quote(data, s).mode, 'package', start + ' ' + b);
  });
  ok('silver', idsOf('bronze').concat(idsOf('silver')), 600);
  none('silver', idsOf('gold').concat(idsOf('platinum')));
  ok('bronze', idsOf('bronze'), 400);
  none('bronze', idsOf('silver').concat(idsOf('gold'), idsOf('platinum')));
  ok('gold', idsOf('bronze').concat(idsOf('silver'), idsOf('gold')), 800);
  none('gold', idsOf('platinum'));
  ok('platinum', PRICED, 1000);
});

test('7 green screen', () => {
  const q = P.quote(data, st('platinum', { backdrop: 'green-screen' }));
  assert.equal(q.mode, 'package'); assert.equal(q.total, 1000);
  ['bronze', 'silver', 'gold'].forEach((id) => {
    const s = st(id, { backdrop: 'green-screen' });
    assert.equal(s.backdrop, null, id);
    assert.deepEqual(P.missing(data, s), ['backdrop'], id);
    assert.notEqual(P.quote(data, s).mode, 'package', id);
  });
});

test('8 photo rule', () => {
  const sets = [['photo'], ['photo', 'gif'], ['photo', 'gif', 'boomerang'], ['photo', 'gif', 'boomerang', 'video']];
  [300, 300, 400, 400].forEach((v, i) => assert.equal(total(base({ photo: sets[i] })), v));
});

test('9 filters', () => assert.equal(total(base({ filters: true })), 420));

test('10 overlays', () => {
  [['standard', 300], ['none', 300], ['custom', 350]].forEach(([o, v]) => assert.equal(total(base({ overlay: o })), v));
});

test('11 extras', () => {
  [['live_gallery', 0], ['slideshow', 50], ['screens', 100], ['virtual_props', 25], ['survey', 220]]
    .forEach(([e, v]) => assert.equal(total(base({ extras: [e] })), 300 + v, e));
});

test('12 max and min a la carte', () => {
  const all = data.extras.map((e) => e.id);
  const max = base({
    hours: 6, overlay: 'custom', photo: ['photo', 'gif', 'boomerang', 'video'], filters: true, extras: all
  });
  assert.equal(total(max), 1200);
  const min = base({ hours: 2, backdrop: 'own', overlay: 'none', photo: ['photo'] });
  assert.equal(total(min), 200);
  assert.deepEqual(P.missing(data, min), []);
});

test('13 build your own completeness', () => {
  const s = st('custom');
  assert.equal(P.startState(data, 'custom').overlay, 'standard');
  assert.equal(P.startState(data, 'custom').hours, null);
  assert.deepEqual(P.missing(data, s), ['hours', 'backdrop', 'capture']);
  assert.equal(P.quote(data, s).complete, false);
  assert.equal(total(s), 0);
  assert.equal(s.hours, null); assert.equal(s.backdrop, null); assert.equal(s.overlay, 'standard');
  assert.equal(total(st('custom', { hours: 3 })), 300);
  const full = { hours: 2, backdrop: 'antique-white-wood', overlay: 'none' };
  assert.deepEqual(P.missing(data, st('custom', Object.assign({ photo: [] }, full))), ['capture']);
  const ok = st('custom', Object.assign({ photo: ['photo'], filters: false, extras: [] }, full));
  assert.deepEqual(P.missing(data, ok), []);
  assert.deepEqual(P.missing(data, st('gold', { photo: [] })), ['capture']);
  assert.ok(P.missing(data, Object.assign({}, ok, { overlay: null })).includes('guest-photos'));
  assert.deepEqual(P.missing(data, { start: null, hours: null, backdrop: null, overlay: null, photo: [], filters: false, extras: [] })[0], 'start');
});

test('14 Ready-Set-Booth', () => {
  const r = (o) => st('ready-set-booth', o);
  const q = P.quote(data, r());
  assert.equal(q.total, 250); assert.equal(q.mode, 'instant');
  assert.equal(total(r({ hours: 4 })), 340);
  assert.equal(total(r({ hours: 6 })), 430);
  assert.equal(total(r({ filters: true, extras: ['live_gallery', 'screens'] })), 470);
  assert.equal(total(r({ photo: ['photo', 'gif'] })), 250);
  assert.equal(total(r({ photo: ['photo', 'gif', 'boomerang'] })), 350);
  idsOf('bronze').forEach((b) => assert.equal(total(r({ backdrop: b })), 250, b));
  idsOf('silver').concat(idsOf('gold'), idsOf('platinum')).forEach((b) => assert.equal(total(r({ backdrop: b })), 350, b));
  assert.equal(total(r({ overlay: 'custom' })), 300);
  assert.equal(total(r({ overlay: 'none' })), 250);
  const n = r({ photo: [], extras: [] });
  assert.deepEqual(n.photo, ['photo']);
  assert.deepEqual(n.extras, ['live_gallery']);
});

test('15 YOUR Booth', () => {
  const y = (o) => st('your-booth', o);
  const p = y();
  assert.equal(total(p), 150); assert.equal(p.backdrop, 'own'); assert.equal(p.overlay, 'own');
  assert.equal(total(y({ hours: 3 })), 195);
  assert.equal(total(y({ hours: 6 })), 330);
  assert.equal(total(y({ extras: ['live_gallery', 'slideshow'] })), 200);
  PRICED.forEach((b) => assert.equal(total(y({ backdrop: b })), 250, b));
  assert.equal(total(y({ overlay: 'standard' })), 150);
  assert.equal(total(y({ overlay: 'custom' })), 200);
  assert.equal(total(y({ photo: ['photo', 'gif'] })), 150);
  assert.equal(total(y({ photo: ['photo', 'gif', 'boomerang'] })), 250);
  assert.equal(total(y({ extras: ['live_gallery', 'survey'] })), 370);
  assert.deepEqual(P.overlayChoices(data, 'your-booth'), ['standard', 'custom', 'own']);
  ['none'].forEach((o) => {
    const s = y({ overlay: o });
    assert.equal(s.overlay, null);
    assert.ok(P.missing(data, s).indexOf('guest-photos') !== -1);
  });
});

test('16 no-backdrop availability', () => {
  ['bronze', 'silver', 'gold', 'platinum', 'ready-set-booth'].forEach((id) => {
    assert.ok(P.backdropChoices(data, id).indexOf('own') === -1, id);
    const s = st(id, { backdrop: 'own' });
    assert.equal(s.backdrop, null);
    assert.deepEqual(P.missing(data, s), ['backdrop']);
  });
  assert.ok(P.backdropChoices(data, 'custom').indexOf('own') !== -1);
  assert.ok(P.backdropChoices(data, 'your-booth').indexOf('own') !== -1);
});

test('17 text output', () => {
  const t = P.summaryText(data, st('gold', { hours: 5 }));
  assert.ok(t.includes('Total: $935'));
  assert.ok(t.includes('Custom build: based on Gold'));
  const g = P.summaryText(data, st('gold'));
  assert.ok(g.includes('Package price applies: Gold package $800'));
  assert.ok(g.includes('You save $90 (about 10%) with the Gold package'));
  assert.equal(P.formatMoney(1200), '$1200');
});

test('option price text', () => {
  const rsb = st('ready-set-booth');
  assert.equal(P.optionPrice(data, rsb, 'hours', 2), 'Included');
  assert.equal(P.optionPrice(data, rsb, 'hours', 3), '+$45');
  assert.equal(P.optionPrice(data, rsb, 'hours', 6), '+$180');
  assert.equal(P.optionPrice(data, st('custom'), 'hours', 4), '$345');
  assert.equal(P.optionPrice(data, st('custom'), 'start', 'gold'), '$800');
  assert.equal(P.optionPrice(data, rsb, 'backdrop', first('silver')), '+$100');
});

// ---- Added by the test pass: independent-oracle cross-checks and edge cases ----
const PH_ALL = ['photo', 'gif', 'boomerang', 'video'];
const EX_ALL = ['live_gallery', 'slideshow', 'screens', 'virtual_props', 'survey'];
const HOUR_RATE = [0, 100, 100, 100, 45, 45, 45];
const hoursOracle = (h) => { let t = 0; for (let i = 1; i <= h; i++) t += HOUR_RATE[i]; return t; };
const OV_PRICE = { standard: 0, custom: 50, none: 0, own: 0 };
const EX_PRICE = { live_gallery: 0, slideshow: 50, screens: 100, virtual_props: 25, survey: 220 };

function alacarteOracle(s) {
  return (s.hours ? hoursOracle(s.hours) : 0) + (s.backdrop && s.backdrop !== 'own' ? 100 : 0) +
    (s.overlay ? OV_PRICE[s.overlay] : 0) + (s.photo.length > 2 ? 100 : 0) + (s.filters ? 120 : 0) +
    s.extras.reduce((a, e) => a + EX_PRICE[e], 0);
}

test('18 every valid a la carte build matches an independent calculator', () => {
  const backdrops = data.backdrops.map((b) => b.id);
  for (let h = 2; h <= 6; h++) for (const b of backdrops) for (const o of ['standard', 'custom', 'none'])
    for (const nPhoto of [1, 2, 3, 4]) for (const f of [false, true]) for (const nEx of [0, 2, 5]) {
      const s = st('custom', { hours: h, backdrop: b, overlay: o, photo: PH_ALL.slice(0, nPhoto), filters: f, extras: EX_ALL.slice(0, nEx) });
      assert.equal(total(s), alacarteOracle(s), JSON.stringify(s));
    }
});

test('19 Instant Book totals match an independent calculator', () => {
  const all = data.backdrops.map((b) => b.id);
  for (const [id, basePrice, incBd, incOv, bds, ovs] of [
    ['ready-set-booth', 250, idsOf('bronze'), 'standard', PRICED, ['standard', 'custom', 'none']],
    ['your-booth', 150, ['own'], 'own', all, ['standard', 'custom', 'own']]]) {
    for (let h = 2; h <= 6; h++) for (const b of bds) for (const o of ovs) for (const nPhoto of [1, 2, 3, 4])
      for (const f of [false, true]) for (const extras of [['live_gallery'], EX_ALL]) {
        const s = st(id, { hours: h, backdrop: b, overlay: o, photo: PH_ALL.slice(0, nPhoto), filters: f, extras });
        const want = basePrice + (h - 2) * 45 + (incBd.includes(b) ? 0 : 100) + (o === incOv ? 0 : OV_PRICE[o]) +
          (nPhoto > 2 ? 100 : 0) + (f ? 120 : 0) + extras.reduce((a, e) => a + EX_PRICE[e], 0);
        assert.equal(total(s), want, id + ' ' + JSON.stringify(s));
        assert.equal(P.quote(data, s).mode, 'instant');
      }
  }
});

test('20 package contents: price is package only while contents match, savings 9-11% of own contents', () => {
  const lvl = {};
  PRESETS.forEach((id) => {
    lvl[id] = [].concat(...data.levels.slice(0, data.levels.indexOf(id) + 1).map(idsOf));
  });
  const price = { bronze: 400, silver: 600, gold: 800, platinum: 1000 };
  for (const id of PRESETS) {
    for (const b of PRICED) {
      const s = st(id, { backdrop: b });
      if (lvl[id].includes(b)) {
        const q = P.quote(data, s);
        assert.equal(q.mode, 'package', id + ' ' + b);
        assert.equal(q.total, price[id], id + ' ' + b);
      } else {
        assert.equal(s.backdrop, null, id + ' ' + b);
        assert.deepEqual(P.missing(data, s), ['backdrop'], id + ' ' + b);
      }
    }
    const eq = alacarteOracle(st(id));
    const ratio = (eq - price[id]) / eq;
    assert.ok(ratio >= 0.09 && ratio <= 0.11, id + ' ' + ratio);
  }
});

test('21 undoing a change restores the package price (change, then undo, on the live state)', () => {
  // Gold -> 5h -> 4h
  const gold = st('gold');
  const five = P.normalize(data, Object.assign({}, gold, { hours: 5 }));
  assert.equal(total(five), 935);
  assert.equal(P.quote(data, five).mode, 'custom');
  const four = P.normalize(data, Object.assign({}, five, { hours: 4 }));
  assert.equal(total(four), 800);
  assert.equal(P.quote(data, four).mode, 'package');
  // Every start: apply several changes one after another, then undo them one by one in reverse
  for (const id of PRESETS.concat(['ready-set-booth', 'your-booth'])) {
    const s0 = st(id), pristine = total(s0), mode0 = P.quote(data, s0).mode;
    const steps = [
      { hours: 6 }, { filters: !s0.filters }, { backdrop: P.backdropChoices(data, id).slice(-1)[0] },
      { extras: EX_ALL }, { photo: PH_ALL },
    ];
    let cur = s0;
    const trail = [s0];
    for (const c of steps) {
      cur = P.normalize(data, Object.assign({}, cur, c));
      trail.push(cur);
    }
    assert.notEqual(total(cur), pristine, id);
    for (let i = trail.length - 2; i >= 0; i--) {
      const prev = trail[i], undo = {};
      for (const k of ['hours', 'filters', 'backdrop', 'extras', 'photo']) undo[k] = prev[k];
      cur = P.normalize(data, Object.assign({}, cur, undo));
      assert.equal(total(cur), total(prev), id + ' undo ' + i);
    }
    assert.equal(total(cur), pristine, id);
    assert.equal(P.quote(data, cur).mode, mode0, id);
  }
});

test('21b level order comes from data.levels, not from the backdrops list', () => {
  const d = JSON.parse(JSON.stringify(data));
  const silverIds = idsOf('silver');
  d.backdrops.filter((b) => b.level === 'silver').forEach((b) => { b.level = 'gold'; });
  assert.deepEqual(P.backdropChoices(d, 'silver'), idsOf('bronze'));
  assert.equal(P.normalize(d, Object.assign(P.startState(d, 'silver'), { backdrop: first('gold') })).backdrop, null);
  assert.ok(P.backdropChoices(d, 'gold').includes(silverIds[0]));
  assert.equal(P.backdropIncluded(d, 'gold', silverIds[0]), true);
});

test('22 own backdrop and overlay availability by start', () => {
  for (const id of ['bronze', 'silver', 'gold', 'platinum', 'ready-set-booth']) {
    assert.ok(!P.backdropChoices(data, id).includes('own'), id);
    assert.deepEqual(P.overlayChoices(data, id), ['standard', 'custom', 'none']);
  }
  assert.deepEqual(P.overlayChoices(data, 'your-booth'), ['standard', 'custom', 'own']);
  assert.ok(P.backdropChoices(data, 'your-booth').includes('own'));
  assert.ok(P.backdropChoices(data, 'custom').includes('own'));
  // Cross-start values are dropped, never priced
  assert.equal(st('gold', { backdrop: 'own' }).backdrop, null);
  assert.equal(st('your-booth', { overlay: 'none' }).overlay, null);
  assert.equal(st('custom', { overlay: 'own' }).overlay, null);
});

test('23 hours bounds reject non-integers and out-of-range values', () => {
  for (const h of [0, 1, 7, 2.5, NaN, -1, '4', null, undefined]) assert.throws(() => P.hoursPrice(data, h), RangeError, String(h));
  for (const id of ['custom', 'gold', 'your-booth']) {
    assert.equal(st(id, { hours: 0 }).hours, 2);
    assert.equal(st(id, { hours: 100 }).hours, 6);
  }
});

test('24 required photo option for every start', () => {
  for (const id of ['custom', 'bronze', 'silver', 'gold', 'platinum']) {
    const s = st(id, { hours: 2, backdrop: 'antique-white-wood', overlay: 'none', photo: [] });
    assert.ok(P.missing(data, s).includes('capture'), id);
    assert.equal(P.quote(data, s).complete, false);
  }
  for (const id of ['ready-set-booth', 'your-booth']) assert.deepEqual(P.missing(data, st(id, { photo: [] })), []);
});

test('25 backdrop counts, order and defaults', () => {
  assert.equal(data.backdrops.length, 25);
  [['bronze', 4], ['silver', 6], ['gold', 7], ['platinum', 7]].forEach(([l, n]) => assert.equal(idsOf(l).length, n, l));
  assert.deepEqual(idsOf('bronze'), ['antique-white-wood', 'elegant-lights-and-greenery', 'gold-foil', 'red-rose-wall']);
  assert.deepEqual(idsOf('silver'), ['barn-door', 'earth-tone-portrait', 'emerald-watercolor', 'hedge', 'light-rock-wall', 'old-brick-wall']);
  assert.deepEqual(idsOf('gold'), ['blue-lights', 'color-smoke', 'floating-lights', 'gold-light-bokeh', 'luxury-marble-swirl', 'red-walkway', 'sweet-dream-bokeh']);
  assert.deepEqual(idsOf('platinum'), ['an-antique-love', 'autumn-balloon-arch', 'bohemian-wedding', 'firefly-wedding-arch', 'royal-blue-and-floral', 'wedding-courtyard', 'green-screen']);
  PRESETS.concat(['ready-set-booth']).forEach((id) => assert.equal(P.startState(data, id).backdrop, 'antique-white-wood', id));
  assert.equal(P.startState(data, 'your-booth').backdrop, 'own');
});

test('26 Guest Photos labels and defaults', () => {
  assert.equal(P.overlayLabel(data, 'custom', 'standard'), 'Standard Template');
  assert.equal(P.overlayLabel(data, 'custom', 'custom'), 'Custom Photo Template');
  assert.equal(P.overlayLabel(data, 'custom', 'none'), 'None');
  assert.equal(P.overlayLabel(data, 'your-booth', 'own'), 'You Provide');
  assert.equal(P.overlayLabel(data, 'ready-set-booth', 'standard'), 'Standard Template (name on photo)');
  ['gold', 'platinum'].forEach((id) => assert.equal(P.startState(data, id).overlay, 'custom', id));
  ['bronze', 'silver', 'ready-set-booth'].forEach((id) => assert.equal(P.startState(data, id).overlay, 'standard', id));
  assert.equal(P.startState(data, 'your-booth').overlay, 'own');
});

test('27 quote line order and labels', () => {
  assert.deepEqual(P.quote(data, st('gold')).lines.map((l) => l.key),
    ['base', 'hours', 'backdrop', 'photo', 'overlay', 'filters', 'extra-live_gallery', 'extra-slideshow',
      'extra-screens', 'extra-virtual_props', 'always-0']);
  const g5 = st('gold', { hours: 5 });
  const labels = P.quote(data, g5).lines.map((l) => l.label);
  assert.ok(labels.includes('Capture Types – Photo, GIF, Boomerang, Video'));
  assert.ok(labels.includes('Guest Photos – Custom Photo Template'));
  const t = P.summaryText(data, g5);
  assert.ok(t.includes('Capture Types – Photo, GIF, Boomerang, Video') && t.includes('Guest Photos – Custom Photo Template'));
});

test('28 hours option price text', () => {
  const h = (s, v) => P.optionPrice(data, s, 'hours', v);
  assert.deepEqual([2, 3, 4, 5, 6].map((v) => h(st('gold'), v)), ['\u2212$55', '+$45', 'Included', '+$135', '+$180']);
  assert.deepEqual([2, 3, 5].map((v) => h(st('bronze'), v)), ['\u2212$100', '+$0', '+$90']);
  assert.equal(h(st('gold', { filters: false }), 5), '+$45');
  assert.deepEqual([2, 4, 6].map((v) => h(st('ready-set-booth'), v)), ['Included', '+$90', '+$180']);
  assert.equal(h(st('custom'), 4), '$345');
});

/* ---- Testing: Change request 3 (independent calculator written from the spec text, hard-coded prices) ---- */
const SPEC_TIERS = {
  bronze: ['antique-white-wood', 'elegant-lights-and-greenery', 'gold-foil', 'red-rose-wall'],
  silver: ['barn-door', 'earth-tone-portrait', 'emerald-watercolor', 'hedge', 'light-rock-wall', 'old-brick-wall'],
  gold: ['blue-lights', 'color-smoke', 'floating-lights', 'gold-light-bokeh', 'luxury-marble-swirl', 'red-walkway', 'sweet-dream-bokeh'],
  platinum: ['an-antique-love', 'autumn-balloon-arch', 'bohemian-wedding', 'firefly-wedding-arch', 'royal-blue-and-floral', 'wedding-courtyard', 'green-screen'],
};
const SPEC_NAMES = ['Antique White Wood', 'Elegant Lights & Greenery', 'Gold Foil', 'Red Rose Wall', 'Barn Door', 'Earth Tone Portrait',
  'Emerald Watercolor', 'Hedge', 'Light Rock Wall', 'Old Brick Wall', 'Blue Lights', 'Color Smoke', 'Floating Lights', 'Gold Light Bokeh',
  'Luxury Marble Swirl', 'Red Walkway', 'Sweet Dream Bokeh', 'An Antique Love', 'Autumn Balloon Arch', 'Bohemian Wedding',
  'Firefly Wedding Arch', 'Royal Blue & Floral', 'Wedding Courtyard', 'Green Screen'];
const LV = ['bronze', 'silver', 'gold', 'platinum'];
const SPEC_ALL = LV.flatMap((l) => SPEC_TIERS[l]);

test('29 CR3 backdrop list matches the owner-approved names, tiers and order exactly', () => {
  const bs = data.backdrops.filter((b) => b.id !== 'own');
  assert.deepEqual(bs.map((b) => b.id), SPEC_ALL);
  assert.deepEqual(bs.map((b) => b.label), SPEC_NAMES);
  assert.deepEqual(bs.map((b) => b.level), LV.flatMap((l) => SPEC_TIERS[l].map(() => l)));
  assert.ok(bs.every((b) => b.price === 100));
  assert.equal(data.backdrops[0].id, 'own');
  assert.equal(data.backdrops[0].price, 0);
});

test('30 cumulative tier inclusion, Platinum includes Green Screen, Ready-Set-Booth includes only the 4 Bronze', () => {
  const included = (start) => SPEC_ALL.filter((b) => P.optionPrice(data, P.startState(data, start), 'backdrop', b) === 'Included');
  assert.deepEqual(included('bronze'), SPEC_ALL.slice(0, 4));
  assert.deepEqual(included('silver'), SPEC_ALL.slice(0, 10));
  assert.deepEqual(included('gold'), SPEC_ALL.slice(0, 17));
  assert.deepEqual(included('platinum'), SPEC_ALL);
  assert.deepEqual(included('ready-set-booth'), SPEC_TIERS.bronze);
  assert.deepEqual(included('your-booth'), []);
  assert.deepEqual(P.backdropChoices(data, 'your-booth'), ['own'].concat(SPEC_ALL));
  assert.deepEqual(P.backdropChoices(data, 'ready-set-booth'), SPEC_ALL);
});

test('31 full product against an independent calculator: start x hours x backdrop x guest photos x capture subset x filters x extras', () => {
  const HOURS = { 2: 200, 3: 300, 4: 345, 5: 390, 6: 435 };
  const OVER = { standard: 0, custom: 50, none: 0, own: 0 };
  const EXTRA = { live_gallery: 0, slideshow: 50, screens: 100, virtual_props: 25, survey: 220 };
  const PHS = ['photo', 'gif', 'boomerang', 'video'], EXS = Object.keys(EXTRA);
  const PRE = {
    bronze: [400, 'bronze', 'standard', ['photo', 'gif'], false, ['live_gallery']],
    silver: [600, 'silver', 'standard', ['photo', 'gif', 'boomerang'], true, ['live_gallery']],
    gold: [800, 'gold', 'custom', PHS, true, ['live_gallery', 'slideshow', 'screens', 'virtual_props']],
    platinum: [1000, 'platinum', 'custom', PHS, true, EXS],
  };
  const subsets = (a, min, must) => { const o = []; for (let m = 0; m < (1 << a.length); m++) { const s = a.filter((_, i) => m >> i & 1); if (s.length >= min && must.every((x) => s.includes(x))) o.push(s); } return o; };
  const same = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
  const alac = (h, b, o, ph, f, ex) => (h === null ? 0 : HOURS[h]) + (b && b !== 'own' ? 100 : 0) + (o ? OVER[o] : 0) + (ph.length > 2 ? 100 : 0) + (f ? 120 : 0) + ex.reduce((t, e) => t + EXTRA[e], 0);
  let n = 0;
  for (const start of ['custom', 'bronze', 'silver', 'gold', 'platinum', 'ready-set-booth', 'your-booth']) {
    const inst = start === 'ready-set-booth' || start === 'your-booth';
    const hs = start === 'custom' ? [null, 2, 3, 4, 5, 6] : [2, 3, 4, 5, 6];
    const bds = start === 'custom' || start === 'your-booth' ? ['own'].concat(SPEC_ALL) :
      PRE[start] ? LV.slice(0, LV.indexOf(PRE[start][1]) + 1).flatMap((l) => SPEC_TIERS[l]) : SPEC_ALL;
    const ovs = start === 'your-booth' ? ['standard', 'custom', 'own'] : ['standard', 'custom', 'none'];
    for (const h of hs) for (const b of bds) for (const o of ovs) for (const ph of subsets(PHS, 1, inst ? ['photo'] : []))
      for (const f of [false, true]) for (const ex of subsets(EXS, 0, inst ? ['live_gallery'] : [])) {
        const q = P.quote(data, { start, hours: h, backdrop: b, overlay: o, photo: ph, filters: f, extras: ex });
        let mode, tot;
        if (start === 'custom') { mode = 'alacarte'; tot = alac(h, b, o, ph, f, ex); }
        else if (PRE[start]) {
          const p = PRE[start];
          if (h === 4 && o === p[2] && f === p[4] && same(ph, p[3]) && same(ex, p[5]) && LV.indexOf(SPEC_ALL.includes(b) ? LV.find((l) => SPEC_TIERS[l].includes(b)) : 'x') <= LV.indexOf(p[1])
            && SPEC_ALL.includes(b)) { mode = 'package'; tot = p[0]; } else { mode = 'custom'; tot = alac(h, b, o, ph, f, ex); }
        } else {
          mode = 'instant';
          const incl = start === 'ready-set-booth' ? SPEC_TIERS.bronze.includes(b) : b === 'own';
          tot = (start === 'ready-set-booth' ? 250 : 150) + (h - 2) * 45 + (incl ? 0 : 100) + OVER[o] + (ph.length > 2 ? 100 : 0) + (f ? 120 : 0) + ex.reduce((t, e) => t + EXTRA[e], 0);
        }
        if (q.total !== tot || q.mode !== mode) assert.fail(`${start} ${h} ${b} ${o} ${ph} ${f} ${ex}: got ${q.mode} ${q.total}, want ${mode} ${tot}`);
        n++;
      }
  }
  assert.equal(n, 1412160);
  for (const start of PRESETS) {
    const own = LV.slice(0, LV.indexOf(PRE[start][1]) + 1).flatMap((l) => SPEC_TIERS[l]);
    for (const b of SPEC_ALL.filter((x) => !own.includes(x)))
      assert.equal(P.normalize(data, Object.assign(P.startState(data, start), { backdrop: b })).backdrop, null, start + ' ' + b);
  }
});

test('32 Build your own untouched state: $0, hours then backdrop then capture missing; package savings fixed', () => {
  const c = P.startState(data, 'custom');
  assert.equal(c.hours, null);
  assert.equal(total(c), 0);
  assert.deepEqual(P.missing(data, P.normalize(data, c)), ['hours', 'backdrop', 'capture']);
  assert.equal(total(Object.assign({}, c, { hours: 3 })), 300);
  const want = { bronze: [445, 45, 10], silver: [665, 65, 10], gold: [890, 90, 10], platinum: [1110, 110, 10] };
  for (const p of PRESETS) {
    const q = P.quote(data, st(p));
    assert.equal(q.mode, 'package');
    assert.deepEqual([q.savings.equivalent, q.savings.amount, q.savings.percent], want[p]);
  }
  assert.equal(P.startState(data, 'your-booth').overlay, 'own');
  assert.deepEqual(['custom', 'bronze', 'silver', 'gold', 'platinum', 'ready-set-booth'].map((s) => P.startState(data, s).overlay),
    ['standard', 'standard', 'standard', 'custom', 'custom', 'standard']);
});

test('33 exact backdrop ids offered per start', () => {
  const T = SPEC_TIERS;
  const want = {
    bronze: T.bronze,
    silver: T.bronze.concat(T.silver),
    gold: T.bronze.concat(T.silver, T.gold),
    platinum: SPEC_ALL,
    custom: ['own'].concat(SPEC_ALL),
    'ready-set-booth': SPEC_ALL,
    'your-booth': ['own'].concat(SPEC_ALL),
  };
  const len = { bronze: 4, silver: 10, gold: 17, platinum: 24, custom: 25, 'ready-set-booth': 24, 'your-booth': 25 };
  Object.keys(want).forEach((id) => {
    assert.deepEqual(P.backdropChoices(data, id), want[id], id);
    assert.equal(P.backdropChoices(data, id).length, len[id], id);
    assert.equal(P.backdropChoices(data, id).includes('green-screen'),
      ['platinum', 'custom', 'ready-set-booth', 'your-booth'].includes(id), id);
  });
});

test('34 Instant Book and Build your own are unchanged', () => {
  SPEC_ALL.forEach((b) => {
    assert.equal(total(st('ready-set-booth', { backdrop: b })), SPEC_TIERS.bronze.includes(b) ? 250 : 350, b);
    assert.equal(total(st('your-booth', { backdrop: b })), 250, b);
    assert.equal(total(base({ backdrop: b })), 300, b);
  });
  assert.equal(total(st('your-booth', { backdrop: 'own' })), 150);
  assert.equal(total(base({ backdrop: 'own' })), 200);
  assert.equal(P.backdropLabel(data, 'your-booth', 'own'), 'You provide the backdrop');
});

test('35 start switching uses the start state, never the old backdrop', () => {
  assert.equal(P.quote(data, st('platinum', { backdrop: 'green-screen' })).mode, 'package');
  assert.equal(total(st('platinum', { backdrop: 'green-screen' })), 1000);
  const starts = ['custom', 'bronze', 'silver', 'gold', 'platinum', 'ready-set-booth', 'your-booth'];
  const price = { bronze: 400, silver: 600, gold: 800, platinum: 1000 };
  starts.forEach((from) => starts.forEach((to) => {
    const dirty = Object.assign({}, P.startState(data, from), { backdrop: 'green-screen' });
    const carried = P.normalize(data, Object.assign({}, dirty, { start: to }));
    assert.ok(carried.backdrop === null || P.backdropChoices(data, to).includes(carried.backdrop), from + '>' + to);
    const s = P.startState(data, to);
    assert.deepEqual(s, P.startState(data, to), from + '>' + to);
    if (to === 'custom') assert.equal(s.backdrop, null);
    else assert.ok(P.backdropChoices(data, to).includes(s.backdrop), to);
    assert.deepEqual(s, P.normalize(data, s), to);
    if (price[to]) {
      const q = P.quote(data, s);
      assert.equal(q.mode, 'package', to);
      assert.equal(q.total, price[to], to);
    }
  }));
  assert.equal(P.normalize(data, Object.assign({}, st('platinum', { backdrop: 'green-screen' }), { start: 'gold' })).backdrop, null);
});
