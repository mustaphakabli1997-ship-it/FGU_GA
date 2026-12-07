/*
 * BOX PERSONNALISÉ — scripts généraux du thème
 * En-tête, menu mobile, animations d'apparition, chargement progressif des
 * modèles, nettoyage technique du panier (le thème n'utilise aucun panier).
 */
(function () {
  'use strict';

  var BP = window.BP || (window.BP = {});
  BP.themeReady = true;

  var root = document.documentElement;
  var routes = BP.routes || {};
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function jsonRoute(route, fallback) {
    return String(route || fallback).replace(/\/$/, '') + '.js';
  }

  function onIdle(fn) {
    if ('requestIdleCallback' in window) window.requestIdleCallback(fn, { timeout: 3000 });
    else window.setTimeout(fn, 600);
  }

  /* ---------- Header ---------- */

  function initHeader(scope) {
    var header = (scope || document).querySelector('[data-bp-header]');
    if (!header || header.dataset.bpReady) return;
    header.dataset.bpReady = '1';

    var bar = header.querySelector('.bp-header__inner') || header;
    var toggle = header.querySelector('[data-bp-menu-toggle]');
    var menu = header.querySelector('[data-bp-menu]');

    function setHeight() {
      root.style.setProperty('--bp-header-h', Math.round(bar.offsetHeight) + 'px');
    }
    setHeight();
    if ('ResizeObserver' in window) new ResizeObserver(setHeight).observe(bar);
    else window.addEventListener('resize', setHeight);

    var ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(function () {
        header.classList.toggle('is-scrolled', window.scrollY > 8);
        ticking = false;
      });
    }
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });

    if (!toggle || !menu) return;

    function setMenuTop() {
      var rect = header.getBoundingClientRect();
      root.style.setProperty('--bp-header-top', Math.max(0, Math.round(rect.bottom)) + 'px');
    }

    function open() {
      setMenuTop();
      header.classList.add('is-open');
      toggle.setAttribute('aria-expanded', 'true');
      toggle.setAttribute('aria-label', toggle.dataset.labelClose || toggle.getAttribute('aria-label'));
      menu.removeAttribute('inert');
      root.classList.add('bp-lock');
      var first = menu.querySelector('a, button');
      if (first) window.setTimeout(function () { first.focus({ preventScroll: true }); }, 50);
    }

    function close(returnFocus) {
      if (!header.classList.contains('is-open')) return;
      header.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', toggle.dataset.labelOpen || toggle.getAttribute('aria-label'));
      menu.setAttribute('inert', '');
      root.classList.remove('bp-lock');
      if (returnFocus) toggle.focus({ preventScroll: true });
    }

    menu.setAttribute('inert', '');
    toggle.addEventListener('click', function () {
      if (header.classList.contains('is-open')) close(true);
      else open();
    });
    menu.addEventListener('click', function (event) {
      if (event.target.closest('a')) close(false);
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') close(true);
    });
    window.matchMedia('(min-width: 990px)').addEventListener('change', function (mq) {
      if (mq.matches) close(false);
    });
  }

  /* ---------- Reveal on scroll ---------- */

  var revealObserver = null;

  function reveal(el) {
    el.classList.add('is-visible');
  }

  function initReveal(scope) {
    var targets = (scope || document).querySelectorAll('[data-bp-reveal]:not(.is-visible), [data-bp-visible]:not(.is-visible)');
    if (!targets.length) return;
    if (!root.classList.contains('bp-anim') || reduceMotion || !('IntersectionObserver' in window)) {
      Array.prototype.forEach.call(targets, reveal);
      return;
    }
    if (!revealObserver) {
      revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            reveal(entry.target);
            revealObserver.unobserve(entry.target);
          }
        });
      }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    }
    Array.prototype.forEach.call(targets, function (el) { revealObserver.observe(el); });
  }
  BP.initReveal = initReveal;

  /* ---------- Product grid: "Afficher plus de modèles" ---------- */

  function initLoadMore(scope) {
    var buttons = (scope || document).querySelectorAll('[data-bp-load-more]');
    Array.prototype.forEach.call(buttons, function (btn) {
      if (btn.dataset.bpReady) return;
      btn.dataset.bpReady = '1';
      btn.addEventListener('click', function (event) {
        var href = btn.getAttribute('href');
        var grid = document.getElementById(btn.dataset.grid);
        if (!href || !grid || !window.fetch || !window.DOMParser) return;
        event.preventDefault();
        if (btn.classList.contains('is-loading')) return;
        btn.classList.add('is-loading');
        btn.setAttribute('aria-busy', 'true');

        var url = new URL(href, window.location.origin);
        url.searchParams.set('section_id', btn.dataset.sectionId);

        fetch(url.toString(), { headers: { Accept: 'text/html' }, credentials: 'same-origin' })
          .then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return res.text();
          })
          .then(function (html) {
            var doc = new DOMParser().parseFromString(html, 'text/html');
            var incoming = doc.getElementById(btn.dataset.grid);
            var items = incoming ? Array.prototype.slice.call(incoming.children) : [];
            if (!items.length) throw new Error('empty');
            var firstNew = null;
            items.forEach(function (item, index) {
              var node = document.adoptNode(item);
              node.style.setProperty('--bp-stagger', String(index % 4));
              grid.appendChild(node);
              if (!firstNew) firstNew = node;
            });
            var next = doc.querySelector('[data-bp-load-more][data-grid="' + btn.dataset.grid + '"]');
            if (next && next.getAttribute('href')) {
              btn.setAttribute('href', next.getAttribute('href'));
            } else {
              var wrap = btn.closest('[data-bp-load-more-wrap]') || btn;
              wrap.remove();
            }
            initReveal(grid);
            if (firstNew) {
              var link = firstNew.querySelector('.bp-card__title a');
              if (link) link.focus({ preventScroll: true });
            }
          })
          .catch(function () {
            window.location.href = href;
          })
          .finally(function () {
            btn.classList.remove('is-loading');
            btn.removeAttribute('aria-busy');
          });
      });
    });
  }

  /* ---------- Redirects (pages without a role in this store: cart, collections list) ---------- */

  function initRedirects(scope) {
    if (BP.designMode) return;
    var el = (scope || document).querySelector('[data-bp-redirect]');
    if (!el) return;
    var target = el.getAttribute('data-bp-redirect');
    var delay = parseInt(el.getAttribute('data-bp-redirect-delay') || '0', 10);
    if (!target) return;
    window.setTimeout(function () { window.location.replace(target); }, isNaN(delay) ? 0 : delay);
  }

  /* ---------- Technical cart cleanup ----------
   * The reference image is uploaded through Shopify's line item property
   * upload (see bp-customizer.js). The temporary line is removed right after
   * the upload; if that removal was interrupted (closed tab, lost network),
   * it is removed here. Only lines created by the theme (property _bp_upload)
   * are touched. */

  function cleanupCart() {
    if (!BP.cartCount || BP.designMode || !window.fetch) return;
    fetch(jsonRoute(routes.cart, '/cart'), { headers: { Accept: 'application/json' }, credentials: 'same-origin' })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (cart) {
        if (!cart || !cart.items) return;
        var lines = cart.items.filter(function (item) {
          return item.properties && Object.prototype.hasOwnProperty.call(item.properties, '_bp_upload');
        });
        return lines.reduce(function (chain, line) {
          return chain.then(function () {
            return fetch(jsonRoute(routes.cartChange, '/cart/change'), {
              method: 'POST',
              headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
              credentials: 'same-origin',
              body: JSON.stringify({ id: line.key, quantity: 0 })
            }).catch(function () {});
          });
        }, Promise.resolve());
      })
      .catch(function () {});
  }

  /* ---------- Init ---------- */

  function init(scope) {
    initHeader(scope);
    initReveal(scope);
    initLoadMore(scope);
    initRedirects(scope);
  }

  init(document);
  onIdle(cleanupCart);

  document.addEventListener('shopify:section:load', function (event) {
    init(event.target);
  });
  document.addEventListener('shopify:section:select', function (event) {
    Array.prototype.forEach.call(event.target.querySelectorAll('[data-bp-reveal], [data-bp-visible]'), reveal);
  });
})();
