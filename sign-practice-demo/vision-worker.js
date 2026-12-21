let measureFrame;
let hand,face,pose,ready=false;
self.onmessage=async({data})=>{
 if(data.type==='init'){
  try{
   self.postMessage({type:'loading',message:'摄像头已就绪，正在载入识别程序…'});
   const {FilesetResolver,HandLandmarker,FaceLandmarker,PoseLandmarker}=await import('./vendor/vision_bundle.mjs');
   ({measureFrame}=await import('./assessment.mjs?v=20261204-2'));
   const files=await FilesetResolver.forVisionTasks(new URL('./vendor/wasm/',self.location.href).href.replace(/\/$/,''));
   const specs=[['hand_landmarker.task',7819105],['face_landmarker.task',3758596],['pose_landmarker_lite.task',5777746]];
   const expectedTotal=specs.reduce((n,s)=>n+s[1],0);let received=0,lastNotice=0;
   const notice=()=>{if(performance.now()-lastNotice>300||received>=expectedTotal){lastNotice=performance.now();self.postMessage({type:'loading',message:'正在下载识别模型：'+(received/1e6).toFixed(1)+' / '+(expectedTotal/1e6).toFixed(1)+' MB'});}};
   const buffers=Object.fromEntries(await Promise.all(specs.map(async([name,expected])=>{
    const controller=new AbortController();let timer;const reset=()=>{clearTimeout(timer);timer=setTimeout(()=>controller.abort(),60000);};reset();
    try{const r=await fetch(new URL('./models/'+name,self.location.href),{cache:'force-cache',signal:controller.signal});if(!r.ok)throw new Error(name+' HTTP '+r.status);const chunks=[];let length=0;
     if(r.body){const reader=r.body.getReader();while(true){const {done,value}=await reader.read();if(done)break;chunks.push(value);length+=value.length;received+=value.length;reset();notice();}}
     else{const part=new Uint8Array(await r.arrayBuffer());chunks.push(part);length=part.length;received+=length;notice();}
     const buffer=new Uint8Array(length);let offset=0;for(const chunk of chunks){buffer.set(chunk,offset);offset+=chunk.length;}if(length!==expected||buffer[2]!==80||buffer[3]!==75)throw new Error(name+' 模型内容不完整');return [name,buffer];
    }finally{clearTimeout(timer);}
   })));
   const base=name=>({modelAssetBuffer:buffers[name],delegate:'CPU'});
   self.postMessage({type:'loading',message:'模型下载完成，正在初始化手部识别（1/3）；首次需载入运行库…'});
   hand=await HandLandmarker.createFromOptions(files,{baseOptions:base('hand_landmarker.task'),runningMode:'VIDEO',numHands:2,minHandDetectionConfidence:.65,minHandPresenceConfidence:.65,minTrackingConfidence:.65});
   self.postMessage({type:'loading',message:'正在初始化表情识别（2/3）…'});
   face=await FaceLandmarker.createFromOptions(files,{baseOptions:base('face_landmarker.task'),runningMode:'VIDEO',numFaces:2,outputFaceBlendshapes:true,outputFacialTransformationMatrixes:true,minFaceDetectionConfidence:.65,minFacePresenceConfidence:.65,minTrackingConfidence:.65});
   self.postMessage({type:'loading',message:'正在初始化身体位置识别（3/3）…'});
   pose=await PoseLandmarker.createFromOptions(files,{baseOptions:base('pose_landmarker_lite.task'),runningMode:'VIDEO',numPoses:1,minPoseDetectionConfidence:.65,minPosePresenceConfidence:.65,minTrackingConfidence:.65,outputSegmentationMasks:false});
   ready=true;self.postMessage({type:'ready'});
  }catch(error){self.postMessage({type:'error',message:'识别模型加载失败，请检查网络后重试。',detail:String(error)});}
 }else if(data.type==='frame'){
  const frame=data.frame;
  try{if(!ready)throw new Error('Models are not ready');const h=hand.detectForVideo(frame,data.t),f=face.detectForVideo(frame,data.t),p=pose.detectForVideo(frame,data.t);const measurement=measureFrame(h,p,f,data.word);self.postMessage({type:'result',measurement,t:data.t,session:data.session});}
  catch(error){self.postMessage({type:'error',message:'识别运行失败，请重新开启跟练。',detail:String(error),session:data.session});}
  finally{frame?.close();}
 }
};
