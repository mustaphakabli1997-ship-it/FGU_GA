/*
 * BOX PERSONNALISÉ — personnalisation des modèles
 *
 * 1. Envoi RÉEL de l'image de référence vers Shopify :
 *    le fichier est transmis comme propriété de ligne de commande (fonction
 *    native de Shopify « line item property file upload ») via /cart/add.js.
 *    Shopify enregistre le fichier sur son CDN et renvoie son adresse ; la
 *    ligne technique créée pour l'envoi est supprimée aussitôt (/cart/change.js).
 *    Aucun panier n'est affiché ni utilisé pour commander.
 * 2. L'adresse de l'image et les instructions sont jointes au formulaire
 *    produit (properties[Image de référence], properties[Instructions]) que
 *    Codleform (WEBI LeadForm) intercepte. Canaux complémentaires réglables :
 *    paramètre bp_design dans l'adresse de la page, pré-remplissage d'un champ
 *    du formulaire Codleform.
 * 3. La commande se fait exclusivement avec Codleform : ce script n'envoie
 *    jamais de commande lui-même, il n'ouvre jamais de panier ni de checkout.
 */
(function () {
  'use strict';

  var BP = window.BP || (window.BP = {});
  var CFG = Object.assign({
    days: 10,
    uploadRequired: true,
    maxMb: 15,
    notesMax: 600,
    autoClick: true,
    triggerSelector: '[data-bp-order-button]',
    designInUrl: true,
    noteSelector: '',
    propImage: 'Image de référence',
    propNotes: 'Instructions'
  }, BP.custom || {});
  var STR = BP.strings || {};
  var ROUTES = BP.routes || {};

  var UPLOAD_PROP = '_bp_upload';
  var STORE_PREFIX = 'bp:custom:';
  var STORE_TTL = 12 * 60 * 60 * 1000;
  var ACCEPT_TYPES = ['image/jpeg', 'image/jpg', 'image/pjpeg', 'image/png', 'image/webp'];
  var ACCEPT_EXT = /\.(jpe?g|png|webp)$/i;
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var uid = 0;

  /* ---------- Helpers ---------- */

  function fmt(template, vars) {
    /* Placeholders: [[key]] (passed from Liquid) or {{ key }}. */
    return String(template == null ? '' : template).replace(/\[\[(\w+)\]\]|\{\{\s*(\w+)\s*\}\}/g, function (match, k1, k2) {
      var key = k1 || k2;
      return vars && vars[key] != null ? String(vars[key]) : match;
    });
  }

  function jsonRoute(route, fallback) {
    return String(route || fallback).replace(/\/$/, '') + '.js';
  }

  function wait(ms) {
    return new Promise(function (resolve) { window.setTimeout(resolve, ms); });
  }

  function mb(bytes) {
    var value = bytes / 1048576;
    return (value >= 10 ? value.toFixed(0) : value.toFixed(1)).replace('.', ',');
  }

  function scrollBehavior() {
    return reduceMotion ? 'auto' : 'smooth';
  }

  function normalizeUrl(value) {
    if (!value || typeof value !== 'string') return '';
    var url = value.trim();
    if (url.indexOf('//') === 0) url = 'https:' + url;
    return url;
  }

  /* Only accept image addresses stored by Shopify for this shop. */
  function isDesignUrl(value) {
    if (!value) return false;
    try {
      var url = new URL(value);
      if (url.protocol !== 'https:') return false;
      var hostOk = url.hostname === 'cdn.shopify.com' || url.hostname === window.location.hostname;
      var pathOk = url.pathname.indexOf('/s/files/') !== -1 || url.pathname.indexOf('/cdn/shop/') !== -1;
      return hostOk && pathOk;
    } catch (e) {
      return false;
    }
  }

  function sizedUrl(value, width) {
    try {
      var url = new URL(value);
      url.searchParams.set('width', String(width));
      return url.toString();
    } catch (e) {
      return value;
    }
  }

  function fileNameFromUrl(value) {
    try {
      var name = new URL(value).pathname.split('/').pop() || '';
      return decodeURIComponent(name);
    } catch (e) {
      return '';
    }
  }

  function loadImage(src, timeout) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      var done = false;
      var timer = window.setTimeout(function () {
        if (done) return;
        done = true;
        reject(new Error('timeout'));
      }, timeout || 10000);
      img.onload = function () {
        if (done) return;
        done = true;
        window.clearTimeout(timer);
        resolve(src);
      };
      img.onerror = function () {
        if (done) return;
        done = true;
        window.clearTimeout(timer);
        reject(new Error('error'));
      };
      img.decoding = 'async';
      img.src = src;
    });
  }

  /* Confirms the stored file is served by Shopify's CDN. Never rejects. */
  function verifyRemote(url) {
    var candidates = [sizedUrl(url, 480), url];
    function round(n) {
      return loadImage(candidates[0], 9000)
        .catch(function () { return loadImage(candidates[1], 9000); })
        .catch(function () {
          if (n >= 1) return null;
          return wait(1200).then(function () { return round(n + 1); });
        });
    }
    return round(0);
  }

  function setNativeValue(field, value) {
    var proto = field instanceof window.HTMLTextAreaElement ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
    var descriptor = Object.getOwnPropertyDescriptor(proto, 'value');
    if (descriptor && descriptor.set) descriptor.set.call(field, value);
    else field.value = value;
    field.dispatchEvent(new Event('input', { bubbles: true }));
    field.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function safeQuery(selector, scope) {
    if (!selector) return null;
    try {
      return (scope || document).querySelector(selector);
    } catch (e) {
      return null;
    }
  }

  function replaceUrl(url) {
    try {
      window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
    } catch (e) { /* ignore */ }
  }

  /* ---------- Local memory (per product, 12 h) ---------- */

  var Store = {
    get: function (handle) {
      if (!handle) return null;
      try {
        var raw = window.localStorage.getItem(STORE_PREFIX + handle);
        if (!raw) return null;
        var data = JSON.parse(raw);
        if (!data || Date.now() - (data.t || 0) > STORE_TTL) {
          window.localStorage.removeItem(STORE_PREFIX + handle);
          return null;
        }
        return data;
      } catch (e) {
        return null;
      }
    },
    set: function (handle, data) {
      if (!handle) return;
      try {
        window.localStorage.setItem(STORE_PREFIX + handle, JSON.stringify(Object.assign({}, data, { t: Date.now() })));
      } catch (e) { /* storage full or disabled */ }
    },
    remove: function (handle) {
      if (!handle) return;
      try {
        window.localStorage.removeItem(STORE_PREFIX + handle);
      } catch (e) { /* ignore */ }
    },
    purge: function () {
      try {
        for (var i = window.localStorage.length - 1; i >= 0; i--) {
          var key = window.localStorage.key(i);
          if (key && key.indexOf(STORE_PREFIX) === 0) Store.get(key.slice(STORE_PREFIX.length));
        }
      } catch (e) { /* ignore */ }
    }
  };

  /* ---------- Product data ---------- */

  var productCache = new WeakMap();

  function readProduct(container) {
    if (!container) return null;
    var script = container.matches && container.matches('script[data-bp-product-json]')
      ? container
      : container.querySelector('script[data-bp-product-json]');
    if (!script) return null;
    if (productCache.has(script)) return productCache.get(script);
    try {
      var data = JSON.parse(script.textContent);
      productCache.set(script, data);
      return data;
    } catch (e) {
      return null;
    }
  }

  function findVariant(product, id) {
    if (!product || !product.variants) return null;
    var target = Number(id);
    for (var i = 0; i < product.variants.length; i++) {
      if (product.variants[i].id === target) return product.variants[i];
    }
    return null;
  }

  function firstAvailableVariant(product) {
    if (!product || !product.variants) return null;
    for (var i = 0; i < product.variants.length; i++) {
      if (product.variants[i].available) return product.variants[i];
    }
    return null;
  }

  function variantFromOptions(product, values) {
    if (!product || !product.variants) return null;
    for (var i = 0; i < product.variants.length; i++) {
      var variant = product.variants[i];
      var match = true;
      for (var j = 0; j < values.length; j++) {
        if (variant.options[j] !== values[j]) { match = false; break; }
      }
      if (match) return variant;
    }
    return null;
  }

  function optionValues(product, index) {
    var seen = [];
    product.variants.forEach(function (variant) {
      var value = variant.options[index];
      if (value != null && seen.indexOf(value) === -1) seen.push(value);
    });
    return seen;
  }

  function valueAvailable(product, index, value, selected) {
    return product.variants.some(function (variant) {
      if (!variant.available || variant.options[index] !== value) return false;
      for (var j = 0; j < selected.length; j++) {
        if (j !== index && selected[j] != null && variant.options[j] !== selected[j]) return false;
      }
      return true;
    });
  }

  function buildOrderUrl(product, variantId, designUrl) {
    var url = new URL(product.url, window.location.origin);
    url.searchParams.set('variant', String(variantId));
    url.searchParams.set('bp_order', '1');
    if (CFG.designInUrl && designUrl) url.searchParams.set('bp_design', designUrl);
    else url.searchParams.delete('bp_design');
    url.hash = 'bp-order';
    return url.pathname + url.search + url.hash;
  }

  /* ---------- Upload (Shopify line item property file upload) ---------- */

  function UploadError(code) {
    this.code = code;
  }

  function uploadMessage(error) {
    switch (error && error.code) {
      case 'network': return STR.errorNetwork;
      case 'too_large': return STR.errorTooLarge;
      case 'unavailable': return STR.errorUnavailable;
      default: return STR.errorServer;
    }
  }

  function removeCartLine(key) {
    if (!key || !window.fetch) return Promise.resolve();
    function attempt() {
      return window.fetch(jsonRoute(ROUTES.cartChange, '/cart/change'), {
        method: 'POST',
        credentials: 'same-origin',
        keepalive: true,
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ id: key, quantity: 0 })
      }).then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
      });
    }
    return attempt().catch(function () {
      return wait(1500).then(attempt).catch(function () { /* removed later by bp-theme.js */ });
    });
  }

  function sendUpload(file, variantId, onProgress) {
    var xhr = new XMLHttpRequest();
    var promise = new Promise(function (resolve, reject) {
      var data = new FormData();
      data.append('id', String(variantId));
      data.append('quantity', '1');
      data.append('properties[' + UPLOAD_PROP + ']', file, file.name || 'design.jpg');

      xhr.open('POST', jsonRoute(ROUTES.cartAdd, '/cart/add'), true);
      xhr.setRequestHeader('Accept', 'application/json');
      xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
      xhr.timeout = 180000;

      xhr.upload.onprogress = function (event) {
        if (event.lengthComputable && onProgress) {
          onProgress(Math.min(99, Math.round((event.loaded / event.total) * 100)));
        }
      };
      xhr.onload = function () {
        var body = null;
        try { body = JSON.parse(xhr.responseText); } catch (e) { body = null; }
        if (xhr.status >= 200 && xhr.status < 300 && body) {
          var item = body.items ? body.items[0] : body;
          var url = normalizeUrl(item && item.properties ? item.properties[UPLOAD_PROP] : '');
          removeCartLine(item && item.key);
          if (url && /^https:\/\//.test(url)) resolve({ url: url });
          else reject(new UploadError('server'));
          return;
        }
        if (xhr.status === 413) return reject(new UploadError('too_large'));
        if (xhr.status === 422) {
          var text = body ? String(body.description || body.message || '') : '';
          return reject(new UploadError(/stock|sold|épuis|disponible|unavailable/i.test(text) ? 'unavailable' : 'server'));
        }
        if (xhr.status === 0) return reject(new UploadError('network'));
        reject(new UploadError('server'));
      };
      xhr.onerror = function () { reject(new UploadError('network')); };
      xhr.ontimeout = function () { reject(new UploadError('network')); };
      xhr.onabort = function () { reject(new UploadError('abort')); };
      xhr.send(data);
    });
    return {
      promise: promise,
      abort: function () { try { xhr.abort(); } catch (e) { /* ignore */ } }
    };
  }

  /* ---------- Customizer: upload zone + instructions ---------- */

  function Customizer(root, options) {
    this.root = root;
    this.options = options || {};
    this.context = root.getAttribute('data-context') || 'page';
    this.upload = root.querySelector('[data-bp-upload]');
    this.zone = root.querySelector('[data-bp-dropzone]');
    this.input = root.querySelector('[data-bp-file]');
    this.empty = root.querySelector('[data-bp-empty]');
    this.preview = root.querySelector('[data-bp-preview]');
    this.img = root.querySelector('[data-bp-preview-img]');
    this.progress = root.querySelector('[data-bp-progress]');
    this.status = root.querySelector('[data-bp-status]');
    this.fileLabel = root.querySelector('[data-bp-file-name]');
    this.btnReplace = root.querySelector('[data-bp-replace]');
    this.btnRemove = root.querySelector('[data-bp-remove]');
    this.btnRetry = root.querySelector('[data-bp-retry]');
    this.errorBox = root.querySelector('[data-bp-error]');
    this.errorText = root.querySelector('[data-bp-error-text]');
    this.notes = root.querySelector('[data-bp-notes]');
    this.notesCount = root.querySelector('[data-bp-notes-count]');
    this.propImage = root.querySelector('[data-bp-prop-image]');
    this.confirm = root.querySelector('[data-bp-confirm]');
    this.notesName = this.notes ? this.notes.getAttribute('name') : null;
    this.notesMax = this.notes ? parseInt(this.notes.getAttribute('maxlength'), 10) || CFG.notesMax : CFG.notesMax;

    this.live = document.createElement('p');
    this.live.className = 'bp-visually-hidden';
    this.live.setAttribute('role', 'status');
    this.live.setAttribute('aria-live', 'polite');
    root.appendChild(this.live);

    this.state = 'empty';
    this.url = '';
    this.name = '';
    this.size = 0;
    this.localUrl = '';
    this.lastFile = null;
    this.product = null;
    this.variantId = null;
    this.required = root.getAttribute('data-required') === 'true';
    this.request = null;
    this.token = 0;
    this.settled = Promise.resolve();

    root.bpCustomizer = this;
    this.bind();
    this.updateCount();
  }

  Customizer.prototype.bind = function () {
    var self = this;
    if (this.input) {
      this.input.addEventListener('change', function () {
        var file = self.input.files && self.input.files[0];
        if (file) self.handleFile(file);
        self.input.value = '';
      });
    }
    if (this.btnReplace) this.btnReplace.addEventListener('click', function () { self.input && self.input.click(); });
    if (this.btnRemove) this.btnRemove.addEventListener('click', function () { self.remove(true); });
    if (this.btnRetry) this.btnRetry.addEventListener('click', function () { if (self.lastFile) self.handleFile(self.lastFile); });

    if (this.zone) {
      var hasFiles = function (event) {
        var types = event.dataTransfer && event.dataTransfer.types;
        return !!types && Array.prototype.indexOf.call(types, 'Files') !== -1;
      };
      ['dragenter', 'dragover'].forEach(function (type) {
        self.zone.addEventListener(type, function (event) {
          if (!hasFiles(event)) return;
          event.preventDefault();
          self.zone.classList.add('is-dragover');
        });
      });
      self.zone.addEventListener('dragleave', function (event) {
        if (event.relatedTarget && self.zone.contains(event.relatedTarget)) return;
        self.zone.classList.remove('is-dragover');
      });
      self.zone.addEventListener('drop', function (event) {
        self.zone.classList.remove('is-dragover');
        if (!hasFiles(event)) return;
        event.preventDefault();
        var file = event.dataTransfer.files && event.dataTransfer.files[0];
        if (file) self.handleFile(file);
      });
    }

    if (this.notes) {
      this.notes.addEventListener('input', function () {
        self.updateCount();
        self.persist();
        self.emit();
      });
    }
  };

  Customizer.prototype.notesValue = function () {
    return this.notes ? this.notes.value.trim() : '';
  };

  Customizer.prototype.updateCount = function () {
    if (!this.notes) return;
    var length = this.notes.value.length;
    if (this.notesCount) {
      this.notesCount.textContent = fmt(STR.notesCount || '{{ count }} / {{ max }}', { count: length, max: this.notesMax });
      this.notesCount.classList.toggle('is-near', length > this.notesMax * 0.9);
    }
    /* Page context: only send the "Instructions" property when it has content. */
    if (this.notesName) {
      if (this.notesValue()) this.notes.setAttribute('name', this.notesName);
      else this.notes.removeAttribute('name');
    }
  };

  Customizer.prototype.setProduct = function (product, variantId) {
    if (this.product && product && this.product.handle === product.handle) {
      if (variantId) this.variantId = variantId;
      return;
    }
    this.cancel();
    this.product = product || null;
    this.variantId = variantId || (product && product.selected) || null;
    this.required = product ? product.required !== false && CFG.uploadRequired : CFG.uploadRequired;
    this.root.setAttribute('data-required', String(this.required));
    this.root.classList.toggle('is-optional', !this.required);
    if (product) this.root.setAttribute('data-handle', product.handle);
    this.clearData();
    if (this.notes) this.notes.value = '';
    this.setState('empty');
    this.hideError();
    this.restore();
  };

  Customizer.prototype.setVariant = function (variantId) {
    this.variantId = variantId || null;
    if (this.url || this.notesValue()) this.persist();
  };

  /* A variant that Shopify accepts in /cart/add.js (only used to carry the file). */
  Customizer.prototype.uploadVariantId = function () {
    var current = findVariant(this.product, this.variantId);
    if (current && current.available) return current.id;
    var fallback = firstAvailableVariant(this.product);
    return fallback ? fallback.id : null;
  };

  Customizer.prototype.restore = function (silent) {
    var self = this;
    if (!this.product) {
      this.settled = Promise.resolve();
      return this.settled;
    }
    var saved = Store.get(this.product.handle);
    var url = saved && isDesignUrl(saved.u) ? saved.u : '';
    if (!url && this.context === 'page') {
      var fromUrl = new URLSearchParams(window.location.search).get('bp_design');
      if (fromUrl && isDesignUrl(fromUrl)) url = fromUrl;
    }
    if (this.notes && saved && saved.n && !this.notes.value) {
      this.notes.value = String(saved.n).slice(0, this.notesMax);
      this.updateCount();
    }
    if (!url) {
      this.settled = Promise.resolve();
      return this.settled;
    }

    var token = ++this.token;
    this.url = '';
    this.name = (saved && saved.u === url && saved.i) || fileNameFromUrl(url);
    this.size = (saved && saved.u === url && saved.s) || 0;
    this.img.src = sizedUrl(url, 600);
    this.setProgress(100);
    this.setState('uploading', STR.verifying);

    this.settled = verifyRemote(url).then(function (src) {
      if (token !== self.token) return;
      if (src) {
        self.url = url;
        self.img.src = src;
        self.setState('ready', STR.uploaded);
        self.persist();
      } else {
        self.clearData();
        self.setState('empty');
        if (!silent) self.showError(STR.errorRestore);
        self.persist();
      }
      self.sync();
      self.emit();
    });
    return this.settled;
  };

  Customizer.prototype.validateFile = function (file) {
    var type = (file.type || '').toLowerCase();
    var typeOk = ACCEPT_TYPES.indexOf(type) !== -1 ||
      ((type === '' || type === 'application/octet-stream') && ACCEPT_EXT.test(file.name || ''));
    if (!typeOk) return STR.errorType;
    var max = (CFG.maxMb || 15) * 1048576;
    if (file.size > max) return fmt(STR.errorSize, { size: mb(file.size), max: CFG.maxMb });
    if (file.size === 0) return STR.errorType;
    return null;
  };

  Customizer.prototype.handleFile = function (file) {
    var self = this;
    this.hideError();
    var invalid = this.validateFile(file);
    if (invalid) {
      this.showError(invalid);
      return;
    }
    var variantId = this.uploadVariantId();
    if (!this.product || !variantId) {
      this.showError(STR.errorUnavailable);
      return;
    }

    this.cancel();
    var token = ++this.token;
    this.lastFile = file;
    if (this.localUrl) URL.revokeObjectURL(this.localUrl);
    this.localUrl = URL.createObjectURL(file);
    this.url = '';
    this.name = file.name || '';
    this.size = file.size || 0;
    this.img.src = this.localUrl;
    this.setProgress(0);
    this.setState('uploading', fmt(STR.uploading, { percent: 0 }));
    this.sync();
    this.emit();

    this.request = sendUpload(file, variantId, function (percent) {
      if (token !== self.token) return;
      self.setProgress(percent);
      self.setStatus(fmt(STR.uploading, { percent: percent }));
    });

    this.settled = this.request.promise
      .then(function (result) {
        if (token !== self.token) return null;
        self.setProgress(100);
        self.setStatus(STR.verifying);
        return verifyRemote(result.url).then(function (src) {
          return { url: result.url, src: src };
        });
      })
      .then(function (result) {
        if (!result || token !== self.token) return;
        self.request = null;
        self.url = result.url;
        if (result.src) self.img.src = result.src;
        self.setState('ready', STR.uploaded);
        self.persist();
        self.sync();
        self.emit();
      })
      .catch(function (error) {
        if (token !== self.token) return;
        self.request = null;
        if (error && error.code === 'abort') return;
        var message = uploadMessage(error);
        self.url = '';
        self.setState('error', message);
        self.showError(message);
        self.sync();
        self.emit();
      });
  };

  Customizer.prototype.cancel = function () {
    this.token++;
    if (this.request) {
      this.request.abort();
      this.request = null;
    }
  };

  Customizer.prototype.clearData = function () {
    if (this.localUrl) URL.revokeObjectURL(this.localUrl);
    this.localUrl = '';
    this.url = '';
    this.name = '';
    this.size = 0;
    this.lastFile = null;
    if (this.img) this.img.removeAttribute('src');
  };

  Customizer.prototype.remove = function (announce) {
    this.cancel();
    this.clearData();
    this.setState('empty');
    this.hideError();
    this.persist();
    this.sync();
    this.emit();
    if (announce) {
      this.live.textContent = STR.removed || '';
      if (this.input) this.input.focus({ preventScroll: true });
    }
  };

  Customizer.prototype.setProgress = function (percent) {
    if (this.progress) this.progress.style.setProperty('--p', String(percent));
  };

  Customizer.prototype.setStatus = function (text) {
    if (this.status) this.status.textContent = text || '';
  };

  Customizer.prototype.setState = function (state, statusText) {
    this.state = state;
    if (this.upload) this.upload.setAttribute('data-state', state);
    var hasPreview = state !== 'empty';
    if (this.preview) this.preview.hidden = !hasPreview;
    if (this.empty) this.empty.hidden = hasPreview;
    if (this.btnRetry) this.btnRetry.hidden = !(state === 'error' && this.lastFile);
    if (this.fileLabel) {
      var label = this.name || '';
      if (label && this.size) label += ' · ' + mb(this.size) + ' Mo';
      this.fileLabel.textContent = label;
    }
    if (statusText != null) this.setStatus(statusText);
    else if (state === 'empty') this.setStatus('');
    if (this.confirm) this.confirm.hidden = state !== 'ready';
    this.root.classList.toggle('is-ready', state === 'ready');
    this.root.classList.toggle('is-busy', state === 'uploading');
    if (state === 'ready' || state === 'uploading') this.upload.classList.remove('is-invalid');
  };

  Customizer.prototype.showError = function (message) {
    if (!this.errorBox) return;
    if (this.errorText) this.errorText.textContent = message || '';
    this.errorBox.hidden = !message;
  };

  Customizer.prototype.hideError = function () {
    if (this.errorBox) this.errorBox.hidden = true;
    if (this.upload) this.upload.classList.remove('is-invalid');
  };

  Customizer.prototype.isReady = function () {
    return this.state === 'ready' && !!this.url;
  };

  Customizer.prototype.isBusy = function () {
    return this.state === 'uploading';
  };

  /* Message to show when the order cannot continue yet, otherwise null. */
  Customizer.prototype.validateForOrder = function () {
    if (this.isBusy()) return STR.errorBusy;
    if (this.required && !this.isReady()) return STR.errorRequired;
    return null;
  };

  Customizer.prototype.flagInvalid = function (message) {
    var upload = this.upload;
    this.showError(message);
    if (upload) {
      upload.classList.remove('is-invalid');
      void upload.offsetWidth;
      upload.classList.add('is-invalid');
      upload.scrollIntoView({ block: 'center', behavior: scrollBehavior() });
    }
    if (this.input && this.state === 'empty') this.input.focus({ preventScroll: true });
  };

  Customizer.prototype.persist = function () {
    if (!this.product) return;
    var notes = this.notes ? this.notes.value : '';
    if (!this.url && !notes.trim()) {
      Store.remove(this.product.handle);
      return;
    }
    Store.set(this.product.handle, {
      v: this.variantId,
      u: this.isReady() ? this.url : '',
      n: notes,
      i: this.name,
      s: this.size
    });
  };

  /* Writes the values in the product form (product page only). */
  Customizer.prototype.sync = function () {
    if (!this.propImage) return;
    if (this.isReady()) {
      this.propImage.value = this.url;
      this.propImage.disabled = false;
    } else {
      this.propImage.value = '';
      this.propImage.disabled = true;
    }
  };

  Customizer.prototype.emit = function () {
    var detail = {
      handle: this.product ? this.product.handle : null,
      state: this.state,
      url: this.isReady() ? this.url : '',
      notes: this.notesValue(),
      ready: this.isReady(),
      required: this.required
    };
    this.root.dispatchEvent(new CustomEvent('bp:customizer-change', { bubbles: true, detail: detail }));
    if (typeof this.options.onChange === 'function') this.options.onChange(detail);
  };

  /* ---------- Product panel (customization window + atelier section) ---------- */

  function ProductPanel(root) {
    var self = this;
    this.root = root;
    this.uid = 'bp' + (++uid);
    this.title = root.querySelector('[data-bp-panel-title]');
    this.desc = root.querySelector('[data-bp-panel-desc]');
    this.priceWrap = root.querySelector('[data-bp-price]');
    this.price = root.querySelector('[data-bp-price-current]');
    this.compare = root.querySelector('[data-bp-price-compare]');
    this.stage = root.querySelector('[data-bp-stage]');
    this.stageImg = root.querySelector('[data-bp-stage-img]');
    this.thumbs = root.querySelector('[data-bp-thumbs]');
    this.optionsEl = root.querySelector('[data-bp-options]');
    this.continueBtn = root.querySelector('[data-bp-continue]');
    this.continueLabel = root.querySelector('[data-bp-continue-label]');
    this.error = root.querySelector('[data-bp-panel-error]');
    this.link = root.querySelector('[data-bp-panel-link]');
    this.defaultLabel = this.continueLabel ? this.continueLabel.textContent : '';
    this.product = null;
    this.variant = null;
    this.selected = [];

    this.customizer = new Customizer(root.querySelector('[data-bp-customizer]'), {
      onChange: function () { self.hideError(); }
    });

    if (this.optionsEl) {
      this.optionsEl.addEventListener('change', function (event) {
        if (!event.target.matches('input[type="radio"]')) return;
        var index = parseInt(event.target.getAttribute('data-index'), 10);
        self.selected[index] = event.target.value;
        self.applyVariant(variantFromOptions(self.product, self.selected), true);
      });
    }
    if (this.thumbs) {
      this.thumbs.addEventListener('click', function (event) {
        var button = event.target.closest('[data-index]');
        if (button) self.showImage(parseInt(button.getAttribute('data-index'), 10));
      });
    }
    if (this.continueBtn) {
      this.continueBtn.addEventListener('click', function () { self.proceed(); });
    }
  }

  ProductPanel.prototype.setProduct = function (product) {
    this.product = product;
    var variant = findVariant(product, product.selected) || firstAvailableVariant(product) || product.variants[0] || null;
    this.selected = variant ? variant.options.slice() : [];
    if (this.title) this.title.textContent = product.title;
    if (this.desc) {
      this.desc.textContent = product.desc || '';
      this.desc.hidden = !product.desc;
    }
    if (this.link) this.link.setAttribute('href', product.url);
    this.renderImages();
    this.renderOptions();
    this.customizer.setProduct(product, variant && variant.id);
    this.applyVariant(variant, false);
    this.resetContinue();
    this.hideError();
  };

  ProductPanel.prototype.renderImages = function () {
    var self = this;
    var images = (this.product && this.product.images) || [];
    if (this.stage) this.stage.classList.toggle('is-empty', !images.length);
    if (this.stageImg) {
      this.stageImg.hidden = !images.length;
      if (!images.length) this.stageImg.removeAttribute('src');
    }
    if (this.thumbs) {
      this.thumbs.textContent = '';
      if (images.length > 1) {
        images.forEach(function (image, index) {
          var button = document.createElement('button');
          button.type = 'button';
          button.className = 'bp-thumb';
          button.setAttribute('data-index', String(index));
          button.setAttribute('aria-label', fmt(STR.imageN, { number: index + 1 }));
          var img = document.createElement('img');
          img.src = image.thumb;
          img.alt = '';
          img.loading = 'lazy';
          img.width = 120;
          img.height = 120;
          button.appendChild(img);
          self.thumbs.appendChild(button);
        });
      }
    }
    this.imageIndex = -1;
    if (images.length) this.showImage(0);
  };

  ProductPanel.prototype.showImage = function (index) {
    var images = (this.product && this.product.images) || [];
    var image = images[index];
    if (!image || !this.stageImg || index === this.imageIndex) return;
    this.imageIndex = index;
    this.stageImg.classList.remove('is-swapping');
    void this.stageImg.offsetWidth;
    this.stageImg.classList.add('is-swapping');
    this.stageImg.src = image.src;
    this.stageImg.alt = image.alt || this.product.title;
    if (this.thumbs) {
      Array.prototype.forEach.call(this.thumbs.children, function (button, i) {
        button.classList.toggle('is-active', i === index);
        button.setAttribute('aria-current', i === index ? 'true' : 'false');
      });
    }
  };

  ProductPanel.prototype.renderOptions = function () {
    var self = this;
    if (!this.optionsEl) return;
    this.optionsEl.textContent = '';
    var product = this.product;
    if (!product || product.single || !product.options || !product.options.length) return;
    product.options.forEach(function (name, index) {
      var fieldset = document.createElement('fieldset');
      fieldset.className = 'bp-option';
      var legend = document.createElement('legend');
      legend.className = 'bp-option__legend';
      legend.textContent = fmt(STR.optionsLegend, { option: String(name).toLowerCase() });
      fieldset.appendChild(legend);
      var values = document.createElement('div');
      values.className = 'bp-option__values';
      optionValues(product, index).forEach(function (value) {
        var label = document.createElement('label');
        label.className = 'bp-chip';
        var input = document.createElement('input');
        input.type = 'radio';
        input.name = self.uid + '-option-' + index;
        input.value = value;
        input.setAttribute('data-index', String(index));
        var span = document.createElement('span');
        span.textContent = value;
        label.appendChild(input);
        label.appendChild(span);
        values.appendChild(label);
      });
      fieldset.appendChild(values);
      self.optionsEl.appendChild(fieldset);
    });
  };

  ProductPanel.prototype.applyVariant = function (variant, fromUser) {
    var self = this;
    var product = this.product;
    this.variant = variant || null;

    if (this.optionsEl && product) {
      Array.prototype.forEach.call(this.optionsEl.querySelectorAll('input[type="radio"]'), function (input) {
        var index = parseInt(input.getAttribute('data-index'), 10);
        if (!fromUser) input.checked = self.selected[index] === input.value;
        input.closest('.bp-chip').classList.toggle('is-unavailable', !valueAvailable(product, index, input.value, self.selected));
      });
    }

    if (this.price) this.price.textContent = variant ? variant.price : '';
    if (this.compare) {
      this.compare.textContent = variant && variant.compare ? variant.compare : '';
      this.compare.hidden = !(variant && variant.compare);
    }
    if (this.priceWrap) this.priceWrap.classList.toggle('is-sale', !!(variant && variant.compare));

    if (variant && variant.media && product) {
      for (var i = 0; i < product.images.length; i++) {
        if (product.images[i].id === variant.media) { this.showImage(i); break; }
      }
    }

    this.customizer.setVariant(variant && variant.id);
    this.resetContinue();
    if (fromUser) this.hideError();
  };

  ProductPanel.prototype.resetContinue = function () {
    if (!this.continueBtn) return;
    var product = this.product;
    var variant = this.variant;
    var label = this.defaultLabel;
    var disabled = false;
    if (!product || !product.available) { label = STR.soldOut; disabled = true; }
    else if (!variant) { label = STR.variantUnavailable; disabled = true; }
    else if (!variant.available) { label = STR.soldOut; disabled = true; }
    this.continueBtn.classList.remove('is-loading');
    this.continueBtn.disabled = disabled;
    if (this.continueLabel) this.continueLabel.textContent = label;
  };

  ProductPanel.prototype.showError = function (message) {
    if (!this.error) return;
    this.error.textContent = message || '';
    this.error.hidden = !message;
  };

  ProductPanel.prototype.hideError = function () {
    if (this.error) this.error.hidden = true;
  };

  ProductPanel.prototype.proceed = function () {
    var product = this.product;
    if (!product) return;
    if (!this.variant) return this.showError(STR.variantUnavailable);
    if (!this.variant.available) return this.showError(STR.soldOut);
    var problem = this.customizer.validateForOrder();
    if (problem) {
      this.showError(problem);
      this.customizer.flagInvalid(problem);
      return;
    }
    this.hideError();
    this.customizer.persist();
    var target = buildOrderUrl(product, this.variant.id, this.customizer.isReady() ? this.customizer.url : '');
    this.continueBtn.classList.add('is-loading');
    if (this.continueLabel) this.continueLabel.textContent = STR.opening || this.defaultLabel;
    window.location.assign(target);
  };

  /* ---------- Customization window (dialog) ---------- */

  function Modal(dialog) {
    var self = this;
    this.dialog = dialog;
    this.panel = new ProductPanel(dialog);
    this.scrollEl = dialog.querySelector('.bp-modal__scroll');
    this.gridEl = dialog.querySelector('.bp-modal__grid');
    this.opener = null;
    this.pushed = false;
    this.closing = false;
    dialog.bpModal = this;

    dialog.addEventListener('cancel', function (event) {
      event.preventDefault();
      self.close();
    });
    dialog.addEventListener('click', function (event) {
      if (event.target === dialog) self.close();
    });
    Array.prototype.forEach.call(dialog.querySelectorAll('[data-bp-modal-close]'), function (button) {
      button.addEventListener('click', function () { self.close(); });
    });
    window.addEventListener('popstate', function () {
      if (self.dialog.open) self.close(true);
      else self.pushed = false;
    });
  }

  Modal.prototype.open = function (product, opener) {
    this.panel.setProduct(product);
    this.opener = opener || document.activeElement;
    if (this.scrollEl) this.scrollEl.scrollTop = 0;
    if (this.gridEl) this.gridEl.scrollTop = 0;
    if (!this.dialog.open) {
      if (typeof this.dialog.showModal === 'function') this.dialog.showModal();
      else this.dialog.setAttribute('open', '');
      document.documentElement.classList.add('bp-lock');
      var hash = '#modele-' + product.handle;
      if (window.location.hash !== hash) {
        try {
          window.history.pushState({ bpModal: product.handle }, '', hash);
          this.pushed = true;
        } catch (e) {
          this.pushed = false;
        }
      }
    }
    var close = this.dialog.querySelector('[data-bp-modal-close]');
    if (close) close.focus({ preventScroll: true });
  };

  Modal.prototype.close = function (fromHistory) {
    var self = this;
    if (!this.dialog.open || this.closing) {
      if (fromHistory) this.pushed = false;
      return;
    }
    this.closing = true;
    this.panel.customizer.persist();

    function finish() {
      self.dialog.classList.remove('is-closing');
      if (typeof self.dialog.close === 'function') self.dialog.close();
      else self.dialog.removeAttribute('open');
      document.documentElement.classList.remove('bp-lock');
      self.closing = false;
      if (self.opener && document.contains(self.opener)) self.opener.focus({ preventScroll: true });
      document.dispatchEvent(new CustomEvent('bp:store-change', { detail: { handle: self.panel.product && self.panel.product.handle } }));
    }

    if (fromHistory) {
      this.pushed = false;
    } else if (this.pushed) {
      this.pushed = false;
      window.history.back();
    } else if (window.location.hash.indexOf('#modele-') === 0) {
      replaceUrl(new URL(window.location.pathname + window.location.search, window.location.origin));
    }

    if (reduceMotion || !document.documentElement.classList.contains('bp-anim')) finish();
    else {
      this.dialog.classList.add('is-closing');
      window.setTimeout(finish, 240);
    }
  };

  function modalFor(dialog) {
    return dialog.bpModal || new Modal(dialog);
  }

  function openFromCard(card, opener) {
    var product = readProduct(card);
    if (!product) return false;
    var section = card.closest('.shopify-section') || document;
    var dialog = section.querySelector('[data-bp-modal]') || document.querySelector('[data-bp-modal]');
    if (!dialog) return false;
    modalFor(dialog).open(product, opener);
    return true;
  }

  document.addEventListener('click', function (event) {
    var trigger = event.target.closest && event.target.closest('[data-bp-open]');
    if (!trigger || event.defaultPrevented || document.body.hasAttribute('data-bp-direct')) return;
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    var card = trigger.closest('[data-bp-card]');
    if (!card) return;
    if (openFromCard(card, trigger)) event.preventDefault();
  });

  /* ---------- Atelier: inline customization with model chooser ---------- */

  function Atelier(root) {
    var self = this;
    this.root = root;
    this.panel = new ProductPanel(root);
    root.bpAtelier = this;
    root.addEventListener('change', function (event) {
      if (event.target.matches('[data-bp-choice-input]')) self.select(event.target.closest('[data-bp-choice]'));
    });
    document.addEventListener('bp:store-change', function (event) {
      var product = self.panel.product;
      var customizer = self.panel.customizer;
      if (!product || !event.detail || event.detail.handle !== product.handle || customizer.isBusy()) return;
      if (customizer.notes) customizer.notes.value = '';
      customizer.clearData();
      customizer.setState('empty');
      customizer.restore(true);
    });
    var checked = root.querySelector('[data-bp-choice-input]:checked') || root.querySelector('[data-bp-choice-input]');
    if (checked) {
      checked.checked = true;
      this.select(checked.closest('[data-bp-choice]'));
    }
  }

  Atelier.prototype.select = function (choice) {
    var product = readProduct(choice);
    if (product) this.panel.setProduct(product);
  };

  /* ---------- Product page: order with Codleform ---------- */

  function ProductPage(root) {
    var self = this;
    this.root = root;
    this.product = readProduct(root);
    this.form = root.querySelector('form[action*="/cart/add"]');
    this.idInput = this.form ? this.form.querySelector('input[name="id"]') : null;
    this.orderBlock = root.querySelector('[data-bp-order]');
    this.orderBtn = root.querySelector('[data-bp-order-button]');
    this.orderLabel = this.orderBtn ? this.orderBtn.querySelector('[data-bp-order-label]') : null;
    this.defaultOrderLabel = this.orderLabel ? this.orderLabel.textContent : '';
    this.status = root.querySelector('[data-bp-order-status]');
    this.error = root.querySelector('[data-bp-order-error]');
    this.picker = root.querySelector('[data-bp-variant-picker]');
    this.sticky = root.querySelector('[data-bp-sticky-order]');
    this.noticeShown = false;
    root.bpPage = this;
    ProductPage.current = this;

    var customizerRoot = root.querySelector('[data-bp-customizer]');
    if (!this.product || !customizerRoot) return;

    this.customizer = new Customizer(customizerRoot, {
      onChange: function () { self.onCustomChange(); }
    });
    this.variant = findVariant(this.product, this.idInput && this.idInput.value) || findVariant(this.product, this.product.selected);
    this.customizer.setProduct(this.product, this.variant && this.variant.id);
    this.customizer.settled.then(function () { self.onCustomChange(); });

    this.initPicker();
    this.initGallery();
    this.initSticky();
    this.initNoteBridge();
    this.arrival();
  }

  ProductPage.current = null;

  ProductPage.prototype.currentVariant = function () {
    return findVariant(this.product, this.idInput && this.idInput.value) || this.variant;
  };

  ProductPage.prototype.initPicker = function () {
    var self = this;
    if (!this.picker) return;
    this.picker.addEventListener('change', function () {
      var values = [];
      Array.prototype.forEach.call(self.picker.querySelectorAll('[data-bp-option-index]'), function (group) {
        var index = parseInt(group.getAttribute('data-bp-option-index'), 10);
        var checked = group.querySelector('input:checked');
        var select = group.querySelector('select');
        values[index] = checked ? checked.value : (select ? select.value : null);
      });
      self.setVariant(variantFromOptions(self.product, values), values);
    });
    this.markAvailability(this.variant ? this.variant.options : []);
  };

  ProductPage.prototype.markAvailability = function (values) {
    var product = this.product;
    if (!this.picker) return;
    Array.prototype.forEach.call(this.picker.querySelectorAll('[data-bp-option-index] input[type="radio"]'), function (input) {
      var index = parseInt(input.closest('[data-bp-option-index]').getAttribute('data-bp-option-index'), 10);
      var chip = input.closest('.bp-chip');
      if (chip) chip.classList.toggle('is-unavailable', !valueAvailable(product, index, input.value, values));
    });
    Array.prototype.forEach.call(this.picker.querySelectorAll('[data-bp-option-value-label]'), function (label) {
      var index = parseInt(label.getAttribute('data-bp-option-value-label'), 10);
      if (values[index] != null) label.textContent = values[index];
    });
  };

  ProductPage.prototype.setVariant = function (variant, values) {
    var self = this;
    this.variant = variant || null;
    this.markAvailability(values || (variant ? variant.options : []));

    if (variant && this.idInput) {
      this.idInput.value = String(variant.id);
      this.idInput.dispatchEvent(new Event('input', { bubbles: true }));
      this.idInput.dispatchEvent(new Event('change', { bubbles: true }));
    }

    Array.prototype.forEach.call(document.querySelectorAll('[data-bp-product-price="' + this.product.id + '"]'), function (wrap) {
      var priceEl = wrap.querySelector('[data-bp-price]') || wrap;
      var current = wrap.querySelector('[data-bp-price-current]');
      var compare = wrap.querySelector('[data-bp-price-compare]');
      var onSale = !!(variant && variant.compare);
      if (current && variant) current.textContent = variant.price;
      if (compare) {
        compare.textContent = onSale ? variant.compare : '';
        compare.hidden = !onSale;
      }
      priceEl.classList.remove('bp-price--sale');
      priceEl.classList.toggle('is-sale', onSale);
    });

    this.updateOrderButton();

    if (variant) {
      var url = new URL(window.location.href);
      url.searchParams.set('variant', String(variant.id));
      replaceUrl(url);
      if (variant.media && this.gallery) this.gallery.goToMedia(variant.media);
      this.customizer.setVariant(variant.id);
    }
    this.hideOrderError();
    window.setTimeout(function () { self.fillNoteField(); }, 0);
  };

  ProductPage.prototype.updateOrderButton = function () {
    var variant = this.currentVariant();
    var unavailable = !variant || !variant.available;
    var label = this.defaultOrderLabel;
    if (!variant) label = STR.variantUnavailable;
    else if (!variant.available) label = STR.soldOut;
    [this.orderBtn, this.sticky && this.sticky.querySelector('[data-bp-sticky-button]')].forEach(function (button) {
      if (!button) return;
      button.disabled = unavailable;
    });
    if (this.orderLabel) this.orderLabel.textContent = label;
  };

  ProductPage.prototype.validate = function () {
    var variant = this.currentVariant();
    if (!variant) return { message: STR.variantUnavailable, image: false };
    if (!variant.available) return { message: STR.soldOut, image: false };
    var problem = this.customizer.validateForOrder();
    if (problem) return { message: problem, image: true };
    return null;
  };

  ProductPage.prototype.showOrderError = function (problem) {
    if (!problem) return;
    if (problem.image) {
      this.customizer.flagInvalid(problem.message);
      if (this.error) this.error.hidden = true;
    } else if (this.error) {
      this.error.textContent = problem.message;
      this.error.hidden = false;
    }
  };

  ProductPage.prototype.hideOrderError = function () {
    if (this.error) this.error.hidden = true;
  };

  ProductPage.prototype.showStatus = function (message, duration) {
    var self = this;
    if (!this.status) return;
    this.status.textContent = message || '';
    window.clearTimeout(this.statusTimer);
    if (message && duration) {
      this.statusTimer = window.setTimeout(function () { self.status.textContent = ''; }, duration);
    }
  };

  /* Keeps the page address, the form values and the optional Codleform field in sync. */
  ProductPage.prototype.onCustomChange = function () {
    if (!this.customizer) return;
    this.syncDesignParam();
    this.fillNoteField();
    if (this.customizer.isReady() || !this.customizer.required) this.hideOrderError();
  };

  ProductPage.prototype.syncDesignParam = function () {
    if (!CFG.designInUrl || this.customizer.isBusy()) return;
    var url = new URL(window.location.href);
    var current = url.searchParams.get('bp_design');
    if (this.customizer.isReady()) {
      if (current === this.customizer.url) return;
      url.searchParams.set('bp_design', this.customizer.url);
    } else {
      if (!current) return;
      url.searchParams.delete('bp_design');
    }
    replaceUrl(url);
  };

  ProductPage.prototype.summaryText = function () {
    var parts = [];
    if (this.customizer.isReady()) parts.push(CFG.propImage + ' : ' + this.customizer.url);
    var notes = this.customizer.notesValue();
    if (notes) parts.push(CFG.propNotes + ' : ' + notes);
    return parts.join(' — ');
  };

  /* Optional: copies the image link + instructions into a field of the
     Codleform form (Theme settings › Commande (Codleform) › sélecteur). */
  ProductPage.prototype.fillNoteField = function () {
    if (!CFG.noteSelector || !this.customizer) return true;
    var fields;
    try {
      fields = document.querySelectorAll(CFG.noteSelector);
    } catch (e) {
      return true;
    }
    if (!fields.length) return false;
    var text = this.summaryText();
    Array.prototype.forEach.call(fields, function (field) {
      if (!('value' in field) || field.getAttribute('data-bp-filled') === text) return;
      if (field.value && field.getAttribute('data-bp-filled') == null && field.value !== text) return;
      setNativeValue(field, text);
      field.setAttribute('data-bp-filled', text);
    });
    return true;
  };

  ProductPage.prototype.initNoteBridge = function () {
    var self = this;
    if (!CFG.noteSelector || !('MutationObserver' in window)) return;
    var pending = false;
    var observer = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      window.requestAnimationFrame(function () {
        pending = false;
        self.fillNoteField();
      });
    });
    observer.observe(document.body, { childList: true, subtree: true });
    window.setTimeout(function () { observer.disconnect(); }, 15 * 60 * 1000);
  };

  ProductPage.prototype.beforeOrder = function () {
    this.customizer.persist();
    this.syncDesignParam();
    this.fillNoteField();
  };

  ProductPage.prototype.findTrigger = function () {
    var trigger = safeQuery(CFG.triggerSelector);
    return trigger || this.orderBtn;
  };

  ProductPage.prototype.openOrderForm = function () {
    var self = this;
    var deadline = Date.now() + 6000;
    function attempt() {
      var trigger = self.findTrigger();
      var problem = self.validate();
      if (problem) {
        self.showOrderError(problem);
        return;
      }
      if (trigger && !trigger.disabled) {
        self.showStatus(STR.opening, 5000);
        trigger.click();
        return;
      }
      if (Date.now() < deadline) window.setTimeout(attempt, 300);
      else if (self.orderBtn) self.orderBtn.focus({ preventScroll: true });
    }
    attempt();
  };

  /* Arrival from the customization window: restore, then open Codleform. */
  ProductPage.prototype.arrival = function () {
    var self = this;
    var url = new URL(window.location.href);
    if (url.searchParams.get('bp_order') !== '1') return;
    url.searchParams.delete('bp_order');
    replaceUrl(url);

    if (this.orderBlock) this.orderBlock.classList.add('is-attention');
    this.customizer.settled.then(function () {
      var problem = self.validate();
      if (problem) {
        self.showOrderError(problem);
        return;
      }
      if (self.customizer.isReady()) self.showStatus(STR.restored);
      if (!CFG.autoClick || BP.designMode) return;
      var go = function () { window.setTimeout(function () { self.openOrderForm(); }, 700); };
      if (document.readyState === 'complete') go();
      else window.addEventListener('load', go, { once: true });
    });
  };

  /* Called when the product form submission reached the page without being
     taken over by the order form app (the theme always cancels it). */
  ProductPage.prototype.onUnhandledSubmit = function () {
    var self = this;
    if (BP.designMode) {
      this.showStatus(STR.designModeNotice, 8000);
      return;
    }
    if (this.noticeShown) return;
    window.setTimeout(function () {
      var x = window.innerWidth / 2;
      var y = window.innerHeight / 2;
      var el = document.elementFromPoint(x, y);
      var covered = el && !el.closest('#MainContent, .bp-header-section, .shopify-section-group-header-group, .shopify-section-group-footer-group, [data-bp-sticky-order]');
      if (!covered) {
        self.noticeShown = true;
        self.showStatus(STR.formSlow, 9000);
      }
    }, 1800);
  };

  /* ---------- Gallery (product page) ---------- */

  function Gallery(root) {
    var self = this;
    this.root = root;
    this.track = root.querySelector('[data-bp-gallery-track]');
    this.slides = Array.prototype.slice.call(root.querySelectorAll('[data-bp-slide]'));
    this.thumbs = Array.prototype.slice.call(root.querySelectorAll('[data-bp-gallery-thumb]'));
    this.count = root.querySelector('[data-bp-gallery-count]');
    this.prev = root.querySelector('[data-bp-gallery-prev]');
    this.next = root.querySelector('[data-bp-gallery-next]');
    this.index = 0;
    if (!this.track || this.slides.length < 2) return;

    var ticking = false;
    this.track.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(function () {
        ticking = false;
        var width = self.track.clientWidth || 1;
        self.update(Math.round(self.track.scrollLeft / width));
      });
    }, { passive: true });
    this.thumbs.forEach(function (thumb) {
      thumb.addEventListener('click', function () {
        self.goTo(parseInt(thumb.getAttribute('data-index'), 10));
      });
    });
    if (this.prev) this.prev.addEventListener('click', function () { self.goTo(self.index - 1); });
    if (this.next) this.next.addEventListener('click', function () { self.goTo(self.index + 1); });
    this.update(0);
  }

  Gallery.prototype.update = function (index) {
    var max = this.slides.length - 1;
    this.index = Math.max(0, Math.min(max, index));
    var i = this.index;
    this.thumbs.forEach(function (thumb) {
      var active = parseInt(thumb.getAttribute('data-index'), 10) === i;
      thumb.classList.toggle('is-active', active);
      thumb.setAttribute('aria-current', active ? 'true' : 'false');
    });
    if (this.count) this.count.textContent = (i + 1) + ' / ' + this.slides.length;
    if (this.prev) this.prev.disabled = i === 0;
    if (this.next) this.next.disabled = i === max;
  };

  Gallery.prototype.goTo = function (index) {
    if (!this.track) return;
    var max = this.slides.length - 1;
    var target = Math.max(0, Math.min(max, index));
    this.track.scrollTo({ left: target * this.track.clientWidth, behavior: scrollBehavior() });
    this.update(target);
  };

  Gallery.prototype.goToMedia = function (mediaId) {
    for (var i = 0; i < this.slides.length; i++) {
      if (String(this.slides[i].getAttribute('data-media-id')) === String(mediaId)) {
        this.goTo(i);
        return;
      }
    }
  };

  ProductPage.prototype.initGallery = function () {
    var root = this.root.querySelector('[data-bp-gallery]');
    if (root) this.gallery = new Gallery(root);
  };

  ProductPage.prototype.initSticky = function () {
    var self = this;
    var bar = this.sticky;
    if (!bar || !this.orderBtn) return;
    document.body.classList.add('has-sticky-order');
    var button = bar.querySelector('[data-bp-sticky-button]');
    if (button) {
      button.addEventListener('click', function () {
        if (self.orderBtn.disabled) return;
        self.orderBtn.click();
      });
    }
    if (!('IntersectionObserver' in window)) return;
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        bar.classList.toggle('is-visible', !entry.isIntersecting);
        bar.toggleAttribute('inert', entry.isIntersecting);
      });
    }, { threshold: 0 });
    observer.observe(this.orderBtn);
  };

  /* ---------- Global order guard (registered early in layout/theme.liquid) ---------- */

  function orderTargetFromEvent(event) {
    var target = event.target;
    if (!target || !target.closest) return null;
    var selectors = ['[data-bp-order-button]', '[data-bp-order-trigger]'];
    if (CFG.triggerSelector) selectors.push(CFG.triggerSelector);
    try {
      return target.closest(selectors.join(','));
    } catch (e) {
      return target.closest('[data-bp-order-button],[data-bp-order-trigger]');
    }
  }

  BP.gateClick = function (event) {
    var page = ProductPage.current;
    if (!page || !page.customizer) return;
    var target = orderTargetFromEvent(event);
    if (!target) return;
    var problem = page.validate();
    if (problem) {
      event.preventDefault();
      event.stopImmediatePropagation();
      page.showOrderError(problem);
      return;
    }
    page.hideOrderError();
    page.beforeOrder();
  };

  BP.gateSubmit = function (event) {
    var page = ProductPage.current;
    var form = event.target;
    if (!page || !page.customizer || !form || form !== page.form) return;
    var problem = page.validate();
    if (problem) {
      event.preventDefault();
      event.stopImmediatePropagation();
      page.showOrderError(problem);
      return;
    }
    page.beforeOrder();
  };

  BP.onProductSubmit = function (event, handled) {
    var page = ProductPage.current;
    if (!page || !page.customizer || event.target !== page.form) return;
    if (!handled) page.onUnhandledSubmit();
  };

  /* ---------- Init ---------- */

  function init(scope) {
    var context = scope || document;
    Array.prototype.forEach.call(context.querySelectorAll('[data-bp-atelier]'), function (root) {
      if (!root.bpAtelier) new Atelier(root);
    });
    var pageRoot = context.querySelector('[data-bp-product-page]');
    if (pageRoot && !pageRoot.bpPage) new ProductPage(pageRoot);
  }

  function openFromHash() {
    var hash = window.location.hash;
    if (hash.indexOf('#modele-') !== 0) return;
    var handle = decodeURIComponent(hash.slice(8));
    var card = null;
    Array.prototype.some.call(document.querySelectorAll('[data-bp-card]'), function (el) {
      if (el.getAttribute('data-handle') === handle) { card = el; return true; }
      return false;
    });
    if (card) openFromCard(card, card.querySelector('[data-bp-open]'));
  }

  init(document);
  openFromHash();
  Store.purge();

  window.addEventListener('pageshow', function (event) {
    if (!event.persisted) return;
    Array.prototype.forEach.call(document.querySelectorAll('[data-bp-continue].is-loading'), function (button) {
      var root = button.closest('[data-bp-modal], [data-bp-atelier]');
      var panel = root && (root.bpModal ? root.bpModal.panel : root.bpAtelier ? root.bpAtelier.panel : null);
      if (panel) panel.resetContinue();
      else button.classList.remove('is-loading');
    });
  });

  document.addEventListener('shopify:section:load', function (event) {
    init(event.target);
  });
  document.addEventListener('shopify:section:unload', function (event) {
    Array.prototype.forEach.call(event.target.querySelectorAll('[data-bp-customizer]'), function (root) {
      if (root.bpCustomizer) root.bpCustomizer.cancel();
    });
    if (ProductPage.current && event.target.contains(ProductPage.current.root)) ProductPage.current = null;
  });

  BP.Customizer = Customizer;
  BP.readProduct = readProduct;
  BP.isDesignUrl = isDesignUrl;
})();
