import test from 'node:test';import assert from 'node:assert/strict';import{guideGeometry}from'../guide.mjs';
test('固定框基于视频可见区域定位，留边不会导致错位',()=>{const g=guideGeometry(640,480,800,400);assert.equal(g.image.height,400);assert.ok(Math.abs(g.image.width-533.3333)<.01);assert.ok(Math.abs(g.point(.5,.5).x-400)<.001);assert.equal(g.point(.5,.5).y,200);});
test('竖屏取景有左右留边，中心仍与视频一致',()=>{const g=guideGeometry(480,640,400,300);assert.equal(g.image.width,225);assert.equal(g.image.x,87.5);assert.equal(g.point(.5,.5).x,200);assert.equal(g.point(.5,.5).y,150);});
test('固定标定框不依赖人体关键点输入',()=>{const a=guideGeometry(640,480,400,300),b=guideGeometry(640,480,400,300);assert.deepEqual(a.frame,b.frame);assert.equal(a.frame.width,288);assert.equal(a.frame.height,270);});
