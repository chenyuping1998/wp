import assert from 'node:assert/strict';
import {getBoardSymbolTop,getExpansionPreview} from '../src/game/expansionPreview.ts';
const size=140,padding=[{name:'L5'},{name:'P'},{name:'S'},{name:'W'},{name:'H2'},{name:'L1'}];
// Every newly exposed point must be covered, including partial cells and two
// or three rows earned at once. Visible paying cells retain their coordinates.
for(const sourceRows of [4,5,6])for(let offset=0;offset<=(7-sourceRows)*size;offset+=7){
 const preview=getExpansionPreview(offset,size,2,padding,['L5']);
 assert.ok(preview.every(c=>['H2','L1'].includes(c.rawSymbol.name)),'Preview invented a special or removed symbol');
 const centers=[-size/2,...preview.map(c=>c.y)].filter(y=>y>=getBoardSymbolTop(offset,size));
 for(let y=-offset+.5;y<0;y+=3)assert.ok(centers.some(c=>y>=c-size/2&&y<c+size/2),`Empty expansion cell at ${sourceRows},${offset},${y}`);
 assert.equal(getExpansionPreview(0,size,0,padding,[]).length,0,'Preview survived authoritative reveal');
}
assert.equal(getExpansionPreview(140,size,0,padding,[]).length,0,'Duplicated the existing top padding');
assert.equal(getExpansionPreview(280,size,0,[],[])[0].rawSymbol.name,'H1');
assert.deepEqual(padding,[{name:'L5'},{name:'P'},{name:'S'},{name:'W'},{name:'H2'},{name:'L1'}],'Modified a source strip');
console.log('OK: expanded rows stay filled at partial/full heights, native padding is not duplicated, books/strips unchanged');
