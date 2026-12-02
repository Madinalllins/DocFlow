const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

test('suggestion summaries expose source-to-holder mapping', () => {
  const app = fs.readFileSync(path.join(__dirname, '../docflow/static/app.js'), 'utf8');
  assert.match(app, /candidate-mapping/);
  assert.match(app, /candidate-source/);
  assert.match(app, /candidate-arrow/);
  assert.match(app, /candidate-target/);
});
