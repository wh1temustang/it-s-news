/* it's news: an edition as a book, flipped one story a page.
   Inlined into editions with "layout": "book". It takes the edition the
   page already holds (masthead, sections, story cards, colophon) and
   rebinds it as a book: a cover with the contents, one story a page, and
   a back page. The reader turns pages by swiping, by tapping a page's
   folded corner, with the buttons under the book or with the arrow keys.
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

  // The cover: masthead and contents, framed.
  var cover = addLeaf('cover');
  for (var s = 0; s < 4; s++) cover.appendChild(make('span', 'book-star', '\u2726')).setAttribute('aria-hidden', 'true');
  if (masthead) cover.appendChild(masthead);

  // One page per story, under its section's running head.
  each(page.querySelectorAll('.edition-section'), function (section) {
    var heading = section.querySelector('.section-title');
    var group = { section: heading ? heading.innerHTML : '', stories: [] };
    var first = true;
    each(section.querySelectorAll('.story-card'), function (card) {
      var face = addLeaf('story');
      var n = leaves.length - 1;
      if (heading) {
        var running = make('p', 'leaf-running');
        running.innerHTML = heading.innerHTML;
        face.appendChild(running);
      }
      face.appendChild(card);
      face.appendChild(make('p', 'leaf-folio', '\u2014 ' + n + ' \u2014'));
      each(card.querySelectorAll('details[data-fold]'), function (d) { d.open = true; });
      pageOf[card.id] = n;
      if (first) { pageOf[section.id] = n; first = false; }
      var h = card.querySelector('.hero h3');
      group.stories.push({ title: h ? h.textContent : card.id, page: n });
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
    to.querySelector('.leaf-face').scrollTop = 0;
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
    var a = e.target.closest && e.target.closest('.book-contents a[data-page]');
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
  update();
  if (opening && opening.el) opening.el.scrollIntoView();
})();
