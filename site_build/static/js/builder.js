/* Candid Pixels - pricing builder UI. DOM wiring only; all prices come from CPPricing. */
(function () {
  'use strict';
  var IDS = ['start', 'hours', 'backdrop', 'capture', 'guest-photos', 'extras', 'summary'];
  var NEED = {
    start: 'Choose a starting point to continue.', hours: 'Use the slider to choose a rental length to continue.',
    backdrop: 'Choose a backdrop to continue.', capture: 'Choose at least one capture type to continue.',
    'guest-photos': 'Choose a Guest Photos option to continue.'
  };

  /* Pure helpers (no DOM); exported for node tests. P is CPPricing. */
  function modeText(P, q) {
    return { package: q.startLabel + ' price', custom: 'Custom build: based on ' + q.basedOn,
      instant: q.startLabel + ' ' + P.formatMoney(q.basePrice) + ' + extras',
      alacarte: 'Build your own (à la carte)', none: '' }[q.mode];
  }
  function liveText(P, q) {
    return 'Total ' + P.formatMoney(q.total) + '. ' + (q.mode === 'package' ? P.savingsText(q) : modeText(P, q)) + '.';
  }
  function needText(id, start) {
    return id === 'backdrop' && start === 'custom' ? 'Choose a backdrop, or No backdrop, to continue.' : NEED[id] || '';
  }
  /* Index of the last step the visitor may open: the first incomplete step (or the last step). */
  function allowedIndex(miss) {
    var m = IDS.length - 1;
    miss.forEach(function (id) { m = Math.min(m, IDS.indexOf(id)); });
    return m;
  }
  /* aria-valuetext for the hours slider, e.g. "4 hours, +$90" or "2 hours, included". */
  function hoursValueText(P, data, state) {
    if (state.hours === null || state.hours === undefined) return 'Not chosen yet';
    var t = P.optionPrice(data, state, 'hours', state.hours);
    return state.hours + ' hours, ' + (t === 'Included' ? 'included' : t);
  }
  /* Levels (in data.levels order) that have at least one backdrop the start offers. */
  function visibleTiers(P, data, start) {
    var ok = P.backdropChoices(data, start);
    return data.levels.filter(function (lv) {
      return data.backdrops.some(function (b) { return b.level === lv && ok.indexOf(b.id) !== -1; });
    });
  }
  if (typeof module === 'object' && module.exports) {
    module.exports = { modeText: modeText, liveText: liveText, needText: needText, allowedIndex: allowedIndex,
      hoursValueText: hoursValueText, visibleTiers: visibleTiers, IDS: IDS };
    return;
  }

  var root = document.getElementById('build'), dataEl = document.getElementById('builder-data'), P = window.CPPricing;
  if (!root || !dataEl || !P) return;
  var data = JSON.parse(dataEl.textContent);
  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function $(s, c) { return (c || root).querySelector(s); }
  function $$(s, c) { return Array.prototype.slice.call((c || root).querySelectorAll(s)); }
  function has(l, v) { return l.indexOf(v) !== -1; }
  function text(el, t) { if (el.textContent !== t) el.textContent = t; }
  function show(el, on) { el.hidden = !on; }

  var form = $('.builder__form'), steps = $$('.builder-step'), tabs = $$('[data-goto]');
  var prevBtn = $('[data-prev]'), nextBtn = $('[data-next]'), need = $('#builder-need');
  var amountEl = $('.builder__amount'), modeEl = $('.builder__mode'), resetBtn = $('[data-reset]');
  var savingsEl = $('.builder__savings'), live = $('#builder-live');
  var backdropEl = $('.stage__backdrop'), caption = $('.stage__caption'), photos = $$('.stage__photo');
  var slider = $('.hours-slider__input'), sliderBox = $('.hours-slider'), ticks = $$('.hours-slider__ticks li');
  var hoursText = $('[data-hours-text]'), hoursPrice = $('[data-hours-price]'), hoursChosen = false;
  var NAV_KEYS = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End', 'PageUp', 'PageDown'];
  var copyText = $('#builder-copy-text'), copyStatus = $('#builder-copy-status');
  var state = { start: null, hours: null, backdrop: null, overlay: null, photo: [], filters: false, extras: [] };
  var current = 0, lastKey = '', timer = null, forceLive = false;

  function one(n) { var e = $('input[name="' + n + '"]:checked', form); return e ? e.value : null; }
  function many(n) { return $$('input[name="' + n + '"]:checked', form).map(function (e) { return e.value; }); }
  function readForm() {
    return { start: one('start'), hours: hoursChosen ? parseInt(slider.value, 10) : null, backdrop: one('backdrop'),
      overlay: one('overlay'), photo: many('photo'), filters: !!one('filters'), extras: many('extras') };
  }
  function writeBack() {
    var v = { start: state.start, backdrop: state.backdrop, overlay: state.overlay };
    $$('input', form).forEach(function (e) {
      var n = e.name;
      if (n === 'hours') return;
      e.checked = n === 'photo' || n === 'extras' ? has(state[n], e.value) : n === 'filters' ? state.filters : e.value === v[n];
    });
    var want = state.hours === null ? slider.min : String(state.hours);
    if (slider.value !== want) slider.value = want;  /* never fights a drag: state already equals the slider */
  }
  function startLabel(id) { return P.quote(data, { start: id, hours: null, photo: [], extras: [] }).startLabel; }
  function announce(t, force) {
    window.clearTimeout(timer);
    if (force) live.textContent = '';
    timer = window.setTimeout(function () { live.textContent = t; }, 400);
  }

  function renderOptions() {
    var st = state.start, label = st ? startLabel(st) : '', pre = !!data.presets.filter(function (p) { return p.id === st; }).length;
    var ins = data.instant.filter(function (i) { return i.id === st; })[0];
    var bd = P.backdropChoices(data, st), ov = P.overlayChoices(data, st);
    $$('.builder-option').forEach(function (o) {
      var k = o.getAttribute('data-option').split(':'), g = k[0], v = k[1], input = $('input', o);
      var price = $('[data-price]', o), name = $('.builder-option__name', o), inc;
      if (g === 'start') return;
      if (g === 'backdrop' || g === 'overlay') {
        var ok = has(g === 'backdrop' ? bd : ov, v);
        show(o, ok);
        input.disabled = !ok;
        text(name, g === 'backdrop' ? P.backdropLabel(data, st, v) : P.overlayLabel(data, st, v));
      }
      if (g === 'photo' || g === 'extras') {
        inc = !!ins && has(ins.included[g], v);
        input.disabled = inc;
        text(price, inc ? 'Included with ' + label : P.optionPrice(data, state, g, v));
      } else {
        text(price, P.optionPrice(data, state, g, v));
      }
    });
    var tiers = visibleTiers(P, data, st);
    $$('.backdrop-tier').forEach(function (t) {
      show(t, has(tiers, t.getAttribute('data-level')));
      var first = data.backdrops.filter(function (b) { return b.level === t.getAttribute('data-level'); })[0];
      var on = !!st && !!first && P.backdropIncluded(data, st, first.id), note = $('[data-tier-note]', t);
      text(note, on ? 'Included ' + (pre ? 'in ' : 'with ') + label : '');
      show(note, on);
    });
  }

  function renderHours() {
    var untouched = state.hours === null;
    sliderBox.classList.toggle('is-untouched', untouched);
    text(hoursText, untouched ? 'Not chosen yet' : state.hours + ' hours');
    text(hoursPrice, untouched ? '' : P.optionPrice(data, state, 'hours', state.hours));
    slider.setAttribute('aria-valuetext', hoursValueText(P, data, state));
    ticks.forEach(function (t) {
      t.classList.toggle('is-current', !untouched && parseInt(t.getAttribute('data-hours'), 10) === state.hours);
    });
  }

  function leave(el, fade) {
    if (el.hidden || el.classList.contains('is-leaving')) return;
    if (fade && !still) {
      el.classList.add('is-leaving');
      el.fadeTimer = window.setTimeout(function () { el.hidden = true; el.classList.remove('is-leaving'); }, 320);
    } else el.hidden = true;
  }
  /* Backdrop images sit in <template>s (no request) and are cloned in the first time they are needed. */
  function unpack(t) { t.parentNode.appendChild(t.content.cloneNode(true)); t.parentNode.removeChild(t); }
  function fill(el) {
    var tpl = $('template', el), art, im;
    if (!tpl) return;
    unpack(tpl);
    art = $('.stage__art', el);
    im = $('.stage__photo-img', art);
    function ready() { art.classList.add('is-ready'); }  /* the banner shows with its photo, never before it */
    /* a failed image is also `complete` (naturalWidth 0) and must not reveal the banner */
    if (im.complete && im.naturalWidth > 0) ready(); else im.addEventListener('load', ready);
  }
  function renderStage() {
    var b = state.backdrop && data.backdrops.filter(function (x) { return x.id === state.backdrop; })[0];
    var target = b && b.level !== null ? $('.stage__photo[data-backdrop="' + b.id + '"]') : null;
    if (target) fill(target);
    photos.forEach(function (el) {
      if (el === target) {
        window.clearTimeout(el.fadeTimer);
        el.classList.remove('is-leaving');
        el.hidden = false;
      } else leave(el, !!target);
    });
    var sw = b && b.id === 'own' ? 'own' : 'none';
    if (backdropEl.getAttribute('data-swatch') !== sw) backdropEl.setAttribute('data-swatch', sw);
    text(caption, b ? P.backdropLabel(data, state.start, b.id) : '');
    show(caption, !!b);
  }

  function renderTotal(q) {
    var mt = modeText(P, q), pkg = q.mode === 'package';
    text(amountEl, state.start ? P.formatMoney(q.total) : '—');
    text(modeEl, mt);
    show(modeEl, !!mt);
    show(resetBtn, q.mode === 'custom');
    text(resetBtn, 'Reset to ' + q.startLabel);
    text(savingsEl, pkg ? P.savingsText(q) : '');
    show(savingsEl, pkg);
    var key = state.start ? [q.total, q.mode].join('|') : '';
    if (key !== lastKey || (key && forceLive)) {
      lastKey = key;
      if (key) announce(liveText(P, q), forceLive);
    }
    forceLive = false;
  }

  function renderSummary(q) {
    var list = $('#builder-summary'), note = $('#builder-summary-note'), n = '';
    list.innerHTML = '';
    q.lines.concat(state.start ? [{ label: 'Total', amount: q.total, note: '', total: 1 }] : []).forEach(function (l) {
      var li = document.createElement('li');
      li.className = l.total ? 'builder-summary__total' : '';
      li.textContent = l.label + ' — ' + P.lineText(l);
      list.appendChild(li);
    });
    if (q.mode === 'package') n = 'Package price applies: ' + q.startLabel + ' ' + P.formatMoney(q.basePrice) + '. ' + P.savingsText(q) + '.';
    if (q.mode === 'custom') n = 'Custom build: based on ' + q.basedOn + '.';
    text(note, n);
    show(note, !!n);
    if (!copyText.hidden) { copyText.hidden = true; copyText.value = ''; }  /* never show a stale build */
    text(copyStatus, '');
  }

  function renderNav(miss) {
    var a = allowedIndex(miss), blocked = has(miss, IDS[current]);
    tabs.forEach(function (b, i) { b.disabled = i > a; });
    nextBtn.disabled = blocked;
    text(need, blocked ? needText(IDS[current], state.start) : '');
    return a;
  }

  function render() {
    var q = P.quote(data, state), miss = P.missing(data, state);
    renderOptions();
    renderHours();
    renderStage();
    renderTotal(q);
    renderSummary(q);
    var a = renderNav(miss);
    if (current > a) goTo(a);
  }

  function goTo(i) {
    var miss = P.missing(data, state), from = current;
    if (i < 0 || i >= steps.length || i > allowedIndex(miss)) return;
    steps[from].hidden = true;
    steps[from].className = 'builder-step';
    if (IDS[i] === 'backdrop') $$('.builder-option--thumb:not([hidden]) .backdrop-thumb template').forEach(unpack);  /* only the thumbnails the start shows */
    current = i;
    steps[i].hidden = false;
    if (i !== from && !still) steps[i].className = 'builder-step ' + (i > from ? 'is-enter-fwd' : 'is-enter-back');
    tabs.forEach(function (b, n) {
      if (n === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
    });
    var bar = tabs[i].parentNode.parentNode, d = tabs[i].getBoundingClientRect(), o = bar.getBoundingClientRect();
    if (d.right > o.right) bar.scrollLeft += d.right - o.right + 8;
    else if (d.left < o.left) bar.scrollLeft -= o.left - d.left + 8;
    text($('.builder__progress'), 'Step ' + (i + 1) + ' of ' + steps.length);
    show(prevBtn, i > 0);
    show(nextBtn, i < steps.length - 1);
    renderNav(miss);
    var legend = $('.builder-step__legend', steps[i]), r = legend.getBoundingClientRect(), h = $('.site-header', document);
    legend.focus({ preventScroll: true });
    if (r.top < (h ? h.getBoundingClientRect().bottom : 0) || r.bottom > window.innerHeight) {
      root.scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' });
    }
  }

  function setState(s, force) {
    state = s;
    forceLive = !!force;
    writeBack();
    render();
  }

  function touchSlider() {
    hoursChosen = true;
    setState(P.normalize(data, readForm()));
  }
  function chooseStart(id) {
    var st = P.startState(data, id);
    hoursChosen = st.hours !== null;
    setState(st, true);
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); });
  form.addEventListener('input', function (e) { if (e.target === slider) touchSlider(); });
  form.addEventListener('change', function (e) {
    var t = e.target;
    if (t === slider) return touchSlider();
    if (t.name !== 'start') return setState(P.normalize(data, readForm()));
    chooseStart(t.value);
  });
  slider.addEventListener('click', touchSlider);  /* a tap on the track counts even when the value stays 2 */
  /* Chrome fires no click/input for a touch tap on the thumb itself (e.g. thumb at 2), so pointerup counts too. */
  slider.addEventListener('pointerup', touchSlider);
  slider.addEventListener('keyup', function (e) { if (has(NAV_KEYS, e.key)) touchSlider(); });
  ticks.forEach(function (t) {
    t.addEventListener('click', function () {
      slider.value = t.getAttribute('data-hours');
      touchSlider();
    });
  });
  root.addEventListener('click', function (e) {
    var tg = e.target, card = tg.closest('.start-card'), btn = tg.closest('.start-card__toggle');
    if (!card) return;
    if (btn) {
      var open = !card.classList.contains('is-open');
      card.classList.toggle('is-open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      text(btn, open ? "Hide what's included" : "Show what's included");
    } else if (!tg.closest('a, button, input, label')) $('.start-card__input', card).click();
  });
  tabs.forEach(function (b, i) { b.addEventListener('click', function () { goTo(i); }); });
  nextBtn.addEventListener('click', function () { goTo(current + 1); });
  prevBtn.addEventListener('click', function () { goTo(current - 1); });
  resetBtn.addEventListener('click', function () {
    chooseStart(state.start);
    modeEl.focus({ preventScroll: true });
  });

  var down = null, view = $('.builder__viewport');
  view.addEventListener('pointerdown', function (e) {
    down = e.pointerType === 'touch' && !e.target.closest('.hours-slider') ? e : null;  /* dragging the slider never swipes */
  });
  view.addEventListener('pointercancel', function () { down = null; });
  view.addEventListener('pointerup', function (e) {
    if (!down || e.pointerType !== 'touch') return;
    var dx = e.clientX - down.clientX, dy = e.clientY - down.clientY;
    down = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) goTo(current + (dx < 0 ? 1 : -1));
  });

  function fallback(t) {
    var ok = false;
    copyText.value = t;
    copyText.hidden = false;
    copyText.focus();
    copyText.select();
    try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
    copyStatus.textContent = ok ? 'Copied.' : 'Press Ctrl/Cmd+C to copy.';
  }
  $('[data-copy]').addEventListener('click', function () {
    var t = P.summaryText(data, state);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(function () { copyStatus.textContent = 'Copied.'; }, function () { fallback(t); });
    } else fallback(t);
  });

  writeBack();
  render();
}());
