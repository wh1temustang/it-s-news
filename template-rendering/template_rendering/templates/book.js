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
  // like a few seconds of old newsreel. It films the story's own photo
  // when the manifest gives one (else its thumbnail): the camera holds a
  // wide shot, then cuts to two closer shots of the same picture. With no
  // picture it films the land from the story's own map, closing in on the
  // main place. With neither there is no reel: a made-up picture would say
  // nothing about the news. The film is decoration, hidden from screen
  // readers; the photo's credit, when given, is read like any caption.
  function addReel(card) {
    var h = card.querySelector('.hero h3');
    if (!h) return;
    var tpl = card.querySelector('template.story-reel');
    var still = tpl && tpl.content ? tpl.content.querySelector('img') : null;
    var thumb = card.querySelector('.story-thumb');
    var land = card.querySelector('.scene--map .map-canvas svg');
    var src = still ? still.getAttribute('src') : thumb ? thumb.getAttribute('src') : '';
    if (!src && !land) return;
    var fig = make('figure', 'book-reel');
    var film = make('div', 'book-reel-film');
    film.setAttribute('aria-hidden', 'true');
    if (src) {
      var img = make('img', 'book-reel-photo');
      img.src = src;
      img.alt = '';
      film.appendChild(img);
      film.appendChild(make('span', 'book-reel-cut'));
    } else {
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
    }
    fig.appendChild(film);
    var credit = still && tpl.getAttribute('data-credit');
    if (credit) fig.appendChild(make('figcaption', 'book-reel-credit', credit));
    h.parentNode.insertBefore(fig, h.nextSibling);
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
