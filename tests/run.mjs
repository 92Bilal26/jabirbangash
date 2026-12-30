import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {searchVideos} from '../src/js/search.js';

const videos=[{id:'one',title:'Safety lesson',categories:['safety'],playlistNames:['Course A'],publishedAt:'2025-01-01',isShort:false},{id:'two',title:'Other',categories:['other'],playlistNames:[],publishedAt:'2020-01-01',isShort:true}];
assert.equal(searchVideos(videos,{query:'course'}).length,1,'playlist search');
assert.equal(searchVideos(videos,{query:'safety'}).length,1,'category/title search');
assert.equal(searchVideos(videos,{category:'safety',watched:'unwatched',state:{history:[]}}).length,1,'category and watch filter');
assert.equal(searchVideos(videos,{type:'shorts'})[0].id,'two','short filter');
assert.equal(searchVideos(videos,{sort:'oldest'})[0].id,'two','date sort');
const catalog=JSON.parse(readFileSync(new URL('../data/catalog.json',import.meta.url),'utf8'));
const ids=catalog.videos.map(v=>v.id);
assert.equal(ids.length,new Set(ids).size,'unique catalog IDs');
assert.ok(ids.every(Boolean),'nonempty catalog IDs');
for(const file of ['categories.json','overrides.json'])JSON.parse(readFileSync(new URL(`../data/${file}`,import.meta.url),'utf8'));
console.log('Passed: search, category, type, watch status, sorting, and catalog integrity checks.');
