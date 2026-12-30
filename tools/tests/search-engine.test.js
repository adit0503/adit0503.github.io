const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { Index, snippet } = require('../../js/search-engine.js');

const root = path.join(__dirname, '../..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'js/search-index.json'), 'utf8'));
const index = new Index(data);

test('the index matches the current pages', () => {
  execFileSync('python3', [path.join(root, 'tools/search/build_index.py'), '--check']);
});

test('every result link points at a real page and anchor', () => {
  for (const [page, anchor] of data.passages) {
    const html = fs.readFileSync(path.join(root, data.pages[page][0]), 'utf8');
    if (anchor) assert.ok(html.includes(`id="${anchor}"`), `${data.pages[page][0]}#${anchor}`);
  }
});

const expected = {
  'How do you handle deletes in CDC?': /cdc|kotak/,
  'reconciliation': /sbi|frameworks/,
  'Which projects used Kafka?': /propensity|experience/,
  'How was the 33% cost saving achieved?': /kotak/,
  'XML ingestion into BigQuery': /definity|frameworks|experience/,
  'Where did you study?': /education/,
  'hudi vs iceberg': /hudi|iceberg|kotak|architecture/,
  'shuffle spill': /spark/,
};
for (const [query, url] of Object.entries(expected)) test(`search: ${query}`, () => {
  const results = index.search(query, 3);
  console.log(query, '->', results.map(r => r.url).join(', '));
  assert.match(results[0].url, url);
});

test('nonsense finds nothing', () => assert.equal(index.search('zzqx blorptang').length, 0));
test('snippets contain the matching words', () => {
  const [r] = index.search('reconciliation');
  assert.ok(snippet(r.text, 'reconciliation').parts.some(p => p.hit) || /reconcil/i.test(r.title + r.page));
});
