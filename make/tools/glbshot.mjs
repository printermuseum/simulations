// node glbshot.mjs MODEL.glb OUT.png [front|back|left|right|top|angle]
// PW and CHROME as in tools/shoot.mjs. No server and no network.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const [model,out,view='angle']=process.argv.slice(2);
if(!model||!out) throw Error('glbshot.mjs MODEL.glb OUT.png [view]');
const {chromium}=createRequire((process.env.PW||process.cwd())+'/')('playwright-core');
const browser=await chromium.launch({executablePath:process.env.CHROME||undefined,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const page=await browser.newPage({viewport:{width:1200,height:900}});
 await page.route('**/*',route=>{
   const u=new URL(route.request().url());
   if(u.origin!=='https://mesh.invalid') return route.abort();
   if(u.pathname==='/') return route.fulfill({contentType:'text/html',body:'<body style="margin:0"><script type="module">import * as T from "/three.module.js"; window.T=T;</script></body>'});
   if(!['/three.module.js','/three.core.js'].includes(u.pathname)) return route.abort();
   return route.fulfill({contentType:'text/javascript',body:readFileSync(fileURLToPath(new URL('../../view/lib'+u.pathname,import.meta.url)))});
 });
 await page.goto('https://mesh.invalid/'); await page.waitForFunction('window.T');
 await page.evaluate(({bytes,view})=>{
   const T=window.T,b=new Uint8Array(bytes),dv=new DataView(b.buffer),n=dv.getUint32(12,true),G=JSON.parse(new TextDecoder().decode(b.subarray(20,20+n))),off=28+n;
   const scene=new T.Scene(); scene.background=new T.Color('#eeeeee');
   const materials=(G.materials||[{}]).map(m=>{const p=m.pbrMetallicRoughness||{},c=p.baseColorFactor||[.6,.6,.6,1];return new T.MeshStandardMaterial({color:new T.Color(...c.slice(0,3)),roughness:.6,side:T.DoubleSide,transparent:c[3]<1,opacity:c[3]})});
   function acc(i){const a=G.accessors[i],v=G.bufferViews[a.bufferView],C={5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array}[a.componentType],width={SCALAR:1,VEC3:3}[a.type];if(!C||!width||v.byteStride)throw Error('unsupported preview accessor');return new C(b.buffer.slice(off+(v.byteOffset||0)+(a.byteOffset||0),off+(v.byteOffset||0)+(a.byteOffset||0)+a.count*width*C.BYTES_PER_ELEMENT))}
   const nodes=G.nodes.map(node=>{const group=new T.Group();if(node.matrix){group.matrix.fromArray(node.matrix);group.matrixAutoUpdate=false}else{group.position.fromArray(node.translation||[0,0,0]);group.quaternion.fromArray(node.rotation||[0,0,0,1]);group.scale.fromArray(node.scale||[1,1,1])}if(node.mesh!==undefined)for(const p of G.meshes[node.mesh].primitives){const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(acc(p.attributes.POSITION),3));if(p.indices!==undefined)g.setIndex(new T.BufferAttribute(acc(p.indices),1));g.computeVertexNormals();group.add(new T.Mesh(g,materials[p.material||0]))}return group});
   G.nodes.forEach((n,i)=>(n.children||[]).forEach(c=>nodes[i].add(nodes[c])));for(const i of G.scenes[G.scene||0].nodes)scene.add(nodes[i]);
   const box=new T.Box3().setFromObject(scene),center=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3()).length(),camera=new T.PerspectiveCamera(32,4/3,size/10000,size*20);
   const directions={front:[0,0,1],back:[0,0,-1],left:[-1,0,0],right:[1,0,0],top:[0,1,.001],angle:[1,.7,1]};if(!directions[view])throw Error('unknown view');camera.position.copy(center).add(new T.Vector3(...directions[view]).normalize().multiplyScalar(size*1.9));camera.lookAt(center);
   scene.add(new T.HemisphereLight(0xffffff,0x777777,2));const light=new T.DirectionalLight(0xffffff,2);light.position.copy(camera.position);scene.add(light);
   const renderer=new T.WebGLRenderer({antialias:true});renderer.setSize(1200,900);document.body.append(renderer.domElement);renderer.render(scene,camera);
 },{bytes:[...readFileSync(model)],view});
 await page.screenshot({path:out});
} finally { await browser.close(); }
