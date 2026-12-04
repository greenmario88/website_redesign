/* Candid Pixels - nav, header, reveal, booking section. No dependencies. */
(function () {
  'use strict';
  function initNav() {
    var header = document.querySelector('.site-header');
    var toggle = document.querySelector('.nav-toggle');
    var nav = document.getElementById('site-nav');
    if (!header) return;
    function onScroll() { header.classList.toggle('is-scrolled', window.scrollY > 4); }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    if (!toggle || !nav) return;
    function setOpen(open) {
      header.classList.toggle('nav-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    toggle.addEventListener('click', function () {
      setOpen(toggle.getAttribute('aria-expanded') !== 'true');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
        setOpen(false);
        toggle.focus();
      }
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) setOpen(false);
    });
    if (window.matchMedia) {
      var mq = window.matchMedia('(min-width: 900px)');
      var onChange = function (e) { if (e.matches) setOpen(false); };
      if (mq.addEventListener) mq.addEventListener('change', onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  function initReveal() {
    var els = document.querySelectorAll('[data-reveal]');
    if (!els.length) return;
    if (!('IntersectionObserver' in window)) {
      Array.prototype.forEach.call(els, function (el) { el.classList.add('is-visible'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.classList.add('is-visible');
          io.unobserve(en.target);
        }
      });
    }, { threshold: 0.15 });
    Array.prototype.forEach.call(els, function (el) { io.observe(el); });
  }

  // A bare iframe defaults to 150px tall; the real HoneyBook form is about 950px.
  var HB_MIN_FORM_HEIGHT = 400;

  function initBooking() {
    var book = document.getElementById('book');
    if (!book) return;
    function focusBook() {
      if (location.hash === '#book') book.focus({ preventScroll: true });
    }
    focusBook();
    window.addEventListener('hashchange', focusBook);
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a') : null;
      if (a && a.pathname === location.pathname && a.hash === '#book') setTimeout(focusBook, 0);
    });

    var embed = book.querySelector('[data-hb-embed]');
    var fb = book.querySelector('[data-hb-fallback]');
    if (!embed || !fb) return;
    var mo = null, ro = null;
    function check() {
      if (embed.getBoundingClientRect().height > HB_MIN_FORM_HEIGHT) {
        if (fb.contains(document.activeElement)) book.focus({ preventScroll: true });
        fb.hidden = true;
        if (mo) mo.disconnect();
        if (ro) ro.disconnect();
      }
    }
    check();
    if ('MutationObserver' in window) {
      mo = new MutationObserver(check);
      mo.observe(embed, { childList: true, subtree: true, attributes: true });
    }
    if ('ResizeObserver' in window) {
      ro = new ResizeObserver(check);
      ro.observe(embed);
    }
  }

  function init() { initNav(); initReveal(); initBooking(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
