
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const DATA = __DATA__;
const GLB = "__GLB__";
const el = document.getElementById('viewer'), status = document.getElementById('vstatus');
const renderer = new THREE.WebGLRenderer({antialias:true}); renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.localClippingEnabled = true; el.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#e6ecf1');
const cam = new THREE.PerspectiveCamera(35, 1, 0.005, 20);
const ctl = new OrbitControls(cam, renderer.domElement); ctl.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a66, 2.2));
const sun = new THREE.DirectionalLight(0xffffff, 2.0); sun.position.set(-1, 2, 1.5); scene.add(sun);
const clipPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 10);
function resize(){ const w = el.clientWidth, h = el.clientHeight; renderer.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();
const parts = [];
const ORANGE = new THREE.Color('#f08a24');
const bin = Uint8Array.from(atob(GLB), c => c.charCodeAt(0)).buffer;
new GLTFLoader().parse(bin, '', g => {
  const root = g.scene; scene.add(root);
  root.traverse(o => {
    if (o.isMesh) {
      o.material = o.material.clone(); o.material.side = THREE.DoubleSide; o.material.clippingPlanes = [clipPlane];
      const node = /^(G?\d{3}|M\d{2})[ _]/.test(o.name) ? o : o.parent;
      if (!node.userData.p) {
        const nm = node.name.replace(/_/g, ' ');      // GLTFLoader maakt van spaties underscores
        const code = nm.split(' ')[0].replace(/^G(?=\d{3})/, '');   // gravure beweegt mee met zijn onderdeel
        const d = DATA.richting[code] || [0, 0, 1];
        node.userData.p = {code, name: node.name, stap: DATA.stap[code] || 1, home: node.position.clone(),
                           dir: new THREE.Vector3(d[0], d[1], d[2]), mats: [], roof: DATA.dak.includes(code), tr: DATA.spant.includes(code)};
        parts.push(node);
      }
      node.userData.p.mats.push({m: o.material, c: o.material.color.clone()});
    }
  });
  const box = new THREE.Box3().setFromObject(root), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  ctl.target.copy(c); cam.position.set(c.x - s.x * 0.8, c.y + s.x * 0.55, c.z - s.x * 1.0); /* vanaf de noordhoek (straatkant met dakkapellen); glTF: y omhoog, -z = noordoost */ cam.near = s.length() / 500; cam.far = s.length() * 20; cam.updateProjectionMatrix();
  clipPlane.constant = box.max.z + 0.01; window._box = box;
  status.textContent = parts.length + ' onderdelen geladen'; setTimeout(() => status.style.display = 'none', 2500);
  apply();
}, e => { status.textContent = '3D-model kon niet laden (' + e.message + ')'; });

const ui = {stap: document.getElementById('stap'), txt: document.getElementById('staptxt'), roofs: document.getElementById('roofs'),
            tr: document.getElementById('tracery'), clip: document.getElementById('clip')};
let explode = 0, anim = null;
function apply(t = 1) {
  const s = +ui.stap.value; ui.txt.textContent = s + ' – ' + (DATA.titels[s] || '');
  for (const n of parts) {
    const p = n.userData.p;
    let vis = p.stap <= s && (ui.roofs.checked || !p.roof) && (ui.tr.checked || !p.tr);
    n.visible = vis;
    const isNew = p.stap === s && s < DATA.nstap;
    for (const mm of p.mats) mm.m.color.copy(isNew ? ORANGE : mm.c);
    const off = (isNew ? (1 - t) * 60 : 0) + explode * 25;
    n.position.copy(p.home).addScaledVector(p.dir, off);
  }
  if (window._box) { const b = window._box; const f = +ui.clip.value / 100; clipPlane.constant = b.min.z + (b.max.z - b.min.z) * f + 0.0001; }
}
for (const k of ['stap', 'roofs', 'tr', 'clip']) ui[k].addEventListener('input', () => apply());
document.getElementById('explode').onclick = e => { explode = explode ? 0 : 1; e.target.textContent = explode ? 'In elkaar' : 'Uit elkaar'; apply(); };
document.getElementById('play').onclick = () => {
  let s = 1, t0 = performance.now(); ui.stap.value = 1; explode = 0;
  anim = now => { const t = Math.min(1, (now - t0) / 1400); apply(t);
    if (t >= 1) { if (s >= DATA.nstap) { anim = null; return; } s++; ui.stap.value = s; t0 = now; } };
};
renderer.setAnimationLoop(now => { if (anim) anim(now); ctl.update(); renderer.render(scene, cam); });
