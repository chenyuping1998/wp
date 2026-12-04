const tabs=await (await fetch('http://127.0.0.1:9945/json/list')).json();
const tab=tabs.find(t=>t.url.includes('localhost:3038'));
const ws=new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
const reply=new Promise(r=>ws.onmessage=e=>{const x=JSON.parse(e.data);if(x.id===1)r(x)});
ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:process.argv[2],returnByValue:true}}));
console.log(JSON.stringify(await reply));ws.close();
