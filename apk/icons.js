const {chromium}=require('playwright');
const V={gukgi:['국기','#111111'],gukjing:['국징','#1d4ed8'],jocheo:['조처','#dc2626'],sodeuk:['소득','#059669'],beobin:['법인','#6d28d9'],bugase:['부가','#0284c7'],gukjo:['국조','#db2777']};
(async()=>{const b=await chromium.launch();
for(const s in V){const [t,c]=V[s];
 for(const [name,size,html] of [
  ['fg',432,`<div style="width:432px;height:432px;display:flex;align-items:center;justify-content:center;font:700 132px 'Noto Sans KR';color:#fff;letter-spacing:-4px">${t}</div>`],
  ['legacy',192,`<div style="width:192px;height:192px;border-radius:40px;background:${c};display:flex;align-items:center;justify-content:center;font:700 78px 'Noto Sans KR';color:#fff;letter-spacing:-2px">${t}</div>`],
  ['preview',256,`<div style="width:256px;height:256px;border-radius:60px;background:${c};display:flex;align-items:center;justify-content:center;font:700 104px 'Noto Sans KR';color:#fff;letter-spacing:-3px">${t}</div>`]]){
  const p=await b.newPage({viewport:{width:size,height:size}});
  await p.setContent(`<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@700&display=swap" rel="stylesheet"><body style="margin:0;background:transparent">${html}</body>`);
  await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
  await p.screenshot({path:`ic_${s}_${name}.png`,omitBackground:true});await p.close();}
 console.log(s,c);}
await b.close()})();
