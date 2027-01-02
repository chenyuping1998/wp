// 重拍設計圖：node shots.mjs <port> → 用 local-sandbox/shot.mjs 開 design.html 逐張截圖，輸出到 D:/AI-work/temp/uibar5/shots
import fs from 'node:fs';import{execFileSync}from'node:child_process';
const U='file:///'+encodeURI(import.meta.dirname.replace(/\\/g,'/'))+'/design.html?view=',w=[1920,1080],t=[1080,1920];
const L=[['1_桌機_暗背景','volt',w],['2_桌機_亮背景','putt',w],['3_桌機_自動播放中','mummy&st=auto',w],['4_直式','mummy&p=1',t],['5_直式_亮背景','putt&p=1',t],['6_按鈕狀態與主題色','states',[1920,1270]],['7_選單與自動播放面板','panels',w],['8_超長金額','volt&st=big',w],['9_直式超長金額','volt&p=1&st=big',t],['10_免費遊戲','mummy&st=fs',w],['11_最小視窗400x225','putt',[400,225]]];
const T='D:/AI-work/temp/uibar5';fs.mkdirSync(T,{recursive:true});
fs.writeFileSync(T+'/s.json',JSON.stringify(L.flatMap(([n,v,size])=>[{size},{go:U+v},{wait:700},{js:'document.fonts.ready.then(()=>[...document.images].length)'},{shot:n}])));
console.log(execFileSync('node',[import.meta.dirname+'/../../local-sandbox/shot.mjs',process.argv[2]||'9455',T+'/s.json',T],{encoding:'utf8'}));
