// Hand visibility starts practice; alignment is guidance, never a prerequisite.
export class Preparation {
 constructor(){this.last=null;this.elapsed=0;this.lastReady=null;}
 update(t,m){const dt=this.last===null?0:t-this.last;this.last=t;
  if(dt<0||dt>650){this.elapsed=0;this.lastReady=null;}
  if(!m?.valid){if(this.lastReady===null||t-this.lastReady>500){this.elapsed=0;this.lastReady=null;}return {start:false,seconds:1,ready:false,message:m?.reason||'请把整只右手放入画面，无需对齐身体标线。'};}
  if(this.lastReady!==null&&dt>=0&&dt<=650)this.elapsed+=dt;
  this.lastReady=t;
  return {start:this.elapsed>=1000,seconds:Math.max(0,Math.ceil((1000-this.elapsed)/1000)),ready:true};
 }
}
