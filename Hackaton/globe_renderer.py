"""Globe 3D Three.js avec plasmosphère dynamique."""

import json


def build_plasma_globe_html(
    points: list[dict],
    arcs: list[dict],
    highlight_id: str | None = None,
    height: int = 720,
) -> str:
    """Génère le composant HTML Three.js (globe rotatable + plasmosphère)."""
    payload = json.dumps({
        "points": points,
        "arcs": arcs,
        "highlight": highlight_id,
    })

    return f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8"/>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{
    background:
      radial-gradient(ellipse 80% 60% at 50% 55%, rgba(0,80,140,0.18) 0%, transparent 65%),
      radial-gradient(ellipse 50% 30% at 50% 88%, rgba(0,200,255,0.12) 0%, transparent 70%),
      #050a18;
    overflow:hidden;
  }}
  #wrap {{ position:relative; width:100%; height:{height}px; }}
  canvas {{ display:block; width:100% !important; height:100% !important; }}
  #hud-overlay {{
    position:absolute; inset:0; pointer-events:none;
    background:
      repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(0,255,255,0.008) 3px, rgba(0,255,255,0.008) 4px),
      radial-gradient(ellipse 70% 55% at 50% 48%, transparent 30%, rgba(0,20,40,0.35) 100%);
  }}
  #globe-title {{
    position:absolute; top:10px; left:50%; transform:translateX(-50%);
    font:10px 'Courier New',monospace; color:rgba(0,255,255,0.5);
    letter-spacing:3px; white-space:nowrap; pointer-events:none;
  }}
  #coords {{
    position:absolute; bottom:8px; left:10px;
    font:10px 'Courier New',monospace; color:rgba(0,255,255,0.4);
    letter-spacing:1px;
  }}
  #plasma-label {{
    position:absolute; top:10px; right:12px;
    font:9px 'Courier New',monospace; color:rgba(0,255,255,0.55);
    letter-spacing:2px; animation: flicker 3s infinite;
  }}
  @keyframes flicker {{
    0%,100% {{ opacity:1; }} 50% {{ opacity:0.5; }}
  }}
</style>
</head><body>
<div id="wrap">
  <div id="hud-overlay"></div>
  <div id="globe-title">GLOBAL TRANSACTION MAP · PLASMOSPHERE 3D</div>
  <div id="plasma-label">◈ PLASMOSPHERE ACTIVE</div>
  <div id="coords">DRAG=ROTATE · SCROLL=ZOOM</div>
</div>
<script type="importmap">
{{"imports":{{
  "three":"https://unpkg.com/three@0.160.0/build/three.module.js",
  "three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"
}}}}
</script>
<script type="module">
import * as THREE from 'three';
import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';

const DATA = {payload};
const H = {height};

const wrap = document.getElementById('wrap');
const renderer = new THREE.WebGLRenderer({{ antialias:true, alpha:true }});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(wrap.clientWidth, H);
wrap.insertBefore(renderer.domElement, wrap.firstChild);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(48, wrap.clientWidth / H, 0.1, 100);
camera.position.set(0, 0.08, 2.15);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.minDistance = 1.45;
controls.maxDistance = 4.8;
controls.target.set(0, -0.05, 0);
controls.autoRotate = true;
controls.autoRotateSpeed = 0.35;

// ── Plasmosphere shader ──────────────────────────────────────
const plasmaVert = `
varying vec3 vN;
varying vec3 vP;
void main() {{
  vN = normalize(normalMatrix * normal);
  vP = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}}`;

const plasmaFrag = `
uniform float uTime;
uniform float uPhase;
uniform vec3 uC1;
uniform vec3 uC2;
uniform vec3 uC3;
varying vec3 vN;
varying vec3 vP;
void main() {{
  vec3 n = normalize(vN);
  float w1 = sin(n.x*12.0 + uTime*1.8 + uPhase) * cos(n.y*9.0 - uTime*1.1);
  float w2 = sin(n.z*11.0 + uTime*1.4) * sin(n.x*7.0 - uTime*0.9 + uPhase);
  float w3 = cos(length(vP)*6.0 + uTime*2.0) * 0.5;
  float p = w1*0.35 + w2*0.35 + w3*0.3;
  p = smoothstep(-0.3, 0.9, p);
  vec3 col = mix(uC1, uC2, p);
  col = mix(col, uC3, sin(uTime*0.7 + uPhase)*0.5+0.5);
  float fresnel = pow(1.0 - abs(dot(n, vec3(0.0,0.0,1.0))), 3.0);
  float alpha = 0.06 + fresnel*0.35 + p*0.18;
  gl_FragColor = vec4(col, alpha);
}}`;

function makePlasmaLayer(radius, phase, c1, c2, c3) {{
  const geo = new THREE.SphereGeometry(radius, 64, 64);
  const mat = new THREE.ShaderMaterial({{
    vertexShader: plasmaVert,
    fragmentShader: plasmaFrag,
    uniforms: {{
      uTime: {{ value: 0 }},
      uPhase: {{ value: phase }},
      uC1: {{ value: new THREE.Color(c1) }},
      uC2: {{ value: new THREE.Color(c2) }},
      uC3: {{ value: new THREE.Color(c3) }},
    }},
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.BackSide,
  }});
  return new THREE.Mesh(geo, mat);
}}

const plasma1 = makePlasmaLayer(1.18, 0.0, '#003344', '#00ffff', '#0066ff');
const plasma2 = makePlasmaLayer(1.28, 2.1, '#001133', '#00ccff', '#4400ff');
const plasma3 = makePlasmaLayer(1.38, 4.2, '#000822', '#00ffcc', '#0088ff');
scene.add(plasma1, plasma2, plasma3);

// ── Earth core ───────────────────────────────────────────────
const earthGeo = new THREE.SphereGeometry(1.0, 48, 48);
const earthMat = new THREE.MeshPhongMaterial({{
  color: 0x041830,
  emissive: 0x002244,
  emissiveIntensity: 0.4,
  transparent: true,
  opacity: 0.92,
  shininess: 80,
}});
const earth = new THREE.Mesh(earthGeo, earthMat);
scene.add(earth);

// Socle holographique (référence TOOLNOVA)
function makePlatform(innerR, outerR, opacity, color) {{
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(innerR, outerR, 80),
    new THREE.MeshBasicMaterial({{
      color, transparent: true, opacity, side: THREE.DoubleSide,
    }})
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = -1.02;
  return ring;
}}
scene.add(makePlatform(0.95, 1.35, 0.18, 0x00ffff));
scene.add(makePlatform(1.35, 1.55, 0.08, 0x0088ff));
const baseGlow = new THREE.Mesh(
  new THREE.CircleGeometry(1.6, 64),
  new THREE.MeshBasicMaterial({{ color: 0x00ccff, transparent: true, opacity: 0.04, side: THREE.DoubleSide }})
);
baseGlow.rotation.x = -Math.PI / 2;
baseGlow.position.y = -1.03;
scene.add(baseGlow);

// Wireframe grid
const wireGeo = new THREE.SphereGeometry(1.005, 36, 18);
const wireMat = new THREE.MeshBasicMaterial({{
  color: 0x00ffff, wireframe: true, transparent: true, opacity: 0.08,
}});
scene.add(new THREE.Mesh(wireGeo, wireMat));

// Lat/lon lines
function addGridLines() {{
  const mat = new THREE.LineBasicMaterial({{ color: 0x00ffff, transparent: true, opacity: 0.12 }});
  for (let lat = -60; lat <= 60; lat += 30) {{
    const pts = [];
    const lr = Math.PI * lat / 180;
    for (let i = 0; i <= 72; i++) {{
      const lo = 2 * Math.PI * i / 72;
      pts.push(new THREE.Vector3(
        Math.cos(lr)*Math.cos(lo), Math.sin(lr), Math.cos(lr)*Math.sin(lo)
      ));
    }}
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
  }}
  for (let lon = 0; lon < 360; lon += 30) {{
    const pts = [];
    const lo = Math.PI * lon / 180;
    for (let i = 0; i <= 36; i++) {{
      const la = Math.PI * (-90 + 180*i/36) / 180;
      pts.push(new THREE.Vector3(
        Math.cos(la)*Math.cos(lo), Math.sin(la), Math.cos(la)*Math.sin(lo)
      ));
    }}
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), mat));
  }}
}}
addGridLines();

// Lights
scene.add(new THREE.AmbientLight(0x004466, 0.6));
const sun = new THREE.DirectionalLight(0x00ffff, 0.8);
sun.position.set(5, 3, 5);
scene.add(sun);
const rim = new THREE.PointLight(0x0088ff, 1.2, 10);
rim.position.set(-3, -1, 2);
scene.add(rim);

// ── Helpers ──────────────────────────────────────────────────
function latLonToVec3(lat, lon, r) {{
  const lr = Math.PI * lat / 180;
  const lo = Math.PI * lon / 180;
  return new THREE.Vector3(
    r * Math.cos(lr) * Math.cos(lo),
    r * Math.sin(lr),
    r * Math.cos(lr) * Math.sin(lo)
  );
}}

function scoreColor(s) {{
  if (s < 0.35) return 0x4dd0e1;
  if (s < 0.65) return 0xffb020;
  return 0xff3355;
}}

// ── Transaction points ───────────────────────────────────────
const pointGroup = new THREE.Group();
scene.add(pointGroup);

function rebuildPoints() {{
  while (pointGroup.children.length) pointGroup.remove(pointGroup.children[0]);
  DATA.points.forEach(p => {{
    const isHi = DATA.highlight && p.id === DATA.highlight;
    const r = 1.0 + p.lift;
    const pos = latLonToVec3(p.lat, p.lon, r);
    const col = scoreColor(p.score);
    const size = isHi ? 0.04 : (p.suspicious ? 0.028 : 0.018);

    const core = new THREE.Mesh(
      new THREE.SphereGeometry(size, 12, 12),
      new THREE.MeshBasicMaterial({{ color: col, transparent: true, opacity: isHi ? 1 : 0.9 }})
    );
    core.position.copy(pos);
    pointGroup.add(core);

    const glow = new THREE.Mesh(
      new THREE.SphereGeometry(size * 2.5, 8, 8),
      new THREE.MeshBasicMaterial({{ color: col, transparent: true, opacity: isHi ? 0.35 : 0.15 }})
    );
    glow.position.copy(pos);
    pointGroup.add(glow);

    if (isHi) {{
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(size*3, size*4, 32),
        new THREE.MeshBasicMaterial({{ color: 0x00ffff, transparent: true, opacity: 0.6, side: THREE.DoubleSide }})
      );
      ring.position.copy(pos);
      ring.lookAt(new THREE.Vector3(0,0,0));
      pointGroup.add(ring);
    }}
  }});
}}
rebuildPoints();

// ── Arc connections ──────────────────────────────────────────
const arcGroup = new THREE.Group();
scene.add(arcGroup);

DATA.arcs.forEach(a => {{
  const start = latLonToVec3(a.lat1, a.lon1, 1.02);
  const end = latLonToVec3(a.lat2, a.lon2, 1.02);
  const mid = start.clone().add(end).normalize().multiplyScalar(1.0 + a.lift);
  const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
  const pts = curve.getPoints(48);
  const geo = new THREE.BufferGeometry().setFromPoints(pts);
  const col = scoreColor(a.score);
  const line = new THREE.Line(geo, new THREE.LineBasicMaterial({{
    color: col, transparent: true, opacity: 0.55,
  }}));
  arcGroup.add(line);
}});

// Orbiting satellites (decorative, like reference image)
const satGroup = new THREE.Group();
for (let i = 0; i < 6; i++) {{
  const sat = new THREE.Mesh(
    new THREE.BoxGeometry(0.02, 0.02, 0.04),
    new THREE.MeshBasicMaterial({{ color: 0x00ffff, transparent: true, opacity: 0.7 }})
  );
  const angle = i * Math.PI / 3;
  sat.position.set(Math.cos(angle)*1.55, 0.1*Math.sin(angle*2), Math.sin(angle)*1.55);
  satGroup.add(sat);
}}
scene.add(satGroup);

// ── Animation loop ───────────────────────────────────────────
const clock = new THREE.Clock();
function animate() {{
  requestAnimationFrame(animate);
  const t = clock.getElapsedTime();
  [plasma1, plasma2, plasma3].forEach((p, i) => {{
    p.material.uniforms.uTime.value = t;
    p.rotation.y = t * 0.05 * (i + 1);
  }});
  satGroup.rotation.y = t * 0.15;
  satGroup.rotation.x = Math.sin(t * 0.3) * 0.1;
  pointGroup.children.forEach((c, i) => {{
    if (i % 2 === 0 && DATA.highlight) {{
      const pulse = 1 + Math.sin(t * 4 + i) * 0.15;
      c.scale.setScalar(pulse);
    }}
  }});
  controls.update();
  renderer.render(scene, camera);
}}
animate();

window.addEventListener('resize', () => {{
  camera.aspect = wrap.clientWidth / H;
  camera.updateProjectionMatrix();
  renderer.setSize(wrap.clientWidth, H);
}});
</script>
</body></html>"""
