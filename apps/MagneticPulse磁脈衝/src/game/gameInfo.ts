import {stateUrlDerived} from 'state-shared';
import config from './config';
import assets from './assets';
import {socialTerms} from './socialTerms';

export function createGameInfo(){
 const T=socialTerms();
 const zh=stateUrlDerived.lang()==='zh'&&!T.social;
 const pick=(en:string,cn:string)=>zh?cn:en;
 const {trigger,spins,retrigger,retriggerSpins,maxSpins}=config.freeSpins;
 const meterCap=config.pulse.meterCap;
 const labels={
  H1:['Reactor core','反應爐核心'],H2:['Ceramic switch','陶瓷開關'],H3:['Gyroscope','陀螺'],H4:['Turbine','葉輪'],
  L1:['Fuse','熔絲'],L2:['Gear','齒輪'],L3:['C-clamp','C 夾'],L4:['Resistor','電阻'],
 };
 const tiers=[8,10,12],tierLabels=['8–9','10–11','12+'];
 const entries=config.symbols as unknown as Record<string,{paytable:Record<string,number>[]|null}>;
 const symbols=Object.entries(labels).map(([name,label])=>({
  label:pick(label[0],label[1]),src:assets['mg'+name as keyof typeof assets].src,
  values:tiers.map(n=>entries[name].paytable?.find(p=>n in p)?.[n]??0),
 }));
 const sections=[
  {src:assets.mgH1.src,title:pick('Match 8+','8 個成組'),body:pick(
   'Matching symbols pay anywhere. Winners clear, then new symbols drop.',
   '全盤 8 個以上同款給分，得分圖清除後補牌。')},
  {src:assets.mgP.src,title:pick('Magnetic Pulse','磁脈衝'),body:pick(
   'The core punches low symbols. The first punch adds across a row. The second multiplies down a column and doubles the add at the crossing. Add first, then multiply. Later wins use the new meter.',
   '臨界芯讓角色對低獎出拳。第一拳橫排加值，第二拳直欄乘算並把交會格加值翻倍。先加後乘，後續得分套用新倍率。'),
   example:pick('Example starting at ×1','從 ×1 起算的例子')},
  {src:assets.mgP.src,title:pick('Special punches','特殊拳型'),body:pick(
   'Echo triples the crossing add. Arc jumps to the nearest low symbol outside both lines and collects an extra multiplier. In Free Spins, Overload raises the nearest column multiplier by one step (×2 to ×3, or ×3 to ×4).',
   '回震拳把交會格的加值變成三倍。電弧拳跳到十字外最近的低獎圖，多收一格乘數。免費遊戲的過載拳會將同欄最近的乘數提高一階（×2 變 ×3，或 ×3 變 ×4）。')},
  {src:assets.mgS.src,title:pick('Free spins','免費遊戲'),body:pick(
   `${trigger}+ beacons start ${spins} spins. ${retrigger}+ add ${retriggerSpins}, up to ${maxSpins} spins. The meter carries, up to ×${meterCap}.`,
   `${trigger} 個以上訊標開 ${spins} 轉，${retrigger} 個以上續 ${retriggerSpins} 轉，最多 ${maxSpins} 轉。倍率跨轉保留，最高 ×${meterCap}。`)},
 ];
 const rtp=(value:number)=>(value*100).toFixed(2)+'%';
 const max=(value:number)=>new Intl.NumberFormat(zh?'zh-TW':'en-US').format(value)+'×';
 const base=config.betModes.base;
 const modeLabels={
  base:pick('Base game','主遊戲'),bonus:pick('Free Spins','免費遊戲'),
  super:pick('Super Free Spins','超級免費遊戲'),ultra:pick('Ultra Free Spins','極限免費遊戲'),
  charge:pick('Magnetic Charge','磁能啟用'),overdrive:pick('Magnetic Overdrive','超載啟用'),
 };
 const modes=(Object.keys(config.betModes) as (keyof typeof config.betModes)[]).map(key=>{
  const mode=config.betModes[key];
  const detail=mode.buyBonus
   ? pick(`${mode.startSpins} spins, start ×${mode.startMeter}`,`${mode.startSpins} 轉，起始 ×${mode.startMeter}`)
   : key==='overdrive'?pick('Pulse Core and stronger pulses','臨界芯與強化脈衝')
    : mode.activation?pick('Pulse Core every spin','每轉落下臨界芯'):'';
  return {label:modeLabels[key],detail,entry:mode.cost};
 });
 // Front of the info page: hero card, three-step quick guide, and the punch types as chips.
 const hero={bg:assets.mgBgBase.src,cast:assets.mgBgBase.src.replace(/reactor-deck\.webp$/,'operator-ready.webp'),tagline:pick('Charge · Punch · Multiply','蓄能 · 出拳 · 加乘')};
 const quickLabel=pick('Quick guide','三步上手');
 const jumpLabel=pick('Jump to','快速跳轉');
 const quick=[
  {src:assets.mgL1.src,title:pick('Match 8+','8 個以上消除'),text:pick('Same symbol anywhere. Wins break and refill.','同圖任意位置，得分後消除補牌。')},
  {src:assets.mgP.src,title:pick('Punch the meter','出拳加倍率'),text:pick('First punch adds, second multiplies.','第一拳加值，第二拳乘算。')},
  {src:assets.mgS.src,title:pick('Free Spins','免費遊戲'),text:pick(`${trigger}+ beacons = ${spins} spins. Meter carries.`,`${trigger} 個訊標 = ${spins} 轉，倍率保留。`)},
 ];
 const chips:Record<number,{label:string;color:string}[]>={
  1:[{label:pick('Warm +','暖拳 +'),color:'#ffaa37'},{label:pick('Cold ×','冷拳 ×'),color:'#61ecff'},{label:pick('Echo','回震'),color:'#f3aaff'},{label:pick('Arc','電弧'),color:'#90ffe6'},{label:pick('Overload','過載'),color:'#ffca84'}],
 };
 return {
  hero,quick,quickLabel,jumpLabel,chips,
  title:'MAGNETIC PULSE',rulesLabel:pick('Game rules','遊戲說明'),
  tableLabel:T.social?'Win table':pick('Pay table','賠率表'),navLabel:pick('Game information','遊戲資訊'),
  closeLabel:pick('Close information','關閉資訊'),boardLabel:pick('Board','盤面'),board:'6 × 5',
  rtp:rtp(base.rtp),max:max(base.max_win),maxLabel:pick('Maximum result','最高結果'),
  multipleNote:pick('Pay-table and maximum results use multiples of the base amount.','賠率表與最高結果以基本金額的倍數表示。'),
  symbolLabel:pick('Symbol','獎圖'),tierLabels,symbols,sections,modes,
  modesLabel:pick('Game modes','遊戲模式'),modeLabel:pick('Mode','模式'),entryLabel:pick('Entry multiple','入場倍數'),
 };
}
