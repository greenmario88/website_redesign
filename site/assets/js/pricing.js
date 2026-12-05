/* Candid Pixels - pricing engine. Pure functions over the builder data; no DOM. */
(function (root, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.CPPricing = factory();
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function find(list, id) {
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function has(list, v) { return list.indexOf(v) !== -1; }
  function ids(list) { return list.map(function (x) { return x.id; }); }
  function copy(o) { return JSON.parse(JSON.stringify(o)); }
  function money(n) { return '$' + n; }
  function plus(n) { return n === 0 ? 'Free' : '+' + money(n); }
  function order(all, wanted) { return all.filter(function (v) { return has(wanted, v); }); }
  function preset(d, id) { return find(d.presets, id); }
  function instant(d, id) { return find(d.instant, id); }

  function hoursPrice(d, h) {
    var c = d.hours, t = 0, n, i;
    if (typeof h !== 'number' || Math.floor(h) !== h || h < c.min || h > c.max) {
      throw new RangeError('hours must be an integer ' + c.min + '..' + c.max);
    }
    for (n = 1; n <= h; n++) {
      for (i = 0; i < c.tiers.length; i++) if (n >= c.tiers[i].first && n <= c.tiers[i].last) t += c.tiers[i].per_hour;
    }
    return t;
  }

  function startState(d, id) {
    var src = preset(d, id) || instant(d, id), s = copy(src ? src.state : d.custom_start);
    s.start = src ? id : 'custom';
    return s;
  }
  function backdropChoices(d, id) {
    var p = preset(d, id), top = p ? d.levels.indexOf(p.backdrop_level) : -1;
    return d.backdrops.filter(function (b) {
      if (b.id === 'own') return has(d.own_backdrop_starts, id);
      return !p || d.levels.indexOf(b.level) <= top;
    }).map(function (b) { return b.id; });
  }
  function overlayChoices(d, id) {
    return (instant(d, id) || d).overlay_choices.slice();
  }
  function backdropIncluded(d, id, bid) {
    var p = preset(d, id), ins = instant(d, id), b = find(d.backdrops, bid), level;
    if (!b) return false;
    if (ins && has(ins.included.backdrops, bid)) return true;
    level = p ? p.backdrop_level : ins ? ins.included.backdrop_level : null;
    if (level === null || b.level === null) return false;
    return d.levels.indexOf(b.level) <= d.levels.indexOf(level);
  }

  function normalize(d, st) {
    var s = copy(st), ins = instant(d, s.start), n = Number(s.hours);
    s.hours = s.hours === null || s.hours === undefined || !isFinite(n) ? null :
      Math.min(d.hours.max, Math.max(d.hours.min, Math.round(n)));
    if (!has(backdropChoices(d, s.start), s.backdrop)) s.backdrop = null;
    if (!has(overlayChoices(d, s.start), s.overlay)) s.overlay = null;
    s.photo = order(ids(d.photo.choices), (s.photo || []).concat(ins ? ins.included.photo : []));
    s.extras = order(ids(d.extras), (s.extras || []).concat(ins ? ins.included.extras : []));
    s.filters = !!s.filters;
    return s;
  }

  function missing(d, s) {
    var out = [];
    if (!s.start || (s.start !== 'custom' && !preset(d, s.start) && !instant(d, s.start))) out.push('start');
    if (s.hours === null || s.hours === undefined) out.push('hours');
    if (!s.backdrop) out.push('backdrop');
    if (s.photo.length < d.photo.min) out.push('capture');
    if (!s.overlay) out.push('guest-photos');
    return out;
  }

  function same(a, b) { return a.length === b.length && order(a, b).length === a.length; }
  function isPackagePrice(d, s) {
    var p = preset(d, s.start), t = p && p.state;
    return !!p && !missing(d, s).length && s.hours === t.hours && s.overlay === t.overlay &&
      !!s.filters === t.filters && same(s.photo, t.photo) && same(s.extras, t.extras) &&
      backdropIncluded(d, s.start, s.backdrop);
  }

  function surcharge(d, s) { return s.photo.length > d.photo.free_up_to ? d.photo.surcharge : 0; }
  function alacarteTotal(d, s) {
    var t = surcharge(d, s) + (s.filters ? d.filters.price : 0);
    if (s.hours !== null) t += hoursPrice(d, s.hours);
    if (s.backdrop) t += find(d.backdrops, s.backdrop).price;
    if (s.overlay) t += find(d.overlays, s.overlay).price;
    s.extras.forEach(function (e) { t += find(d.extras, e).price; });
    return t;
  }
  function alacarteEquivalent(d, id) { return alacarteTotal(d, startState(d, id)); }

  function label(d, list, key, id, start) {
    var ins = instant(d, start), o = find(list, id);
    return ins && ins[key] && ins[key][id] ? ins[key][id] : o ? o.label : id;
  }
  function backdropLabel(d, start, id) { return label(d, d.backdrops, 'backdrop_labels', id, start); }
  function overlayLabel(d, start, id) { return label(d, d.overlays, 'overlay_labels', id, start); }

  function withHours(s, h) { var c = copy(s); c.hours = h; return c; }

  function optionPrice(d, s, group, v) {
    var ins = instant(d, s.start), p = preset(d, v) || instant(d, v), pre = preset(d, s.start), delta;
    if (group === 'start') return p ? money(p.price) : 'À la carte';
    if (group === 'hours') {
      if (pre) {
        if (v === pre.state.hours) return 'Included';
        delta = quote(d, normalize(d, withHours(s, v))).total - quote(d, normalize(d, withHours(s, pre.state.hours))).total;
        return (delta >= 0 ? '+' : '\u2212') + money(Math.abs(delta));
      }
      if (!ins) return money(hoursPrice(d, v));
      return v <= ins.included_hours ? 'Included' : '+' + money((v - ins.included_hours) * ins.extra_hour_price);
    }
    if (group === 'backdrop') return backdropIncluded(d, s.start, v) ? 'Included' : plus(find(d.backdrops, v).price);
    if (group === 'overlay') return ins && ins.included.overlay === v ? 'Included' : plus(find(d.overlays, v).price);
    if (group === 'filters') return plus(d.filters.price);
    if (group === 'extras') return ins && has(ins.included.extras, v) ? 'Included' : plus(find(d.extras, v).price);
    return ins && has(ins.included.photo, v) ? 'Included' : '';
  }

  function quote(d, s) {
    var p = preset(d, s.start), ins = instant(d, s.start), pkg = p && isPackagePrice(d, s), L = [], t = 0;
    var q = { mode: 'none', startId: s.start || null, startLabel: '', basedOn: null, basePrice: null,
              savings: null, lines: L, total: 0, complete: !missing(d, s).length };
    if (!s.start) return q;
    q.startLabel = p ? p.label + ' package' : ins ? ins.label : 'Build your own';
    q.mode = ins ? 'instant' : pkg ? 'package' : p ? 'custom' : 'alacarte';
    if (p) { q.basePrice = p.price; if (!pkg) q.basedOn = p.label; }
    /* add(): a line costs 0 ("Included") in package mode or when the start includes it, else its price. */
    function add(key, text, price, inc) {
      var amt = pkg || inc ? 0 : price;
      L.push({ key: key, label: text, amount: amt, note: amt ? '' : pkg || inc ? 'Included' : 'Free' });
      t += amt;
    }
    if (pkg || ins) {
      q.basePrice = (p || ins).price;
      L.push({ key: 'base', label: q.startLabel, amount: q.basePrice, note: '' });
      t = q.basePrice;
    }
    if (s.hours !== null) {
      if (!ins) add('hours', s.hours + ' hours', hoursPrice(d, s.hours));
      else if (s.hours > ins.included_hours) {
        var n = s.hours - ins.included_hours;
        add('hours', n + ' extra hour' + (n === 1 ? '' : 's'), n * ins.extra_hour_price);
      }
    }
    if (s.backdrop) {
      add('backdrop', 'Backdrop – ' + backdropLabel(d, s.start, s.backdrop), find(d.backdrops, s.backdrop).price,
        !!ins && backdropIncluded(d, s.start, s.backdrop));
    }
    if (s.photo.length) {
      add('photo', 'Capture Types – ' + s.photo.map(function (x) { return find(d.photo.choices, x).label; }).join(', '),
        surcharge(d, s), !!ins && !surcharge(d, s));
    }
    if (s.overlay) {
      add('overlay', 'Guest Photos – ' + overlayLabel(d, s.start, s.overlay), find(d.overlays, s.overlay).price,
        !!ins && ins.included.overlay === s.overlay);
    }
    if (s.filters) add('filters', d.filters.label, d.filters.price);
    s.extras.forEach(function (e) {
      var x = find(d.extras, e);
      add('extra-' + e, x.label, x.price, !!ins && has(ins.included.extras, e));
    });
    d.always_included.forEach(function (a, i) { L.push({ key: 'always-' + i, label: a, amount: 0, note: 'Included' }); });
    q.total = t;
    if (pkg) {
      var eq = alacarteEquivalent(d, p.id), amt = eq - p.price;
      q.savings = { amount: amt, percent: Math.round(100 * amt / eq), equivalent: eq };
    }
    return q;
  }

  function lineText(l) { return l.amount === 0 ? l.note || 'Free' : money(l.amount); }
  function savingsText(q) {
    return 'You save ' + money(q.savings.amount) + ' (about ' + q.savings.percent + '%) with the ' + q.startLabel;
  }
  function summaryText(d, s) {
    var q = quote(d, s), o = ['My Candid Pixels photo booth build', 'Starting point: ' + q.startLabel];
    if (q.mode === 'custom') o.push('Custom build: based on ' + q.basedOn);
    q.lines.forEach(function (l) { o.push('- ' + l.label + ': ' + lineText(l)); });
    if (q.mode === 'package') o.push('Package price applies: ' + q.startLabel + ' ' + money(q.basePrice), savingsText(q));
    o.push('Total: ' + money(q.total));
    return o.join('\n');
  }

  return {
    hoursPrice: hoursPrice, startState: startState, backdropChoices: backdropChoices,
    overlayChoices: overlayChoices, backdropIncluded: backdropIncluded, normalize: normalize,
    missing: missing, isPackagePrice: isPackagePrice, alacarteTotal: alacarteTotal,
    alacarteEquivalent: alacarteEquivalent, optionPrice: optionPrice, quote: quote, formatMoney: money,
    summaryText: summaryText, lineText: lineText, savingsText: savingsText,
    backdropLabel: backdropLabel, overlayLabel: overlayLabel
  };
}));
