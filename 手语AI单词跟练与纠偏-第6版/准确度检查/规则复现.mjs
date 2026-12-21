// 运行 node 规则复现.mjs。仅输入模拟测量和合成关键点，不启用摄像头。
import {PracticeAssessment, measureFrame} from '../手语测试-最后版副本/assessment.mjs';
const up={valid:true,handValid:true,thumbUp:true,fourFolded:true,thanksReady:true,thanksFist:true,thumbAngle:170,thumbMcpAngle:150,thumbLocal:{x:0,y:1,z:0},bodyValid:true,faceValid:true,pitch:0,smile:.5,front:true,chest:true,wrist:{x:.5,y:.5},shoulderWidth:.3};
const point={...up,thumbUp:false,pointing:true,fourFolded:false,thanksReady:false,thanksFist:false};
const down={...up,thumbUp:false,thanksReady:false,thumbAngle:140,thumbLocal:{x:0,y:.7,z:.15}};
function run(word,seq,dt=100){
 const a=new PracticeAssessment(word);
 seq.forEach((m,i)=>a.observe(i*dt,m));return a;
}
const times=(m,n)=>Array(n).fill(m);
for(const fps of [5,10,15,18,19,20,25,30]){
 const seq=Array.from({length:fps*3},(_,i)=>[1,3].includes(Math.floor(2*i/fps))?down:up);
 const a=run('thanks',seq,1000/fps);
 console.log(fps+' fps 同一合成动作',a.events[0]?.t??'未校准',a.cycles+' 次');
}
const a=run('hello',[...times(point,3),up,up]);
console.log('仅两帧竖拇指，首尾相隔100ms',a.completed,a.report().score);
const b=run('hello',[...times(point,3),...times({...up,thumbUp:false},40),up,up]);
console.log('中间连续4秒无目标手形',b.completed,b.report().score,b.transitionAt);
function thanks(pitch=0,bend=down,patch={}){
 const seq=[...times(up,8),{...up,pitch},up,bend,bend,up,up,bend,bend,up,up];
 return run('thanks',seq.map(m=>({...m,...patch}))).report();
}
for(const pitch of [0,.16,-.16])console.log('单帧俯仰',pitch,'得分',thanks(pitch).score);
const loose=thanks(.16,down,{fourFolded:false});
console.log('四指均收拢帧数为0，宽松拳形通过',loose.score,loose.checks[1],loose.checks[5]);
const side=thanks(0,{...down,thumbLocal:{x:.3,y:1,z:0}});
console.log('仅横移并伴关节角变化，无掌内下移',side.evidence?.cycles,side.evidence?.thumbBends);
const lost=run('hello',[...times({...point,smile:0,chest:false,wrist:{x:.2,y:.5}},10),...times({valid:false},17),...times(point,3),up,up]);
console.log('丢手后重做',lost.totalResets,'次重置',lost.report().score,'保留帧数',lost.samples,'对照',a.report().score);
const v=(x,y,z=0)=>({x,y,z,visibility:1});
function geo(width,height,tilt=0){
 const w=Array.from({length:21},()=>v(0,0)); w[0]=v(0,.10);w[1]=v(-.04,.065);w[2]=v(-.055,.03);w[3]=v(-.06,-.005);w[4]=v(-.065,-.04);
 for(const [j,x] of [[5,-.025],[9,0],[13,.025],[17,.045]]){w[j]=v(x,.04);w[j+1]=v(x,.015);w[j+2]=v(x,.02,-.015);w[j+3]=v(x,.045,-.02)}
 if(tilt)for(let i=1;i<=3;i++)w[5+i]=v(-.025+.025*i*Math.sin(tilt*Math.PI/180),.04,-.025*i*Math.cos(tilt*Math.PI/180));
 const h=w.map(p=>v(.5+p.x*500/width,.4+(p.y-.04)*500/height,p.z));
 const pose=Array.from({length:33},()=>v(.5,.4));pose[11]=v(.5+80/width,.4+48/height);pose[12]=v(.5-80/width,.4+48/height);
 return measureFrame({landmarks:[h],worldLandmarks:[w],handedness:[[{categoryName:'Right',score:.99}]]},{landmarks:[pose]},{});
}
for(const [x,y] of [[640,640],[640,480],[640,360],[360,640]])console.log(x,y,'肩宽160px，掌心高于肩线48px',geo(x,y).chest);
for(const angle of [45,60,65,67])console.log('食指偏离镜头轴',angle,geo(640,480,angle).pointing);
