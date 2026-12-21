// Relative thumb motion, in a palm coordinate system. Translation, scale and
// rigid wrist rotation cannot count as thumb flexion. Thresholds are practice
// heuristics, not professionally validated sign-language grading criteria.
const sub=(a,b)=>({x:a.x-b.x,y:a.y-b.y,z:a.z-b.z});
const dot=(a,b)=>a.x*b.x+a.y*b.y+a.z*b.z;
const len=a=>Math.hypot(a.x,a.y,a.z);
const unit=a=>{const n=len(a);return n>1e-6?{x:a.x/n,y:a.y/n,z:a.z/n}:null;};
export function palmThumbVector(w){
 const palm=sub(w[9],w[0]),scale=len(palm),y=unit(palm);if(!y)return null;
 const across=sub(w[17],w[5]),along=dot(across,y);
 const x=unit({x:across.x-y.x*along,y:across.y-y.y*along,z:across.z-y.z*along});if(!x)return null;
 const z={x:x.y*y.z-x.z*y.y,y:x.z*y.x-x.x*y.z,z:x.x*y.y-x.y*y.x};
 const tip=sub(w[4],w[2]);return {x:dot(tip,x)/scale,y:dot(tip,y)/scale,z:dot(tip,z)/scale};
}
const isVector=v=>v&&[v.x,v.y,v.z].every(Number.isFinite);
export class ThumbMotion {
 constructor(){this.phase=0;this.cycles=0;this.calibration=[];this.baseline=null;this.pending=null;this.bends=[];this.events=[];this.reason='先竖起大拇指，保持另外四指握拳。';}
 interrupt(){this.pending=null;if(this.phase===0)this.calibration=[];}
 confirm(key,on,t,minimum=70){
  if(!on){this.pending=null;return false;}
  if(!this.pending||this.pending.key!==key||t-this.pending.last>350)this.pending={key,start:t,last:t,count:0};
  this.pending.last=t;this.pending.count++;
  return this.pending.count>=2&&t-this.pending.start>=minimum;
 }
 observe(t,m){
  const fist=m.thanksFist??m.fourFolded,up=m.thanksReady??m.thumbUp;
  if(this.phase===0){
   this.reason=!fist?'先把其余四指自然握拳，只竖起大拇指。':'竖起大拇指稍停一下，正在记录你的起始手形。';
   if(!up){this.calibration=[];this.pending=null;return;}
   if(this.calibration.length&&t-this.calibration.at(-1).t>350)this.calibration=[];
   this.calibration.push({t,ip:m.thumbAngle,mcp:m.thumbMcpAngle,tip:m.thumbLocal});this.calibration=this.calibration.slice(-4);
   if(this.calibration.length>=3&&t-this.calibration[0].t>=160){
    const a=this.calibration,n=a.length,avg=k=>a.reduce((s,v)=>s+v[k],0)/n;
    const tip=a.every(v=>isVector(v.tip))?Object.fromEntries(['x','y','z'].map(k=>[k,a.reduce((s,v)=>s+v.tip[k],0)/n])):null;
    this.baseline={ip:avg('ip'),mcp:avg('mcp'),tip};this.phase=1;this.events.push({name:'起始竖拇指',t});this.pending=null;
    this.reason='起始手形已记录；现在向下弯动拇指（0 / 2 次）。';
   }return;
  }
  const b=this.baseline,ipDrop=b.ip-m.thumbAngle,mcpDrop=b.mcp-m.thumbMcpAngle,angleDrop=Math.max(0,ipDrop,mcpDrop);
  const local=isVector(b.tip)&&isVector(m.thumbLocal),travel=local?len(sub(b.tip,m.thumbLocal)):null,down=local?b.tip.y-m.thumbLocal.y:null;
  // Test each joint against its own baseline: taking min(IP,MCP) masks movement
  // when the other joint already has the smaller angle.
  const bent=fist&&(angleDrop>=20||(local&&down>=.18&&travel>=.24));
  const returned=fist&&ipDrop<12&&mcpDrop<12&&(local?travel<=.14:up);
  this.latest={angleDrop,travel,down};
  if(this.phase===1){
   this.reason=!fist?'另外四指保持握拳，只弯动拇指。':'等待拇指下弯 · 已完成 '+this.cycles+' / 2 次。';
   if(this.confirm('down',bent,t)){this.phase=2;this.peak={angleDrop,travel:travel??0,down:down??0};this.events.push({name:'拇指下弯',t});this.pending=null;this.reason='下弯已识别；把拇指抬回起始位置。';}
  }else if(this.phase===2){
   if(fist){this.peak.angleDrop=Math.max(this.peak.angleDrop,angleDrop);this.peak.travel=Math.max(this.peak.travel,travel??0);this.peak.down=Math.max(this.peak.down,down??0);}
   this.reason=!fist?'另外四指保持握拳，再把拇指抬回。':'下弯已识别；把拇指抬回起始位置（'+this.cycles+' / 2 次）。';
   if(this.confirm('up',returned,t)){this.cycles++;this.bends.push(this.peak);this.events.push({name:'拇指回正，第'+this.cycles+'次',t});this.phase=this.cycles===2?3:1;this.pending=null;this.reason=this.phase===3?'已识别两次完整的拇指下弯与回正。':'第1次已完成；再下弯、抬回一次。';}
  }
 }
}
