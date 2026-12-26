/* it's news: an edition as an old broadsheet, turned one page a story.
   Inlined into editions with "layout": "book". It takes the edition the
   page already holds (masthead, sections, story cards, colophon) and
   rebinds it as a newspaper: a front page with the lead and the index,
   one story a page set in columns, and a back page. The reader turns
   pages by swiping, by tapping a page's dog-eared corner, with the
   buttons under the paper or with the arrow keys.
   Until this runs, and for a reader without JavaScript, the edition reads
   as the usual long page. No network calls, no randomness. */
(function () {
  var page = document.querySelector('.edition-page[data-book]');
  if (!page || page.classList.contains('book-js')) return;
  var cards = page.querySelectorAll('.story-card');
  if (!cards.length) return;

  function label(key) { return page.getAttribute('data-label-' + key) || ''; }
  function make(tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  }
  function each(list, fn) { Array.prototype.forEach.call(list, fn); }

  var reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var masthead = page.querySelector('.masthead');
  var colophon = page.querySelector('.colophon');
  var title = masthead && masthead.querySelector('h1');
  var dateline = masthead && masthead.querySelector('.byline');

  var book = make('div', 'book');
  book.setAttribute('role', 'region');
  book.setAttribute('aria-roledescription', label('name'));
  if (title) book.setAttribute('aria-label', title.textContent);
  var verso = make('aside', 'book-verso');
  var stage = make('div', 'book-stage');
  var leaves = [];
  var pageOf = {};   // element id -> page index
  var contents = []; // [{section: html, stories: [{title, page}]}]

  function addLeaf(kind) {
    var leaf = make('section', 'leaf leaf--' + kind);
    var face = make('div', 'leaf-face');
    face.tabIndex = -1;
    leaf.appendChild(face);
    leaf.appendChild(make('div', 'leaf-back'));
    stage.appendChild(leaf);
    leaves.push(leaf);
    return face;
  }

  // The front page: the nameplate and its dateline band. The lead and
  // the index are added once the story pages exist.
  var cover = addLeaf('cover');
  if (masthead) cover.appendChild(masthead);
  var band = make('p', 'book-dateline');
  band.appendChild(make('span', '', dateline ? dateline.textContent : ''));
  band.appendChild(make('span', '', label('stories').replace('{n}', cards.length)));
  cover.appendChild(band);

  // A hook writes itself out: each character (or, in a spaced language,
  // each word) becomes its own span with its place in line as --c.
  var TOKEN = /[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]|[^\s\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]+|\s+/g;
  function writeOut(el) {
    var text = el.textContent;
    el.textContent = '';
    var c = 0;
    (text.match(TOKEN) || []).forEach(function (token) {
      if (/^\s+$/.test(token)) { el.appendChild(document.createTextNode(token)); return; }
      var span = make('span', 'book-char', token);
      span.style.setProperty('--c', c++);
      el.appendChild(span);
    });
  }

  // A story page: the hero across the top, then everything that was folded
  // (the dek and the scenes) in newspaper columns.
  function setInColumns(card) {
    each(card.querySelectorAll('details[data-fold]'), function (d) {
      while (d.firstChild) {
        var child = d.firstChild;
        if (child.nodeName === 'SUMMARY') d.removeChild(child);
        else d.parentNode.insertBefore(child, d);
      }
      d.parentNode.removeChild(d);
    });
    var cols = make('div', 'leaf-cols');
    each(card.querySelectorAll(':scope > .fold-dek, :scope > .scene, :scope > .bottom-line, :scope > .animated-embed'),
      function (el) { cols.appendChild(el); });
    var hero = card.querySelector(':scope > .hero');
    card.insertBefore(cols, hero ? hero.nextSibling : card.firstChild);
    // Scene timing restarts on every page, so a page's pictures move as it lands.
    each(cols.querySelectorAll('.scene, .bottom-line'), function (el, k) { el.style.setProperty('--i', k); });
    each(card.querySelectorAll('.hook'), writeOut);
    addReel(card);
  }

  // A reel: a short black-and-white moving picture under each headline,
  // like a few seconds of old newsreel. It shows, in order of preference,
  // the story's own photograph (slowly panned), the land from the story's
  // own map (closing in on the main place), or a small drawn scene for the
  // story's topic. Decoration only, so it is hidden from screen readers.
  var SVG = '<svg viewBox="0 0 320 140" preserveAspectRatio="xMidYMid slice" aria-hidden="true">';
  var SCENES = {
    city: SVG +
      '<g class="reel-drift"><ellipse class="reel-paper" cx="60" cy="26" rx="26" ry="8"/><ellipse class="reel-paper" cx="230" cy="18" rx="34" ry="9"/></g>' +
      '<g class="reel-ink"><rect x="10" y="62" width="34" height="62"/><rect x="48" y="40" width="26" height="84"/><rect x="78" y="70" width="40" height="54"/>' +
      '<rect x="122" y="30" width="22" height="94"/><rect x="148" y="56" width="44" height="68"/><rect x="196" y="44" width="30" height="80"/>' +
      '<rect x="230" y="74" width="38" height="50"/><rect x="272" y="50" width="40" height="74"/></g>' +
      '<g class="reel-paper"><rect class="reel-win" x="54" y="50" width="5" height="6"/><rect class="reel-win" x="63" y="66" width="5" height="6" style="animation-delay:-1.3s"/>' +
      '<rect class="reel-win" x="128" y="44" width="5" height="6" style="animation-delay:-2.1s"/><rect class="reel-win" x="134" y="76" width="5" height="6" style="animation-delay:-0.6s"/>' +
      '<rect class="reel-win" x="204" y="58" width="5" height="6" style="animation-delay:-1.8s"/><rect class="reel-win" x="282" y="64" width="5" height="6" style="animation-delay:-2.7s"/></g>' +
      '<rect class="reel-ink" x="0" y="124" width="320" height="16"/>' +
      '<g class="reel-pass"><rect class="reel-paper" x="0" y="110" width="58" height="16" rx="3"/><rect class="reel-ink" x="6" y="113" width="9" height="6"/><rect class="reel-ink" x="19" y="113" width="9" height="6"/><rect class="reel-ink" x="32" y="113" width="9" height="6"/><rect class="reel-ink" x="45" y="113" width="9" height="6"/></g></svg>',
    globe: SVG +
      '<circle class="reel-line" cx="160" cy="70" r="56"/>' +
      '<ellipse class="reel-line" cx="160" cy="70" rx="20" ry="56"><animate attributeName="rx" values="56;1;56" dur="6s" repeatCount="indefinite"/></ellipse>' +
      '<ellipse class="reel-line" cx="160" cy="70" rx="40" ry="56"><animate attributeName="rx" values="1;56;1" dur="6s" repeatCount="indefinite"/></ellipse>' +
      '<path class="reel-line" d="M104 70h112M112 42h96M112 98h96"/>' +
      '<path class="reel-line reel-dash" d="M40 110 Q160 -10 280 110"/>' +
      '<path class="reel-ink" d="M-6-3 6 0-6 3-3 0z"><animateMotion dur="7s" repeatCount="indefinite" rotate="auto" path="M40 110 Q160 -10 280 110"/></path></svg>',
    chart: SVG +
      '<path class="reel-line" d="M20 124h280M20 20v104"/>' +
      '<g class="reel-ink"><rect class="reel-bar" x="36" y="60" width="22" height="64"/><rect class="reel-bar" x="72" y="44" width="22" height="80" style="animation-delay:-0.8s"/>' +
      '<rect class="reel-bar" x="108" y="76" width="22" height="48" style="animation-delay:-1.6s"/><rect class="reel-bar" x="144" y="36" width="22" height="88" style="animation-delay:-2.4s"/></g>' +
      '<path class="reel-line reel-draw" pathLength="1" d="M186 110 L210 90 L232 98 L256 64 L278 72 L300 40"/></svg>',
    signal: SVG +
      '<path class="reel-line" d="M160 124 L146 70 L174 70 Z M160 70 V56"/><circle class="reel-ink" cx="160" cy="54" r="4"/>' +
      '<g class="reel-line"><path class="reel-wave" d="M140 40 Q160 20 180 40"/><path class="reel-wave" d="M126 32 Q160 0 194 32" style="animation-delay:-0.7s"/><path class="reel-wave" d="M112 24 Q160 -20 208 24" style="animation-delay:-1.4s"/></g>' +
      '<path class="reel-line reel-dash" d="M20 100 H120 M200 100 H300"/>' +
      '<circle class="reel-ink" r="4"><animateMotion dur="2.4s" repeatCount="indefinite" path="M20 100 H120"/></circle>' +
      '<circle class="reel-ink" r="4"><animateMotion dur="2.4s" begin="-1.2s" repeatCount="indefinite" path="M300 100 H200"/></circle></svg>',
    weather: SVG +
      '<g class="reel-drift"><path class="reel-ink" d="M70 50a18 18 0 0 1 34-8a14 14 0 0 1 20 14h-58a12 12 0 0 1 4-6z"/><path class="reel-ink" d="M190 40a20 20 0 0 1 38-8a15 15 0 0 1 22 16h-64a12 12 0 0 1 4-8z"/></g>' +
      '<g class="reel-line reel-rain"><path d="M80 70v10M96 64v10M112 72v10M200 62v10M216 70v10M232 60v10M248 68v10M150 66v10M60 76v10M270 74v10"/></g>' +
      '<path class="reel-line" d="M0 124 Q80 116 160 124 T320 124"/></svg>',
    pulse: SVG +
      '<path class="reel-line" d="M0 70H320" style="opacity:.25"/>' +
      '<path class="reel-line reel-draw reel-thick" pathLength="1" d="M0 70 H90 L104 70 L114 30 L126 112 L138 52 L148 70 H200 L212 70 L222 40 L234 100 L244 70 H320"/></svg>',
    ball: SVG +
      '<path class="reel-line" d="M0 124H320"/>' +
      '<ellipse class="reel-ink reel-shadow" cx="160" cy="126" rx="18" ry="3"/>' +
      '<g class="reel-bounce"><circle class="reel-paper reel-stroke" cx="160" cy="104" r="16"/><path class="reel-line" d="M146 96 Q160 104 174 96 M146 112 Q160 104 174 112"/></g></svg>'
  };
  var TOPIC = { world: 'globe', politics: 'city', business: 'chart', science: 'signal', tech: 'signal',
    climate: 'weather', health: 'pulse', local: 'city', culture: 'city', sports: 'ball' };

  function addReel(card) {
    var h = card.querySelector('.hero h3');
    if (!h) return;
    var fig = make('figure', 'book-reel');
    fig.setAttribute('aria-hidden', 'true');
    var film = make('div', 'book-reel-film');
    var photo = card.querySelector('.story-thumb');
    var land = card.querySelector('.scene--map .map-canvas svg');
    if (photo) {
      var img = make('img', 'book-reel-photo');
      img.src = photo.getAttribute('src');
      img.alt = '';
      film.appendChild(img);
    } else if (land) {
      var mapFilm = make('div', 'book-reel-map');
      mapFilm.appendChild(land.cloneNode(true));
      var pin = card.querySelector('.scene--map .map-pin--main') || card.querySelector('.scene--map .map-pin');
      if (pin) {
        mapFilm.style.transformOrigin = pin.style.left + ' ' + pin.style.top;
        var dot = make('span', 'book-reel-dot');
        dot.style.left = pin.style.left;
        dot.style.top = pin.style.top;
        mapFilm.appendChild(dot);
      }
      film.appendChild(mapFilm);
    } else {
      film.innerHTML = SCENES[TOPIC[card.getAttribute('data-topic')] || 'city'];
    }
    fig.appendChild(film);
    h.parentNode.insertBefore(fig, h.nextSibling);
    if (reduce) each(fig.querySelectorAll('svg'), function (svg) { if (svg.pauseAnimations) svg.pauseAnimations(); });
  }

  // One page per story, under a running head: section, paper, page.
  each(page.querySelectorAll('.edition-section'), function (section) {
    var heading = section.querySelector('.section-title');
    var group = { section: heading ? heading.innerHTML : '', stories: [] };
    var first = true;
    each(section.querySelectorAll('.story-card'), function (card) {
      var face = addLeaf('story');
      var n = leaves.length - 1;
      var running = make('p', 'leaf-running');
      var where = make('span');
      if (heading) where.innerHTML = heading.innerHTML;
      running.appendChild(where);
      running.appendChild(make('span', '', title ? title.textContent : ''));
      running.appendChild(make('span', '', label('folio').replace('{n}', n)));
      face.appendChild(running);
      face.appendChild(card);
      face.appendChild(make('p', 'leaf-folio', '\u2014 ' + n + ' \u2014'));
      setInColumns(card);
      pageOf[card.id] = n;
      if (first) { pageOf[section.id] = n; first = false; }
      var h = card.querySelector('.hero h3');
      group.stories.push({ title: h ? h.textContent : card.id, page: n, card: card });
    });
    contents.push(group);
  });

  // The back page: the colophon.
  var back = addLeaf('back');
  back.appendChild(make('p', 'book-end', label('end')));
  if (colophon) back.appendChild(colophon);

  function contentsList(extra) {
    var nav = make('nav', 'book-contents ' + extra);
    nav.setAttribute('aria-label', label('contents'));
    nav.appendChild(make('p', 'book-contents-title', label('contents')));
    var ol = make('ol');
    contents.forEach(function (group) {
      var li = make('li');
      var head = make('p', 'book-contents-section');
      head.innerHTML = group.section;
      li.appendChild(head);
      var inner = make('ol');
      group.stories.forEach(function (story) {
        var item = make('li');
        var a = make('a');
        a.href = '#' + leaves[story.page].querySelector('.story-card').id;
        a.setAttribute('data-page', story.page);
        a.appendChild(make('span', 'book-title', story.title));
        a.appendChild(make('span', 'book-leader')).setAttribute('aria-hidden', 'true');
        a.appendChild(make('span', 'book-pn', String(story.page)));
        item.appendChild(a);
        inner.appendChild(item);
      });
      li.appendChild(inner);
      ol.appendChild(li);
    });
    nav.appendChild(ol);
    return nav;
  }
  // The lead: the first story, front-page size, pointing to its page.
  var first = contents[0] && contents[0].stories[0];
  if (first) {
    var lead = make('div', 'book-lead');
    var kicker = first.card.querySelector('.kicker');
    if (kicker) lead.appendChild(make('p', 'book-lead-kicker', kicker.textContent));
    lead.appendChild(make('p', 'book-lead-title', first.title));
    var line = first.card.querySelector('.hook') || first.card.querySelector('.hero .dek');
    if (line) lead.appendChild(make('p', 'book-lead-hook', line.textContent));
    var see = make('a', 'book-see', label('see').replace('{n}', first.page));
    see.href = '#' + first.card.id;
    see.setAttribute('data-page', first.page);
    lead.appendChild(see);
    cover.appendChild(lead);
  }
  cover.appendChild(contentsList('book-contents--cover'));
  cover.appendChild(make('p', 'book-hint', label('hint')));
  verso.appendChild(contentsList('book-contents--verso'));

  // Folded corners on the page, buttons and the page count under it.
  function button(cls, text, key) {
    var b = make('button', cls, text);
    b.type = 'button';
    b.setAttribute('aria-label', label(key));
    return b;
  }
  var cornerPrev = button('book-corner book-corner--prev', '', 'prev');
  var cornerNext = button('book-corner book-corner--next', '', 'next');
  stage.appendChild(cornerPrev);
  stage.appendChild(cornerNext);
  var bar = make('div', 'book-bar');
  var prev = button('', '\u2039', 'prev');
  var next = button('', '\u203a', 'next');
  var count = make('span', 'book-count');
  count.setAttribute('aria-live', 'polite');
  bar.appendChild(prev);
  bar.appendChild(count);
  bar.appendChild(next);

  book.appendChild(verso);
  book.appendChild(stage);

  // Drop what the book has rebound, keep the rest (scripts, host markup).
  each(page.querySelectorAll('.toc, main.edition'), function (el) { el.parentNode.removeChild(el); });
  page.insertBefore(bar, page.firstChild);
  page.insertBefore(book, bar);
  if (!reduce) {
    var motes = make('div', 'book-motes');
    motes.setAttribute('aria-hidden', 'true');
    for (var m = 0; m < 14; m++) {
      var dot = make('span');
      dot.style.left = ((m * 37 + 11) % 100) + '%';
      dot.style.animationDelay = -((m * 2.3) % 14).toFixed(1) + 's';
      dot.style.animationDuration = (11 + (m * 5) % 8) + 's';
      motes.appendChild(dot);
    }
    page.insertBefore(motes, page.firstChild);
  }
  page.classList.add('book-js');

  var current = 0;
  var turning = null;

  // A scene further down a page waits, frozen, until the reader scrolls
  // to it, so its map, timeline or list moves while it is being looked at.
  var watcher = ('IntersectionObserver' in window) ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      entry.target.classList.remove('book-wait');
      watcher.unobserve(entry.target);
    });
  }, { threshold: 0.12 }) : null;
  function arm(leaf) {
    if (!watcher || reduce) return;
    each(leaf.querySelectorAll('.scene, .bottom-line'), function (el) {
      el.classList.add('book-wait');
      watcher.observe(el);
    });
  }

  function update() {
    var total = leaves.length;
    count.textContent = label('page').replace('{n}', current + 1).replace('{total}', total);
    prev.disabled = cornerPrev.disabled = current === 0;
    next.disabled = cornerNext.disabled = current === total - 1;
    each(book.querySelectorAll('.book-contents a'), function (a) {
      if (Number(a.getAttribute('data-page')) === current) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    var card = leaves[current].querySelector('.story-card');
    try {
      history.replaceState(null, '', card ? '#' + card.id : location.pathname + location.search);
    } catch (e) { /* a sandboxed frame may refuse; the book still works */ }
  }

  function settle() {
    if (!turning) return;
    var t = turning;
    turning = null;
    clearTimeout(t.timer);
    t.from.classList.remove('is-current', 'is-under', 'is-dimming', 'is-turning-out', 'is-turning-in');
    t.to.classList.remove('is-under', 'is-turning-out', 'is-turning-in');
    t.to.classList.add('is-current');
  }

  function go(target, focus) {
    target = Math.max(0, Math.min(leaves.length - 1, target));
    settle();
    if (target === current) return;
    var from = leaves[current];
    var to = leaves[target];
    var forward = target > current;
    // The new page starts at its top: bring the paper's top into view.
    var top = book.getBoundingClientRect().top + window.pageYOffset - 10;
    if (window.pageYOffset > top) window.scrollTo(0, top);
    arm(to);
    current = target;
    if (reduce) {
      from.classList.remove('is-current');
      to.classList.add('is-current');
    } else if (forward) {
      // This page turns over to the left, the next one waits under it.
      to.classList.add('is-under');
      from.classList.add('is-turning-out');
      turning = { from: from, to: to, leaf: from };
    } else {
      // The previous page swings back over this one.
      from.classList.remove('is-current');
      from.classList.add('is-under', 'is-dimming');
      to.classList.add('is-current', 'is-turning-in');
      turning = { from: from, to: to, leaf: to };
    }
    if (turning) turning.timer = setTimeout(settle, 1300);
    update();
    if (focus) to.querySelector('.leaf-face').focus({ preventScroll: true });
  }

  stage.addEventListener('animationend', function (e) {
    if (turning && e.target === turning.leaf) settle();
  });

  function step(delta) {
    return function () { go(current + delta, book.contains(document.activeElement)); };
  }
  prev.addEventListener('click', step(-1));
  next.addEventListener('click', step(1));
  cornerPrev.addEventListener('click', step(-1));
  cornerNext.addEventListener('click', step(1));

  book.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-page]');
    if (!a) return;
    e.preventDefault();
    go(Number(a.getAttribute('data-page')), true);
  });

  // Arrow keys turn the page, except where they already do something:
  // a field, a slider, a game or anything editable.
  var KEEP = 'input, textarea, select, [contenteditable], [role="slider"]';
  document.addEventListener('keydown', function (e) {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (e.target.closest && e.target.closest(KEEP)) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); go(current + 1, true); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); go(current - 1, true); }
  });

  // A sideways swipe (by touch or pen) turns the page; an upward or
  // downward one scrolls it. A mouse turns pages by corner, button or key.
  // Scenes the reader plays with (games, scratch and wipe) keep their swipes.
  var OWN = 'input, textarea, select, button, a, summary, iframe, .scene--game, .scene--reactive, [data-noflip]';
  var start = null;
  stage.addEventListener('pointerdown', function (e) {
    if (!e.isPrimary || e.pointerType === 'mouse' || (e.target.closest && e.target.closest(OWN))) { start = null; return; }
    start = { x: e.clientX, y: e.clientY, t: Date.now() };
  });
  stage.addEventListener('pointerup', function (e) {
    if (!start) return;
    var dx = e.clientX - start.x;
    var dy = e.clientY - start.y;
    var quick = Date.now() - start.t < 900;
    start = null;
    if (quick && Math.abs(dx) > 56 && Math.abs(dx) > 1.6 * Math.abs(dy)) go(current + (dx < 0 ? 1 : -1), false);
  });
  stage.addEventListener('pointercancel', function () { start = null; });

  // A link to a story, a section or a scene opens the page that holds it.
  function pageFor(hash) {
    if (!hash || hash.length < 2) return null;
    var id = decodeURIComponent(hash.slice(1));
    if (id in pageOf) return { page: pageOf[id] };
    var el = document.getElementById(id);
    var leaf = el && el.closest ? el.closest('.leaf') : null;
    var n = leaf ? leaves.indexOf(leaf) : -1;
    return n < 0 ? null : { page: n, el: el };
  }
  window.addEventListener('hashchange', function () {
    var found = pageFor(location.hash);
    if (found && found.page !== current) go(found.page, false);
  });

  var opening = pageFor(location.hash);
  current = opening ? opening.page : 0;
  leaves[current].classList.add('is-current');
  arm(leaves[current]);
  update();
  if (opening && opening.el) opening.el.scrollIntoView();
})();
