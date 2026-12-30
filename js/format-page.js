(function () {
  'use strict';
  var E = window.FormatEngine;
  var form = document.getElementById('fc-form'), result = document.getElementById('fc-result');

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  E.QUESTIONS.forEach(function (q, i) {
    var field = el('fieldset', 'fc-question');
    field.appendChild(el('legend', '', (i + 1) + '. ' + q.text));
    q.options.forEach(function (o) {
      var label = el('label', 'fc-option'), input = el('input');
      input.type = 'radio';
      input.name = q.id;
      input.value = o.id;
      label.appendChild(input);
      label.appendChild(el('span', '', o.label));
      field.appendChild(label);
    });
    form.appendChild(field);
  });

  function list(items) {
    var ul = el('ul', '');
    items.forEach(function (text) { ul.appendChild(el('li', '', text)); });
    return ul;
  }

  function render() {
    var answers = {}, left = 0;
    E.QUESTIONS.forEach(function (q) {
      var checked = form.querySelector('input[name="' + q.id + '"]:checked');
      if (checked) answers[q.id] = checked.value; else left++;
    });
    result.textContent = '';
    if (left) {
      result.appendChild(el('p', 'fc-waiting', left === E.QUESTIONS.length ? 'Your recommendation will appear here.' : left + (left === 1 ? ' question' : ' questions') + ' to go.'));
      return;
    }
    var r = E.recommend(answers), pick = E.FORMATS[r.pick], other = E.FORMATS[r.runnerUp];
    result.appendChild(el('p', 'fc-kicker', r.close ? 'Close call' : 'Recommendation'));
    result.appendChild(el('h2', '', pick.name));
    result.appendChild(el('h3', '', 'Why'));
    result.appendChild(list(r.reasons[r.pick]));
    result.appendChild(el('h3', '', 'What it costs you'));
    result.appendChild(el('p', '', pick.cost));
    if (r.reasons[r.runnerUp].length) {
      result.appendChild(el('h3', '', r.close ? other.name + ' is nearly as good a fit' : 'The case for ' + other.name));
      result.appendChild(list(r.reasons[r.runnerUp]));
    }
    var link = el('a', 'case-link', 'Read the ' + pick.name + ' article →');
    link.href = pick.article;
    result.appendChild(link);
  }
  form.addEventListener('change', render);
  form.addEventListener('submit', function (e) { e.preventDefault(); });
  render();
})();
