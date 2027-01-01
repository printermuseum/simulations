// Use exactly the public viewer's solver, including paired pivots and roll.
import * as THREE from '../view/lib/three.module.js';
import {delta} from '../view/delta.js';
import {sampleCable} from '../view/routes.js';
import {deform} from '../view/belt_direction.mjs';
import {createInterface} from 'node:readline';
for await (const line of createInterface({input:process.stdin})) {
  try {
    const data=JSON.parse(line);
    if(data.belt){console.log(JSON.stringify({points:deform(data.belt,data.points,data.travel)}));continue;}
    if(data.cable) {
      const points=sampleCable(data.cable,data.q,THREE.Vector3,{});
      const length=points.slice(1).reduce((sum,p,i)=>sum+p.distanceTo(points[i]),0);
      if(!Number.isFinite(length) || Math.abs(length-data.cable.length)>.5) throw Error('cable cannot keep its cut length');
      console.log(JSON.stringify({points:points.map(p=>p.toArray())}));continue;
    }
    const {machine,q}=data, j={...Object.fromEntries(Object.keys(machine.axes||{}).map(a=>[a,0])),x:0,y:0,z:0,...q}, turn={};
    const arms=delta(THREE,machine.delta).solve(j,turn).map(m=>m.elements);
    if (![...Object.values(j),...arms.flat()].every(Number.isFinite)) throw Error('unreachable delta pose');
    console.log(JSON.stringify({j,turn,arms}));
  } catch(error) { console.log(JSON.stringify({error:error.message})); }
}
