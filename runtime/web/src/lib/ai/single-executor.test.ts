import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const dir = join(import.meta.dirname, '.');
const tools = readFileSync(join(dir, 'tools.ts'), 'utf8');
const executor = readFileSync(join(dir, 'tool-executor.ts'), 'utf8');

assert.equal(tools.includes('export async function executeTool'), false);
assert.equal(executor.includes('export async function executeTool'), true);
assert.equal(tools.includes('export const AI_TOOLS'), true);

console.log('single-executor ok');
