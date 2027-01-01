import assert from 'node:assert/strict';
import * as THREE from '../view/lib/three.module.js';
import {sampleCable} from '../view/routes.js';
import {line} from '../view/cable.js';
import {delta} from '../view/delta.js';
import {panels} from '../view/panels.mjs';
import {wrapStyle} from '../view/wrap.js';
const old={by:'x',by2:'z',at:[0,10],at2:[0,20],lines2:[[[[0,0,0],[0,1,0]],[[10,0,0],[10,1,0]]],[[[0,0,20],[0,1,20]],[[10,0,20],[10,1,20]]]]};
for(const x of [-1,0,5,10,12]) for(const z of [-1,0,7,20,22]){
 const expected=line(old,{x,z});
 assert.deepEqual(sampleCable(old,{x,z},THREE.Vector3,{}).map(p=>p.toArray()),expected);
 const grid={grid:[{by:'z',at:old.at2},{by:'x',at:old.at}],lines:old.lines2};
 assert.deepEqual(sampleCable(grid,{x,z},THREE.Vector3,{}).map(p=>p.toArray()),expected);
}
const towers=[0,120,240].map((a,i)=>{const x=40*Math.cos(a*Math.PI/180),y=40*Math.sin(a*Math.PI/180);return {axis:'abc'[i],vector:[x,y,Math.sqrt(10000-1600)],feet:[[0,0,0],[1,0,0]]}});
const solver=delta(THREE,{towers,rod:100,radius:20,home:50,deg_per_mm:4});
const pose={x:3,y:4,z:10},turn={};const arms=solver.solve(pose,turn);
assert.equal(arms.length,6);
for(const [i,t] of towers.entries()){
 assert.ok(Number.isFinite(pose[t.axis]));assert.equal(turn[t.axis],pose[t.axis]*4);
 assert.ok(Math.abs(Math.hypot(t.vector[0]-3,t.vector[1]-4,pose[t.axis]+t.vector[2]-10)-100)<1e-10);
}
const elements=[];globalThis.document={createElement:tag=>({tag,children:[],append(...c){this.children.push(...c)},setAttribute(){}})};
const box={append(e){elements.push(e)}},group=new THREE.Group();group.add(new THREE.Mesh());let draws=0;
panels(THREE,[{label:'Lid',by:'lid',max:90,unit:'°',axis:[0,0,1],at:[0,0,0]}],[{by:'lid',o:group}],box,()=>draws++);
const slider=elements[0].children[1];slider.value=90;slider.oninput();
const p=new THREE.Vector3(1,0,0).applyMatrix4(group.children[0].matrix);assert.ok(p.distanceTo(new THREE.Vector3(0,1,0))<1e-10);assert.equal(draws,2);
assert.equal(wrapStyle({pitch:8,gap:2,colours:['red','blue']}).gap,.25);
assert.throws(()=>wrapStyle({pitch:2,gap:3,colours:['red']}));
console.log('legacy and grid cables, delta rods, panel rotation and wrap specification passed');
const {direction,deform}=await import('../view/belt_direction.mjs');
const belt={dir:[.5,Math.sqrt(3)/2,0],across_dir:[0,0,1],ends:[[-.1,.1]],pitch:2.032};
const displaced=deform(belt,[[0,0,0],[5,5,0]],4);
assert.deepEqual(displaced[0],[2,2*Math.sqrt(3),0]);assert.deepEqual(displaced[1],[5,5,0]);
assert.throws(()=>direction({...belt,across_dir:belt.dir}));
console.log('angled belt clamps and non-GT2 pitch passed');
