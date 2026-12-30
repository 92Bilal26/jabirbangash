import test from 'node:test';
import assert from 'node:assert/strict';
import { searchVideos } from '../src/js/search.js';

test('search matches title, playlist and category',()=>{const v=[{id:'one',title:'Safety lesson',categories:['safety'],playlistNames:['Course A'],publishedAt:'2025-01-01'},{id:'two',title:'Other',categories:['other'],playlistNames:[],publishedAt:'2024-01-01'}];assert.equal(searchVideos(v,{query:'course'}).length,1);assert.equal(searchVideos(v,{query:'safety'}).length,1)});
test('search applies category, watched and date filters',()=>{const v=[{id:'new',title:'n',categories:['training'],publishedAt:'2025-01-01',isShort:false},{id:'old',title:'o',categories:['training'],publishedAt:'2020-01-01',isShort:true}];assert.equal(searchVideos(v,{category:'training',type:'shorts'}).length,1);assert.equal(searchVideos(v,{watched:'watched',state:{history:['new']}})[0].id,'new');assert.equal(searchVideos(v,{sort:'oldest'})[0].id,'old')});
