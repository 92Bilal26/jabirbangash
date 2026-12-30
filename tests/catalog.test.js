import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('catalog JSON is valid with unique video IDs',()=>{const d=JSON.parse(readFileSync(new URL('../data/catalog.json',import.meta.url)));const ids=d.videos.map(v=>v.id);assert.equal(ids.length,new Set(ids).size);assert.ok(ids.every(Boolean))});
