import assert from 'node:assert/strict';
import { REPORT_FORMATS, REPORT_NEEDS_PROJECT, REPORT_TYPES, reportGenerateBody } from './generate-body.ts';

assert.equal(reportGenerateBody('  ', 'feasibility', 'pdf'), null);
assert.equal(reportGenerateBody('p1', 'market-outlook', 'pdf'), null);
assert.equal(reportGenerateBody('p1', 'feasibility', 'pptx'), null);
assert.deepEqual(reportGenerateBody(' p1 ', 'investment', 'docx'), {
  project_id: 'p1',
  report_type: 'investment',
  format: 'docx',
});
assert.deepEqual(REPORT_TYPES.map((item) => item.value), ['feasibility', 'investment', 'compliance', 'esg']);
assert.deepEqual(REPORT_FORMATS.map((item) => item.value), ['pdf', 'docx']);
assert.equal(/\d/.test(REPORT_NEEDS_PROJECT), false);

console.log('generate-body ok');
