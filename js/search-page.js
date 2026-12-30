(function () {
  'use strict';
  var S = window.SearchEngine;
  var form = document.getElementById('ws-form'), input = document.getElementById('ws-input');
  var status = document.getElementById('ws-status'), results = document.getElementById('ws-results');
  var loading, latest = 0;

  function load() {
    if (!loading) {
      loading = fetch('../js/search-index.json').then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      }).then(function (data) { return new S.Index(data); });
      loading.catch(function () { loading = null; }); // allow another try
    }
    return loading;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function item(r, query) {
    var li = el('li', 'ws-result'), link = el('a', 'ws-title', r.title || r.page), body = el('p', '');
    link.href = '../' + r.url;
    li.appendChild(el('span', 'ws-kind', r.kind + (r.title ? ' · ' + r.page : '')));
    li.appendChild(link);
    var s = S.snippet(r.text, query);
    if (s.before) body.appendChild(document.createTextNode('… '));
    s.parts.forEach(function (p) {
      body.appendChild(p.hit ? el('mark', '', p.text) : document.createTextNode(p.text));
      body.appendChild(document.createTextNode(' '));
    });
    if (s.after) body.appendChild(document.createTextNode('…'));
    li.appendChild(body);
    return li;
  }

  function run(query, updateUrl) {
    query = query.trim();
    var request = ++latest;
    results.textContent = '';
    status.textContent = query ? 'Searching…' : '';
    if (updateUrl) history.replaceState(null, '', query ? '?q=' + encodeURIComponent(query) : location.pathname);
    if (!query) return;
    load().then(function (index) {
      if (request !== latest) return;
      var found = index.search(query, 6);
      status.textContent = found.length ? (found.length === 1 ? '1 passage' : found.length + ' passages') + ' for “' + query + '”'
        : 'Nothing matches “' + query + '”. Try a tool or topic, such as “Airflow” or “reconciliation”.';
      found.forEach(function (r) { results.appendChild(item(r, query)); });
    }).catch(function () {
      if (request === latest) status.textContent = 'The search index could not be loaded. Check your connection and search again.';
    });
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); run(input.value, true); });
  input.addEventListener('focus', function () { load().catch(function () {}); }, { once: true });
  document.getElementById('ws-examples').addEventListener('click', function (e) {
    if (e.target.tagName !== 'BUTTON') return;
    input.value = e.target.textContent;
    run(input.value, true);
  });

  var initial = new URLSearchParams(location.search).get('q');
  if (initial) { input.value = initial.slice(0, 200); run(input.value, false); }
})();
