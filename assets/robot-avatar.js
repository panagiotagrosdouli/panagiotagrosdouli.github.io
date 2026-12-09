// Procedural 3D avatar, not a physical digital twin. Three.js is pinned.
(async()=>{const host=document.getElementById('avatar3d'),fallback=document.getElementById('stage'),status=document.getElementById('render-status');
try{
const T=await import('https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js');
const renderer=new T.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.2;renderer.outputColorSpace=T.SRGBColorSpace;
host.appendChild(renderer.domElement);const scene=new T.Scene();scene.background=new T.Color(0x0b1421);scene.fog=new T.Fog(0x0b1421,10,26);
const camera=new T.PerspectiveCamera(36,1,.1,60);camera.position.set(6,4.2,8.5);camera.lookAt(0,2,0);
scene.add(new T.HemisphereLight(0xc5e8ff,0x243547,2.1));const key=new T.DirectionalLight(0xe5f2ff,3.8);key.position.set(4,8,5);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-5;key.shadow.camera.right=5;key.shadow.camera.top=5;key.shadow.camera.bottom=-5;scene.add(key);const rim=new T.PointLight(0x58efe0,35,18);rim.position.set(-4,3,-3);scene.add(rim);
const metal=new T.MeshStandardMaterial({color:0xbfcbd5,metalness:.64,roughness:.31}),dark=new T.MeshStandardMaterial({color:0x142331,metalness:.45,roughness:.35}),joint=new T.MeshStandardMaterial({color:0x647b92,metalness:.7,roughness:.31}),glow=new T.MeshStandardMaterial({color:0x8fffee,emissive:0x45d9cd,emissiveIntensity:2,roughness:.25}),accent=new T.MeshStandardMaterial({color:0x2a8b86,metalness:.45,roughness:.32});
const root=new T.Group();scene.add(root);
function mesh(parent,geo,mat,x=0,y=0,z=0){const m=new T.Mesh(geo,mat);m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m}
function box(p,w,h,d,m,x=0,y=0,z=0){return mesh(p,new T.BoxGeometry(w,h,d),m,x,y,z)}
function sphere(p,r,m,x=0,y=0,z=0){return mesh(p,new T.SphereGeometry(r,24,16),m,x,y,z)}
function cyl(p,r,h,m,x=0,y=0,z=0){return mesh(p,new T.CylinderGeometry(r,r,h,32),m,x,y,z)}
const platform=mesh(scene,new T.CylinderGeometry(3.1,3.1,.1,80),dark,0,-.08,0);platform.receiveShadow=true;
const grid=new T.GridHelper(12,24,0x3d777c,0x243b51);grid.position.y=-.018;scene.add(grid);
const torso=new T.Group();root.add(torso);box(torso,1.08,1.02,.66,metal,0,2.14);box(torso,.74,.58,.055,dark,0,2.2,.36);box(torso,.46,.12,.06,glow,0,2.28,.4);box(torso,.35,.035,.06,accent,0,2.08,.4);cyl(torso,.23,.22,joint,0,2.77);
const head=new T.Group();head.position.y=3.12;torso.add(head);box(head,1.36,.86,.83,metal);box(head,1.12,.58,.075,dark,0,.03,.45);const eyes=[box(head,.19,.15,.06,glow,-.27,.1,.51),box(head,.19,.15,.06,glow,.27,.1,.51)];box(head,.17,.035,.06,glow,0,-.16,.5);for(const s of [-1,1]){const e=cyl(head,.2,.13,joint,s*.73,0,0);e.rotation.z=Math.PI/2}cyl(head,.035,.24,joint,0,.54,0);sphere(head,.08,glow,0,.69,0);
const arms=[],legs=[];for(const s of [-1,1]){const a=new T.Group();a.position.set(s*.67,2.45,0);torso.add(a);sphere(a,.19,joint);box(a,.27,.48,.3,metal,0,-.31);const elbow=new T.Group();elbow.position.y=-.56;a.add(elbow);sphere(elbow,.135,joint);box(elbow,.25,.44,.28,metal,0,-.25);box(elbow,.28,.18,.3,dark,0,-.52);arms.push({a,elbow,s});const l=new T.Group();l.position.set(s*.28,1.58,0);root.add(l);sphere(l,.16,joint);box(l,.33,.57,.37,metal,0,-.35);const knee=new T.Group();knee.position.y=-.66;l.add(knee);sphere(knee,.14,joint);box(knee,.32,.56,.35,metal,0,-.32);box(knee,.46,.22,.71,dark,0,-.7,.12);legs.push({l,knee,s})}
let targetX=0,targetY=0,yaw=.25,drag=false,lastX=0,waveUntil=0,mode='idle',last=performance.now(),elapsed=0;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
host.style.touchAction='pan-y';
host.addEventListener('pointermove',e=>{const r=host.getBoundingClientRect();targetX=(e.clientX-r.left)/r.width*2-1;targetY=(e.clientY-r.top)/r.height*2-1;if(drag){yaw+=(e.clientX-lastX)*.008;lastX=e.clientX}});
host.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'){drag=true;lastX=e.clientX;host.setPointerCapture(e.pointerId)}});
host.addEventListener('pointerup',()=>drag=false);host.addEventListener('pointercancel',()=>drag=false);host.addEventListener('pointerleave',()=>{targetX=targetY=0;drag=false});
window.addEventListener('avatar-action',e=>{mode=e.detail||'idle';if(mode==='wave')waveUntil=performance.now()+2400;if(mode==='reset'){yaw=.25;mode='idle'}});
const size=()=>{const w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()};new ResizeObserver(size).observe(host);host.hidden=false;fallback.hidden=true;size();status.textContent='3D model · drag to rotate · pointer tracking';
function tick(now){const dt=Math.min(.05,(now-last)/1000);last=now;elapsed+=dt;const active=!reduced;root.rotation.y+=(yaw-root.rotation.y)*.1;head.rotation.y+=(targetX*.45-head.rotation.y)*.1;head.rotation.x+=(targetY*.22-head.rotation.x)*.1;const walking=mode==='walk'&&active;const phase=elapsed*5;root.position.y=walking?Math.abs(Math.sin(phase))*.05:0;torso.position.y=active?Math.sin(elapsed*2)*.018:0;
for(const a of arms){a.a.rotation.x=walking?Math.sin(phase)*a.s*.37:0;a.a.rotation.z=a.s*.12;a.elbow.rotation.x=walking?-.2:0;if(a.s===-1&&now<waveUntil&&active){a.a.rotation.z=-2.15;a.elbow.rotation.z=Math.sin(elapsed*11)*.4}else a.elbow.rotation.z=0}
for(const l of legs){l.l.rotation.x=walking?Math.sin(phase)*l.s*.38:0;l.knee.rotation.x=walking?Math.max(0,-Math.sin(phase)*l.s)*.48:0}
const blink=active&&elapsed%5.7>5.53?.13:1;eyes.forEach(e=>e.scale.y=blink);renderer.render(scene,camera);requestAnimationFrame(tick)}
requestAnimationFrame(tick);
}catch(e){host.hidden=true;fallback.hidden=false;status.textContent='2D fallback · 3D requires WebGL and network access';console.warn('Avatar renderer unavailable',e)}
})();
