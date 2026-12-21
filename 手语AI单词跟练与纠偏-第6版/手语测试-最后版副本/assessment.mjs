import {ThumbMotion,palmThumbVector} from './thumb-motion.mjs?v=20261204-2';
// Auditable practice rules. These are engineering thresholds, not a validated CSL examination.
export const RULE_VERSION = '2026-12-04.2';
export const LIMITS = Object.freeze({handConfidence:.7, poseVisibility:.45, chestRatio:.5, holdMs:160, lossMs:1500, frameGapMs:650, timeoutMs:8000, transitionMs:1500, smile:.35, smileRatio:.4, nodRadians:.10});
export const CONNECTIONS=[[0,1,2,3,4],[0,5,6,7,8],[0,9,10,11,12],[0,13,14,15,16],[0,17,18,19,20],[5,9,13,17]];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const finite=p=>p&&[p.x,p.y,p.z].every(Number.isFinite);
const sub=(a,b)=>({x:a.x-b.x,y:a.y-b.y,z:a.z-b.z});
const norm=p=>Math.hypot(p.x,p.y,p.z);
const distance=(a,b)=>norm(sub(a,b));
export function angle(a,b,c){const u=sub(a,b),v=sub(c,b),d=norm(u)*norm(v);return d>1e-8?Math.acos(clamp((u.x*v.x+u.y*v.y+u.z*v.z)/d,-1,1))*180/Math.PI:0;}
export function projectLandmark(p,vw,vh,boxW,boxH){const scale=Math.min(boxW/vw,boxH/vh);return {x:(boxW-vw*scale)/2+(1-p.x)*vw*scale,y:(boxH-vh*scale)/2+p.y*vh*scale};}
function finger(w,ids){const [a,b,c,d]=ids.map(i=>w[i]);const reach=distance(a,d)/(distance(a,b)+distance(b,c)+distance(c,d)||1);return {extended:reach>.80&&angle(a,b,c)>140&&angle(b,c,d)>130,folded:reach<.80||angle(a,b,c)<125};}
export function bodyContext(pose,face){
 const pl=pose?.landmarks?.[0],fs=face?.faceLandmarks||[];
 const visible=i=>finite(pl?.[i])&&(pl[i].visibility??0)>=LIMITS.poseVisibility;
 const bodyValid=[11,12].every(visible);
 const matrix=face?.facialTransformationMatrixes?.[0]?.data;
 const faceValid=fs.length===1&&matrix?.length===16&&Array.from(matrix).every(Number.isFinite);
 let bodyPoints=null,guideAligned=false,guideHint='标线仅作参考：整只右手清晰入镜即可开始，坐着也能练。';
 if(bodyValid){const midX=(pl[11].x+pl[12].x)/2;bodyPoints={shoulders:[pl[11],pl[12]],hips:[23,24].every(visible)?[pl[23],pl[24]]:null};guideAligned=Math.abs(midX-.5)<.35;guideHint=guideAligned?'双肩可见，无需露腰或贴合标线。':'身体靠近画面边缘；可稍向中心移动，不影响动作计数。';}
 return {bodyValid,faceValid,bodyPoints,guideAligned,guideHint};
}
export function measureFrame(hand,pose,face,word='hello'){
 const h=hand?.landmarks||[],w=hand?.worldLandmarks||[];
 const categories=hand?.handedness||hand?.handednesses||[];
 const context=bodyContext(pose,face);
 const base={valid:false,handValid:false,reason:'未检测到手，请把右手放入画面。',landmarks:[],handCount:h.length,...context};
 if(!h.length)return base;
 const right=categories.map((c,i)=>({c:c?.[0],i})).filter(({c})=>c?.categoryName==='Right'&&c.score>=LIMITS.handConfidence);
 if(right.length!==1)return {...base,reason:right.length>1?'检测到多个右手，请单人练习。':categories[0]?.[0]?.categoryName==='Left'?'当前检测为左手，请换右手；掌心稍转向镜头可帮助识别。':'手部识别不清，请增加光线并避免遮挡。',landmarks:h[0]||[]};
 const i=right[0].i;
 if(h[i]?.length!==21||w[i]?.length!==21||!h[i].every(finite)||!w[i].every(finite))return {...base,reason:'关键点不完整，请调整手部位置。'};
 const p=h[i],world=w[i],palm=distance(world[0],world[9]);
 if(palm<.02||palm>.2||p.some(a=>a.x<=0||a.x>=1||a.y<=0||a.y>=1))return {...base,landmarks:p,reason:'手部太靠边或太远，请将整只手放入画面。'};
 const index=finger(world,[5,6,7,8]),middle=finger(world,[9,10,11,12]),ring=finger(world,[13,14,15,16]),pinky=finger(world,[17,18,19,20]);
 const othersFolded=middle.folded&&ring.folded&&pinky.folded;
 const fourFolded=index.folded&&othersFolded;
 const thumbAngle=angle(world[2],world[3],world[4]);
 const thumbMcpAngle=angle(world[1],world[2],world[3]);
 const foldedCount=[index,middle,ring,pinky].filter(f=>f.folded).length;
 const thanksFist=foldedCount>=3&&![index,middle,ring,pinky].some(f=>f.extended);
 const thumbLocal=palmThumbVector(world);
 const thanksReady=thanksFist&&thumbAngle>140&&thumbMcpAngle>115&&(world[2].y-world[4].y)/palm>.12;
 const thumbUp=thumbAngle>140&&thumbMcpAngle>125&&(world[2].y-world[4].y)/palm>.18&&fourFolded;
 const dir=sub(world[8],world[5]);
 const projectedPalm=Math.hypot(p[9].x-p[0].x,p[9].y-p[0].y);
 const projectedIndex=Math.hypot(p[8].x-p[5].x,p[8].y-p[5].y);
 const pointing=index.extended&&othersFolded&&dir.z/(norm(dir)||1)<-.40&&projectedPalm>.015&&projectedIndex/projectedPalm<1.5;
 const pl=pose?.landmarks?.[0];
 const bodyValid=context.bodyValid;
 let chest=false,shoulderWidth=0;
 if(bodyValid){const shoulderY=(pl[11].y+pl[12].y)/2,midX=(pl[11].x+pl[12].x)/2;shoulderWidth=Math.abs(pl[11].x-pl[12].x);chest=shoulderWidth>.10&&p[9].y>shoulderY-.35*shoulderWidth&&p[9].y<shoulderY+1.8*shoulderWidth&&Math.abs(p[9].x-midX)<shoulderWidth*1.3;}
 const fs=face?.faceLandmarks||[],matrix=face?.facialTransformationMatrixes?.[0]?.data;
 const faceValid=context.faceValid;
 const blend=Object.fromEntries((face?.faceBlendshapes?.[0]?.categories||[]).map(x=>[x.categoryName,x.score]));
 const smile=((blend.mouthSmileLeft||0)+(blend.mouthSmileRight||0))/2;
 const pitch=faceValid?Math.atan2(matrix[6],matrix[10]):null;
 const yaw=faceValid?Math.atan2(-matrix[2],Math.hypot(matrix[0],matrix[1])):null;
 const valid=true;
 return {...context,handCount:h.length,handValid:true,valid,reason:'',landmarks:p,pointing,thumbUp,thanksFist,thanksReady,thumbLocal,fourFolded,othersFolded,indexExtended:index.extended,thumbAngle,thumbMcpAngle,thumbBent:fourFolded&&(thumbAngle<135||thumbMcpAngle<115),chest,bodyValid,faceValid,smile,front:faceValid&&Math.abs(yaw)<.30&&Math.abs(pitch)<.40,pitch,wrist:{x:p[0].x,y:p[0].y},shoulderWidth};
}
export class PracticeAssessment{
 constructor(word){this.word=word;this.thumbMotion=new ThumbMotion();this.started=null;this.last=null;this.lastValid=null;this.phase=0;this.hold=0;this.holdKey='';this.completed=false;this.finished=false;this.firstAt=null;this.transitionAt=null;this.cycles=0;this.bendAngles=[];this.baselineThumb=null;this.basePitch=[];this.nodDown=false;this.nod=false;this.samples=0;this.faceSamples=0;this.bodySamples=0;this.smiles=0;this.fronts=0;this.chests=0;this.goodFolds=0;this.maxDrift=0;this.origin=null;this.events=[];this.invalidMs=0;this.reason='请准备右手';this.observedFrames=0;this.issues={};this.partialPointFrames=0;this.badFoldFrames=0;this.totalResets=0;}
 stable(key,on,dt){if(!on){this.missedHold=(this.missedHold||0)+dt;if(this.missedHold>150){this.hold=0;this.holdKey='';this.holdFrames=0;}return false;}this.missedHold=0;if(this.holdKey!==key){this.holdKey=key;this.hold=0;this.holdFrames=0;}this.hold+=dt;this.holdFrames++;return this.holdFrames>=2&&this.hold>=LIMITS.holdMs;}
 resetSequence(){this.totalResets++;this.thumbMotion=new ThumbMotion();this.phase=0;this.cycles=0;this.hold=0;this.holdKey='';this.firstAt=null;this.transitionAt=null;this.bendAngles=[];this.baselineThumb=null;this.events=[];}
 observe(t,m){if(this.finished)return this.status(t);if(this.started===null)this.started=t;const rawDt=this.last===null?0:t-this.last;if(rawDt<0)return this.status(t);this.last=t;const dt=Math.min(rawDt,180);this.observedFrames++;if(!m?.valid){const reason=m?.reason||'检测数据中断';this.issues[reason]=(this.issues[reason]||0)+1;}if(m?.indexExtended&&!m.pointing)this.partialPointFrames++;if(m?.handValid&&this.phase>0&&!m.fourFolded)this.badFoldFrames++;
 if(t-this.started>=LIMITS.timeoutMs){this.finished=true;this.reason='本次未完成规定动作，不生成分数。可以重新练习。';return this.status(t);}
 if(!m?.valid||rawDt>LIMITS.frameGapMs){this.thumbMotion.interrupt();this.hold=0;this.holdKey='';this.invalidMs+=dt;this.reason=m?.reason||'检测中断，正在重新定位。';if(this.lastValid!==null&&t-this.lastValid>LIMITS.lossMs&&(this.phase>0||this.events.length)){ this.resetSequence();this.reason+=' 动作计数已重置。';}return this.status(t);}
 this.lastValid=t;this.samples++;if(m.bodyValid){this.bodySamples++;this.chests+=m.chest?1:0;}this.goodFolds+=m.fourFolded?1:0;
 if(m.faceValid){this.faceSamples++;this.smiles+=m.smile>=LIMITS.smile?1:0;this.fronts+=m.front?1:0;if(this.basePitch.length<8&&Number.isFinite(m.pitch))this.basePitch.push(m.pitch);else if(Number.isFinite(m.pitch)){const neutral=this.basePitch.reduce((a,b)=>a+b,0)/this.basePitch.length;const delta=m.pitch-neutral;if(Math.abs(delta)>LIMITS.nodRadians&&Math.abs(delta)<.5)this.nodDown=true;if(this.nodDown&&Math.abs(delta)<.05)this.nod=true;}}
 if(!this.origin&&m.wrist)this.origin=m.wrist;if(this.origin&&m.wrist&&m.shoulderWidth>.1)this.maxDrift=Math.max(this.maxDrift,Math.hypot(m.wrist.x-this.origin.x,m.wrist.y-this.origin.y)/m.shoulderWidth);
 if(this.word==='hello'){
  if(this.phase===0){this.reason=m.indexExtended?'已看到食指：请指向镜头，稍斜一点露出指节，其余手指收拢。':'先伸出食指指向镜头，其余手指收拢，稍停约0.2秒。';if(this.stable('point',m.pointing,dt)){this.phase=1;this.firstAt=t;this.events.push({name:'食指前指',t});this.hold=0;this.holdKey='';}}
  else{this.reason='已识别前指；收回食指，竖起大拇指。';if(m.pointing)this.firstAt=t;if(this.stable('thumb',m.thumbUp,dt)){this.phase=2;this.transitionAt=t-this.firstAt;this.events.push({name:'竖起大拇指',t});this.completed=true;this.finished=true;this.reason='已识别前指到竖拇指的完整顺序。';}}
 }else{
  const motion=this.thumbMotion;motion.observe(t,m);this.phase=motion.phase;this.cycles=motion.cycles;this.events=motion.events;this.reason=motion.reason;this.bendAngles=motion.bends.map(b=>b.angleDrop);
  if(motion.phase===3){this.completed=true;this.finished=true;}

 }
 return this.status(t);}
 status(t=this.last||0){return {phase:this.phase,cycles:this.cycles,completed:this.completed,finished:this.finished,reason:this.reason,remaining:Math.max(0,Math.ceil((LIMITS.timeoutMs-(t-(this.started??t)))/1000)),progress:this.word==='hello'?(this.completed?100:this.phase?50:0):(this.completed?100:this.cycles*40+(this.phase===2?20:0)),events:this.events};}
 report(){if(!this.finished||!this.completed||this.samples<4)return {scored:false,score:null,reason:this.reason,events:this.events,ruleVersion:RULE_VERSION,analysis:buildAnalysis(this)};
 const smileRatio=this.smiles/this.faceSamples,frontRatio=this.fronts/this.faceSamples,chestRatio=this.bodySamples?this.chests/this.bodySamples:null;
 const handChecks=this.word==='hello'?[['食指伸直并朝向镜头',true],['前指时其余三指收拢',true],['食指收回、四指握拳',true],['大拇指向上并稳定保持',true]]:[['起始大拇指向上',true],['下弯时其余四指握拳',true],['两次均检测到拇指相对起始手形下弯',this.thumbMotion.bends.length===2&&this.thumbMotion.bends.every(b=>b.angleDrop>=20||(b.down>=.18&&b.travel>=.24))],['每次下弯后拇指回正',true]];
 const motionChecks=this.word==='hello'?[['先前指，后竖拇指',true],['衔接不超过 1.5 秒',this.transitionAt<=LIMITS.transitionMs],['宽松胸前区域占比 ≥50%（仅建议）',this.bodySamples>=3?chestRatio>=LIMITS.chestRatio:null],['腕部位移不超过 0.6 倍肩宽',this.bodySamples>=3?this.maxDrift<=.6:null]]:[['完成两次弯曲往返',this.cycles===2],['四指握拳占比 ≥85%',this.goodFolds/this.samples>=.85],['宽松胸前区域占比 ≥50%（仅建议）',this.bodySamples>=3?chestRatio>=LIMITS.chestRatio:null],['腕部位移不超过 0.6 倍肩宽',this.bodySamples>=3?this.maxDrift<=.6:null]];
 const faceChecks=[['检测到微笑的帧占比 ≥40%',this.faceSamples>=3?smileRatio>=LIMITS.smileRatio:null],this.word==='hello'?['正面朝向镜头占比 ≥80%',this.faceSamples>=3?frontRatio>=.8:null]:['检测到头部俯仰变化后回正',this.faceSamples>=3?this.nod:null]];
 const groups=[handChecks,motionChecks,faceChecks];const checks=groups.flat().map(([label,pass])=>({label,pass,points:pass?10:0}));
 return {scored:true,score:checks.reduce((s,c)=>s+c.points,0),availablePoints:checks.filter(c=>c.pass!==null).length*10,metrics:groups.map(g=>Math.round(100*g.filter(c=>c[1]).length/g.length)),checks,events:this.events,ruleVersion:RULE_VERSION,evidence:{trackedFrames:this.samples,faceFrames:this.faceSamples,smileRatio,frontRatio,chestRatio,transitionMs:this.transitionAt,cycles:this.cycles,bendAngles:this.bendAngles,thumbBends:this.thumbMotion.bends,wristDriftShoulderWidths:this.maxDrift},feedback:checks.filter(c=>c.pass===false).map(c=>c.label),unavailable:checks.filter(c=>c.pass===null).map(c=>c.label),analysis:buildAnalysis(this,checks)};
 }
}

export function buildAnalysis(a,checks=null){
 const pct=v=>Math.round(v*100)+'%';const smile=a.faceSamples?a.smiles/a.faceSamples:0,front=a.faceSamples?a.fronts/a.faceSamples:0,chest=a.bodySamples?a.chests/a.bodySamples:0;
 const hadPoint=a.events.some(e=>e.name==='食指前指'),hadUp=a.events.some(e=>e.name==='竖起大拇指'||e.name==='起始竖拇指');
 const dominant=Object.entries(a.issues).sort((x,y)=>y[1]-x[1])[0];
 if(!checks){
  const evidence=a.samples>0;
  return {level:'证据不足，暂不能判断标准程度',items:[
   {title:'动作阶段',state:'incomplete',observed:a.word==='hello'?(hadPoint?'已确认食指前指，尚未确认稳定竖拇指。':'尚未确认完整的食指前指阶段。'):'已确认 '+a.cycles+' 次完整弯曲往返，目标为 2 次。',reason:!evidence?'缺少清晰、连续的右手关键点画面；身体和面部不再阻挡动作计数。':a.word==='hello'?(hadPoint?'没有取得下一手形持续保持的证据。':a.partialPointFrames?'检测到伸食指，但前指方向未通过透视与方向检查。':'前指手形或保持时长没有通过检查。'):hadUp?'弯曲幅度、四指握拳或回正阶段尚未全部通过检查。':'尚未取得起始竖拇指的有效证据。',advice:a.word==='hello'?'食指朝镜头稍停约0.2秒，再收回食指竖拇指；避免遮挡指尖。':'先稳定竖拇指，再下弯、回正两次，起始竖拇指稍停一下，等提示下弯后再弯动；回正后才计一次。'},
   {title:'画面与追踪',state:'unknown',observed:'有效检测帧 '+a.samples+' / '+a.observedFrames+'；追踪中断后重置 '+a.totalResets+' 次。',reason:dominant?dominant[0]:'本次尚未获得足够的完整动作证据。',advice:dominant&&dominant[0].includes('多只手')?'当前词条为单右手，请暂时将左手移出画面。':'保持光线均匀，整只右手入镜；无需露腰或对齐标线。'}]};
 }
 const shapeGood=checks.slice(0,4).every(c=>c.pass),motionGood=checks.slice(4,6).every(c=>c.pass)&&checks[7].pass,positionGood=checks[6].pass,expressionGood=checks.slice(8).every(c=>c.pass);
 const score=checks.reduce((n,c)=>n+c.points,0);
 return {level:checks.some(c=>c.pass===null)?'动作已完成，部分辅助项未取得证据':score>=90?'较符合当前练习规则':score>=70?'动作已完成，部分细节待改善':'动作已完成，多项细节待改善',items:[
  {title:'手形标准程度',state:shapeGood?'pass':'improve',observed:checks.slice(0,4).filter(c=>c.pass).length+' / 4 个手形检查项通过。',reason:shapeGood?'已检测到规定手形和稳定保持。':checks.slice(0,4).filter(c=>!c.pass).map(c=>c.label).join('；'),advice:shapeGood?'保持当前手形，注意手指不要互相遮挡。':'竖拇指时将其余四指自然握拳，弯曲时保持拳形。'},
  {title:'动作轨迹与连贯性',state:checks[7].pass===null?'unknown':motionGood?'pass':'improve',observed:a.word==='hello'?'前指到竖拇指衔接 '+Math.round(a.transitionAt)+' ms；腕部位移 '+(a.bodySamples>=3?a.maxDrift.toFixed(2)+' 倍肩宽。':'未检测（缺少肩宽数据）。'):'已检测 '+a.cycles+' 次弯曲；角度变化 '+a.bendAngles.map(x=>Math.round(x)+'°').join('、')+'；拇指相对手掌移动 '+a.thumbMotion.bends.map(b=>b.travel.toFixed(2)+' 倍掌长').join('、')+'；腕部位移 '+(a.bodySamples>=3?a.maxDrift.toFixed(2)+' 倍肩宽。':'未检测（缺少肩宽数据）。'),reason:checks[7].pass===null?'动作顺序已确认，缺少肩宽证据，腕部稳定性未评分。':motionGood?'动作顺序、次数和稳定性达到本页规则。':checks.filter((c,i)=>[4,5,7].includes(i)&&!c.pass).map(c=>c.label).join('；')+'，本次未达到。',advice:a.word==='hello'?'在完成前指后连贯切换到竖拇指，减少停顿与整只手的大幅移动。':'主要弯动拇指，四指和手腕尽量稳定；每次下弯后回正，再做下一次。'},
  {title:'身体与手部位置',state:checks[6].pass===null?'unknown':positionGood?'pass':'improve',observed:checks[6].pass===null?'未获取足够身体数据，位置项未评分。':'有效画面中，右手位于胸前的比例为 '+pct(chest)+'；建议至少50%。',reason:checks[6].pass===null?'位置证据不足，不判定动作错误。':positionGood?'手部位置多数时间处于身体相对胸前区域。':'部分有效画面中的手部位置偏离胸前，低于50%的建议范围（不阻挡动作计数）。',advice:'无需对齐标线，右手自然放在胸前，避免抬到脸前或放得过低。'},
  {title:'表情与头部配合',state:a.faceSamples<3?'unknown':expressionGood?'pass':'improve',observed:a.faceSamples<3?'面部证据不足，表情项未评分。':'微笑检测占比 '+pct(smile)+'（要求40%）；'+(a.word==='hello'?'正面朝向占比 '+pct(front)+'（要求80%）。':a.nod?'已检测头部俯仰后回正。':'未检测到头部俯仰后回正。'),reason:a.faceSamples<3?'未取得足够面部数据，不判定表情错误。':expressionGood?'微笑和头部配合达到本页检查阈值。':checks.slice(8).filter(c=>!c.pass).map(c=>c.label).join('；')+'，本次未检测达标。',advice:a.word==='hello'?'放松表情并微笑，脸部朝向镜头；正面朝向检测不能代替真实眼神接触判断。':'动作过程中保持微笑，并轻轻点头后回正；避免幅度过大。'}]};
}
