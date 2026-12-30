/* BM25 passage search. No DOM access, so tools/tests can run it in Node. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.SearchEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var STOP = new Set(('a about an and any are as at be been by can could did do does for from had has have he her his how i in into is it ' +
    'its me my of on or our she so tell that the their them they this to used use using was were what when where which who why will with would you your ' +
    'aditya experience work worked project role').split(' '));

  // Words visitors use that the pages phrase differently.
  var SYNONYMS = { study: 'education', studied: 'education', degree: 'education', college: 'education', job: 'engineer', k8s: 'kubernetes', postgre: 'postgresql', gdpr: 'pii' };

  function stem(word) {
    if (word.length > 4 && /ies$/.test(word)) return word.slice(0, -3) + 'y';
    if (word.length > 3 && /[^su]s$/.test(word)) return word.slice(0, -1);
    return word;
  }
  function tokens(text) {
    return (text.toLowerCase().match(/[a-z0-9]+/g) || []).map(stem);
  }
  function queryTerms(query) {
    var all = Array.from(new Set(tokens(query).map(function (t) { return Object.prototype.hasOwnProperty.call(SYNONYMS, t) ? SYNONYMS[t] : t; })));
    var useful = all.filter(function (t) { return !STOP.has(t); });
    return useful.length ? useful : all;
  }

  function Index(data) {
    var self = this;
    this.pages = data.pages;
    this.postings = new Map();
    this.docs = data.passages.map(function (p, i) {
      var counts = new Map(), length = 0;
      function add(text, weight) {
        tokens(text).forEach(function (t) { counts.set(t, (counts.get(t) || 0) + weight); length += weight; });
      }
      add(self.pages[p[0]][1], 2);
      add(p[2], 3);
      add(p[3], 1);
      counts.forEach(function (n, t) {
        if (!self.postings.has(t)) self.postings.set(t, []);
        self.postings.get(t).push([i, n]);
      });
      return { page: p[0], anchor: p[1], title: p[2], text: p[3], length: length };
    });
    this.average = this.docs.reduce(function (n, d) { return n + d.length; }, 0) / this.docs.length;
  }

  Index.prototype.search = function (query, limit) {
    var self = this, terms = queryTerms(query), scores = new Map(), matched = new Map();
    terms.forEach(function (term) {
      var list = self.postings.get(term) || [];
      var idf = Math.log(1 + (self.docs.length - list.length + 0.5) / (list.length + 0.5));
      list.forEach(function (entry) {
        var n = entry[1], doc = self.docs[entry[0]];
        var score = idf * n * 2.2 / (n + 1.2 * (0.25 + 0.75 * doc.length / self.average));
        scores.set(entry[0], (scores.get(entry[0]) || 0) + score);
        matched.set(entry[0], (matched.get(entry[0]) || 0) + 1);
      });
    });
    var perPage = new Map();
    return Array.from(scores, function (entry) {
      var doc = self.docs[entry[0]], page = self.pages[doc.page];
      // Prefer passages covering the whole question, and first-hand work over reference articles.
      var coverage = matched.get(entry[0]) / terms.length;
      return { url: page[0] + (doc.anchor ? '#' + doc.anchor : ''), page: page[1], kind: page[2], title: doc.title, text: doc.text,
        coverage: coverage, score: entry[1] * coverage * (page[2] === 'Article' ? 1 : 1.5) };
    }).filter(function (r) { return r.coverage >= 0.5; })
      .sort(function (a, b) { return b.score - a.score; })
      .filter(function (r) {
        var n = perPage.get(r.page) || 0;
        perPage.set(r.page, n + 1);
        return n < 2;
      }).slice(0, limit || 6);
  };

  // The stretch of text with the most distinct query terms, split into plain and matching parts.
  function snippet(text, query, size) {
    var terms = new Set(queryTerms(query)), words = text.split(' '), best = 0, bestScore = -1;
    size = size || 42;
    var hits = words.map(function (w) { return tokens(w).filter(function (t) { return terms.has(t); }); });
    for (var i = 0; i === 0 || i <= words.length - size; i++) {
      var found = hits.slice(i, i + size), all = [].concat.apply([], found);
      var score = new Set(all).size * 10 + all.length;
      if (score > bestScore) { bestScore = score; best = i; }
    }
    best = Math.max(0, best - (words.length > size ? 4 : 0));
    var parts = words.slice(best, best + size).map(function (w, n) { return { text: w, hit: hits[best + n].length > 0 }; });
    return { parts: parts, before: best > 0, after: best + size < words.length };
  }

  return { Index: Index, snippet: snippet, queryTerms: queryTerms };
});
