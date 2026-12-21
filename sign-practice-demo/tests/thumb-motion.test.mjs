import test from 'node:test';
import assert from 'node:assert/strict';
import {ThumbMotion,palmThumbVector} from '../thumb-motion.mjs';
import {measureFrame,PracticeAssessment} from '../assessment.mjs';
const up={thanksReady:true,thanksFist:true,thumbAngle:175,thumbMcpAngle:130,thumbLocal:{x:0,y:1,z:0}};
function driver(){const a=new ThumbMotion();let t=0;return {a,feed(m,n=3,dt=100){for(let i=0;i<n;i++){a.observe(t,m);t+=dt;}}};}
const bend={...up,thanksReady:false,thumbAngle:148,thumbLocal:{x:0,y:.8,z:.15}};
test('较小的MCP角度不变，IP弯动27度仍可计数，不必低于135度',()=>{const d=driver();d.feed(up);for(let i=0;i<2;i++){d.feed(bend,2);d.feed(up,2);}assert.equal(d.a.cycles,2);assert.equal(d.a.bends[0].angleDrop,27);});
test('两关节角度变化小但指尖相对手掌明显下移，也可计数',()=>{const d=driver();d.feed(up);for(let i=0;i<2;i++){d.feed({...up,thanksReady:false,thumbLocal:{x:0,y:.65,z:.35}},2);d.feed(up,2);}assert.equal(d.a.cycles,2);assert.equal(d.a.bends[0].angleDrop,0);assert.ok(d.a.bends[0].travel>.4);});
test('一次下弯后一直弯着不能重复计数',()=>{const d=driver();d.feed(up);d.feed(bend,30);assert.equal(d.a.cycles,0);d.feed(up,2);assert.equal(d.a.cycles,1);d.feed(up,20);assert.equal(d.a.cycles,1);});
test('抖动与单帧尖峰均不能算下弯',()=>{const d=driver();d.feed(up);for(let i=0;i<10;i++){d.feed({...up,thumbAngle:168,thumbLocal:{x:0,y:.93,z:.03}},2);d.feed(bend,1);d.feed(up,2);}assert.equal(d.a.cycles,0);assert.equal(d.a.phase,1);});
test('整只手横向移动的相对信号不能算下弯',()=>{const d=driver();d.feed(up);d.feed({...up,thumbLocal:{x:.5,y:1,z:0}},3);d.feed(up,3);assert.equal(d.a.cycles,0);});
test('弯动其他手指、拇指未动不计数',()=>{const d=driver();d.feed(up);d.feed({...up,thanksFist:false},5);d.feed(up,5);assert.equal(d.a.cycles,0);});
test('追踪间断前后一帧不能拼成稳定下弯',()=>{const d=driver();d.feed(up);d.feed(bend,1);d.a.interrupt();d.feed(bend,1);d.feed(up,3);assert.equal(d.a.cycles,0);});
const point=(x,y,z=0)=>({x,y,z});
function handPoints(){const w=Array.from({length:21},()=>point(0,0));w[0]=point(0,.10);w[1]=point(-.04,.065);w[2]=point(-.055,.03);w[3]=point(-.06,-.005);w[4]=point(-.065,-.04);for(const [b,x] of [[5,-.025],[9,0],[13,.025],[17,.045]]){w[b]=point(x,.04);w[b+1]=point(x,.015);w[b+2]=point(x,.02,-.015);w[b+3]=point(x,.045,-.02);}return w;}
const rot=(p,a)=>({x:p.x,y:p.y*Math.cos(a)-p.z*Math.sin(a),z:p.y*Math.sin(a)+p.z*Math.cos(a)});
function measured(w){const h=w.map(v=>({x:.45+v.x,y:.45+v.y,z:v.z}));return measureFrame({landmarks:[h],worldLandmarks:[w],handedness:[[{categoryName:'Right',score:.99}]]},{},{},'thanks');}
test('掌内坐标抵消整体平移、缩放、旋转',()=>{const w=handPoints(),base=palmThumbVector(w);for(const a of [.4,1.2,2.1]){const next=palmThumbVector(w.map(p=>{const q=rot(p,a);return {x:q.x*1.4+.3,y:q.y*1.4-.2,z:q.z*1.4+.5};}));for(const k of ['x','y','z'])assert.ok(Math.abs(base[k]-next[k])<1e-9);}});
test('原始21点端到端：拇指根部带动下弯、IP/MCP夹角不变，仍完成两次',()=>{const w=handPoints(),base=measured(w),bent=w.map(p=>({...p}));for(const i of [1,2,3,4]){const p=w[i],origin=w[1],q=rot({x:p.x-origin.x,y:p.y-origin.y,z:p.z-origin.z},1.1);bent[i]={x:q.x+origin.x,y:q.y+origin.y,z:q.z+origin.z};}const down=measured(bent);assert.equal(base.thanksReady,true);assert.ok(Math.abs(base.thumbAngle-down.thumbAngle)<.001);assert.ok(Math.abs(base.thumbMcpAngle-down.thumbMcpAngle)<.001);const a=new PracticeAssessment('thanks');let t=0;for(const m of [base,base,base,down,down,base,base,down,down,base,base]){a.observe(t,m);t+=100;}assert.equal(a.completed,true);assert.equal(a.report().scored,true);assert.equal(a.cycles,2);assert.equal(a.report().checks[2].pass,true);});
test('原始21点：只转动手腕、移动整只手不计弯曲',()=>{const w=handPoints(),a=new PracticeAssessment('thanks');let t=0;for(let i=0;i<40;i++){const angle=i<3?0:Math.sin(i*.6)*.8;const m=measured(w.map(p=>{const q=rot(p,angle);return {x:q.x+.02*Math.sin(i),y:q.y,z:q.z};}));a.observe(t,m);t+=100;}assert.equal(a.cycles,0);assert.equal(a.completed,false);});
