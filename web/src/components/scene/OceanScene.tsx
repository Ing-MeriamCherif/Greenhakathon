"use client";
/* eslint-disable react-hooks/immutability -- three.js objects are mutated imperatively inside useFrame/effects: the intended React Three Fiber pattern (no React state involved). */
import * as THREE from "three";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { PerformanceMonitor } from "@react-three/drei";
import { useEffect, useMemo, useRef, useState } from "react";
import type { MotionValue } from "motion/react";
import { banquette, fbm, height, meadow, rng, shoreZ } from "./terrain";

const SIZE = 420, SEG = 300, CZ = 10; // terrain centred slightly seaward

/** soft round sprite for point clouds */
function useDot() {
  return useMemo(() => {
    const c = document.createElement("canvas"); c.width = c.height = 64;
    const g = c.getContext("2d")!, r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.35, "rgba(255,255,255,0.8)"); r.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }, []);
}

function Seabed() {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG);
    g.rotateX(-Math.PI / 2); g.translate(0, 0, CZ);
    const p = g.attributes.position as THREE.BufferAttribute;
    const col = new Float32Array(p.count * 3);
    const c = new THREE.Color(), t = new THREE.Color();
    const SAND = new THREE.Color("#f0dcaa"), WET = new THREE.Color("#a98f62"), SCRUB = new THREE.Color("#5f6a3e"),
      SEASAND = new THREE.Color("#d8c38c"), DEEP = new THREE.Color("#0b4a58"), MEAD = new THREE.Color("#173f24"),
      DEAD = new THREE.Color("#4d321d"), ROCK = new THREE.Color("#6d6a64");
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i), h = height(x, z);
      p.setY(i, h);
      const v = fbm(x * 0.2, z * 0.2, 2);
      if (h >= 0) {
        c.copy(WET).lerp(SAND, THREE.MathUtils.smoothstep(h, 0.1, 0.7)).lerp(SCRUB, THREE.MathUtils.smoothstep(h, 3.5, 7) * 0.85);
        const b = banquette(x, z); if (b > 0) c.lerp(DEAD, b * 0.9);
        c.lerp(ROCK, THREE.MathUtils.smoothstep(fbm(x * 0.05 - 5, z * 0.05 + 2), 0.6, 0.75) * 0.7 * (1 - THREE.MathUtils.smoothstep(h, 2, 4)));
      } else {
        const depth = THREE.MathUtils.smoothstep(-h, 0, 14);
        c.copy(SEASAND).lerp(MEAD, meadow(x, z) * 0.92);
        c.lerp(ROCK, THREE.MathUtils.smoothstep(fbm(x * 0.05 - 5, z * 0.05 + 2), 0.64, 0.78) * 0.55 * (1 - THREE.MathUtils.smoothstep(-h, 2, 5)));
        c.lerp(DEEP, depth * 0.78);
      }
      c.multiplyScalar(0.88 + v * 0.24);
      t.copy(c); col.set([t.r, t.g, t.b], i * 3);
    }
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    g.computeVertexNormals();
    return g;
  }, []);
  return (
    <mesh geometry={geo} receiveShadow>
      <meshStandardMaterial vertexColors roughness={0.95} metalness={0} />
    </mesh>
  );
}

function Meadow({ count = 9000 }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const mat = useMemo(() => {
    const m = new THREE.MeshStandardMaterial({ roughness: 0.7, side: THREE.DoubleSide });
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = { value: 0 };
      m.userData.shader = sh;
      sh.vertexShader = "uniform float uTime;\n" + sh.vertexShader.replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
         float f = clamp(position.y / 2.2, 0.0, 1.0);
         float ph = float(gl_InstanceID) * 0.618;
         vec4 wp = instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
         float sway = sin(uTime * 1.1 + ph + wp.x * 0.35 + wp.z * 0.2) * 0.55 + sin(uTime * 2.3 + ph * 1.7) * 0.12;
         transformed.x += sway * f * f;
         transformed.z += cos(uTime * 0.9 + ph) * 0.25 * f * f;`);
    };
    return m;
  }, []);
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(0.13, 2.2, 1, 8); g.translate(0, 1.1, 0);
    // taper the tip
    const p = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) { const f = p.getY(i) / 2.2; p.setX(i, p.getX(i) * (1 - f * 0.65)); }
    return g;
  }, []);
  useEffect(() => {
    {
      const mesh = ref.current; if (!mesh) return;
      const o = new THREE.Object3D(), c = new THREE.Color(), rand = rng(3);
      let n = 0, tries = 0;
      while (n < count && tries < count * 40) {
        tries++;
        const x = (rand() - 0.5) * 150, z = shoreZ(x) + 3 + rand() * 75;
        const m = meadow(x, z);
        if (rand() > m) continue;
        o.position.set(x, height(x, z) - 0.05, z);
        o.rotation.set((rand() - 0.5) * 0.25, rand() * Math.PI, (rand() - 0.5) * 0.25);
        const s = 0.6 + rand() * 0.9; o.scale.set(1, s, 1);
        o.updateMatrix(); mesh.setMatrixAt(n, o.matrix);
        const dead = rand() < 0.08;
        c.set(dead ? "#7a5a2e" : "#2f8a4a").offsetHSL((rand() - 0.5) * 0.04, 0, (rand() - 0.5) * 0.08);
        mesh.setColorAt(n, c); n++;
      }
      mesh.count = n; mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
  }, [count]);
  useFrame(({ clock }) => { const sh = mat.userData.shader; if (sh) sh.uniforms.uTime.value = clock.elapsedTime; });
  return <instancedMesh ref={ref} args={[geo, mat, count]} frustumCulled={false} />;
}

function NeptuneBalls({ count = 380 }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  useEffect(() => {
    {
      const mesh = ref.current; if (!mesh) return;
      const o = new THREE.Object3D(), rand = rng(5); let n = 0, k = 0;
      while (n < count && k < count * 60) {
        k++;
        const x = (rand() - 0.5) * 160, z = shoreZ(x) - rand() * 6;
        if (banquette(x, z) < 0.2) continue;
        const s = 0.12 + rand() * 0.14;
        o.position.set(x, height(x, z) + s * 0.6, z); o.scale.setScalar(s); o.updateMatrix(); mesh.setMatrixAt(n++, o.matrix);
      }
      mesh.count = n; mesh.instanceMatrix.needsUpdate = true;
    }
  }, [count]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <icosahedronGeometry args={[1, 1]} />
      <meshStandardMaterial color="#6b4626" roughness={1} />
    </instancedMesh>
  );
}

/** orange/white glints = plastic on the shore and floating near it */
function Litter({ count = 420 }) {
  const ref = useRef<THREE.Points>(null);
  const dot = useDot();
  const { geo, base } = useMemo(() => {
    const rand = rng(7);
    const pos = new Float32Array(count * 3), col = new Float32Array(count * 3);
    const palette = ["#ff8a1e", "#ffd2a1", "#ffffff", "#6fd3ff"].map((h) => new THREE.Color(h));
    for (let i = 0; i < count; i++) {
      const x = (rand() - 0.5) * 170, z = shoreZ(x) + (rand() - 0.65) * 16;
      pos.set([x, Math.max(height(x, z), 0) + 0.12, z], i * 3);
      const c = palette[Math.floor(rand() * palette.length)]; col.set([c.r, c.g, c.b], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    return { geo: g, base: pos.slice() };
  }, [count]);
  useFrame(({ clock }) => {
    const p = geo.attributes.position as THREE.BufferAttribute, t = clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const y0 = base[i * 3 + 1];
      if (y0 <= 0.15) p.setY(i, 0.12 + Math.sin(t * 1.4 + i) * 0.12);
    }
    p.needsUpdate = true;
    if (ref.current) (ref.current.material as THREE.PointsMaterial).size = 0.42 + Math.sin(t * 3) * 0.06;
  });
  return (
    <points ref={ref} geometry={geo}>
      <pointsMaterial size={0.42} map={dot} alphaTest={0.01} vertexColors transparent opacity={0.95} sizeAttenuation depthWrite={false} blending={THREE.AdditiveBlending} />
    </points>
  );
}

function MarineSnow({ count = 1600 }) {
  const ref = useRef<THREE.Points>(null);
  const dot = useDot();
  const geo = useMemo(() => {
    const rand = rng(11);
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) pos.set([(rand() - 0.5) * 40, -rand() * 9, rand() * 40 - 10], i * 3);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); return g;
  }, [count]);
  useFrame(({ clock, camera }) => {
    if (!ref.current) return;
    ref.current.visible = camera.position.y < 0.3;
    ref.current.position.y = Math.sin(clock.elapsedTime * 0.2) * 0.4;
    ref.current.rotation.y = clock.elapsedTime * 0.01;
  });
  return (
    <points ref={ref} geometry={geo}>
      <pointsMaterial size={0.06} map={dot} color="#cfeee8" transparent opacity={0.6} depthWrite={false} />
    </points>
  );
}

const waterVert = /* glsl */ `
  uniform float uTime;
  varying vec3 vWorld; varying vec3 vNormal;
  float w(vec2 p, vec2 d, float k, float s, float a) { return a * sin(dot(p, d) * k + uTime * s); }
  void main() {
    vec3 p = position;
    vec2 xz = (modelMatrix * vec4(p, 1.0)).xz;
    vec2 d1 = normalize(vec2(0.3, 1.0)), d2 = normalize(vec2(-0.7, 0.6)), d3 = normalize(vec2(1.0, 0.2)), d4 = normalize(vec2(0.1, -1.0));
    float h = w(xz, d1, 0.18, 1.2, 0.32) + w(xz, d2, 0.31, 1.7, 0.16) + w(xz, d3, 0.62, 2.4, 0.07) + w(xz, d4, 1.3, 3.1, 0.03);
    // analytic gradient for normals
    vec2 g = d1 * 0.18 * 0.32 * cos(dot(xz, d1) * 0.18 + uTime * 1.2) + d2 * 0.31 * 0.16 * cos(dot(xz, d2) * 0.31 + uTime * 1.7)
           + d3 * 0.62 * 0.07 * cos(dot(xz, d3) * 0.62 + uTime * 2.4) + d4 * 1.3 * 0.03 * cos(dot(xz, d4) * 1.3 + uTime * 3.1);
    p.z += h; // plane is rotated: local z is world y
    vNormal = normalize(vec3(-g.x, 1.0, -g.y));
    vec4 wp = modelMatrix * vec4(p, 1.0); vWorld = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }`;
const waterFrag = /* glsl */ `
  uniform float uTime; uniform vec3 uDeep; uniform vec3 uShallow; uniform vec3 uSky; uniform vec3 uSun; uniform vec3 uFog; uniform float uFogD;
  varying vec3 vWorld; varying vec3 vNormal;
  void main() {
    vec2 xz = vWorld.xz;
    vec2 d1 = normalize(vec2(0.3, 1.0)), d2 = normalize(vec2(-0.7, 0.6)), d3 = normalize(vec2(1.0, 0.2)), d4 = normalize(vec2(0.1, -1.0));
    vec2 g = d1 * 0.18 * 0.32 * cos(dot(xz, d1) * 0.18 + uTime * 1.2) + d2 * 0.31 * 0.16 * cos(dot(xz, d2) * 0.31 + uTime * 1.7)
           + d3 * 0.62 * 0.07 * cos(dot(xz, d3) * 0.62 + uTime * 2.4) + d4 * 1.3 * 0.03 * cos(dot(xz, d4) * 1.3 + uTime * 3.1);
    // fine ripples only the fragment shader can afford
    // rotated, incommensurate ripple trains: organic glitter instead of a grid
    vec2 r1 = vec2(0.829, 0.559), r2 = vec2(-0.412, 0.911), r3 = vec2(0.966, -0.259);
    g += r1 * cos(dot(xz, r1) * 2.31 + uTime * 2.1) * 0.012 + r2 * cos(dot(xz, r2) * 3.67 - uTime * 2.6) * 0.009
       + r3 * cos(dot(xz, r3) * 5.13 + uTime * 3.4) * 0.006;
    vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
    vec3 v = normalize(cameraPosition - vWorld);
    if (!gl_FrontFacing) {
      // seen from below: bright Snell's window, dark around
      float win = smoothstep(0.55, 0.95, max(dot(-n, -v), 0.0));
      vec3 c = mix(vec3(0.03, 0.22, 0.25), vec3(0.75, 0.95, 0.9), win);
      gl_FragColor = vec4(c, 0.9); return;
    }
    float fres = pow(1.0 - max(dot(n, v), 0.0), 4.0);
    float dist = length(cameraPosition - vWorld);
    vec3 base = mix(uShallow, uDeep, smoothstep(0.0, 1.0, fres * 1.4));
    vec3 col = mix(base, uSky, fres * 0.85);
    vec3 h = normalize(uSun + v);
    float spec = pow(max(dot(n, h), 0.0), 700.0) * 0.75 + pow(max(dot(n, h), 0.0), 40.0) * 0.025;
    col += vec3(1.0, 0.93, 0.8) * spec;
    float a = mix(0.42, 0.96, clamp(fres * 1.6, 0.0, 1.0));
    float f = 1.0 - exp(-uFogD * uFogD * dist * dist);
    gl_FragColor = vec4(mix(col, uFog, f), mix(a, 1.0, f));
  }`;

function Water() {
  const mat = useMemo(() => new THREE.ShaderMaterial({
    vertexShader: waterVert, fragmentShader: waterFrag, transparent: true, side: THREE.DoubleSide, depthWrite: false,
    uniforms: {
      uTime: { value: 0 }, uDeep: { value: new THREE.Color("#0a5566") }, uShallow: { value: new THREE.Color("#3fbfb4") },
      uSky: { value: new THREE.Color("#9fd2d0") }, uSun: { value: new THREE.Vector3(0.35, 0.75, -0.55).normalize() },
      uFog: { value: new THREE.Color("#021015") }, uFogD: { value: 0.006 },
    },
  }), []);
  useFrame(({ clock, scene }) => {
    mat.uniforms.uTime.value = clock.elapsedTime;
    const f = scene.fog as THREE.FogExp2 | null;
    if (f) { mat.uniforms.uFog.value.copy(f.color); mat.uniforms.uFogD.value = f.density; }
  });
  return (
    <mesh rotation-x={-Math.PI / 2} position={[0, 0, CZ + 10]} material={mat} renderOrder={2}>
      <planeGeometry args={[SIZE + 80, SIZE, 280, 260]} />
    </mesh>
  );
}

// camera keyframes: orbit -> drone -> waterline -> dive -> meadow
const CAM = new THREE.CatmullRomCurve3([
  new THREE.Vector3(-8, 118, 88), new THREE.Vector3(6, 56, 66), new THREE.Vector3(10, 18, 42),
  new THREE.Vector3(5, 3.2, 26), new THREE.Vector3(2, -1.6, 20), new THREE.Vector3(-2, -5.2, 15),
], false, "catmullrom", 0.3);
const LOOK = new THREE.CatmullRomCurve3([
  new THREE.Vector3(0, 0, -6), new THREE.Vector3(2, 0, -2), new THREE.Vector3(3, -1, 4),
  new THREE.Vector3(0, -1.2, 10), new THREE.Vector3(-1, -5, 4), new THREE.Vector3(-6, -6.5, 0),
], false, "catmullrom", 0.3);

function Rig({ progress }: { progress: MotionValue<number> }) {
  const { camera, scene, pointer } = useThree();
  const pos = useRef(new THREE.Vector3()), look = useRef(new THREE.Vector3()), tmp = useRef(new THREE.Vector3());
  const above = useMemo(() => new THREE.Color("#021015"), []), below = useMemo(() => new THREE.Color("#06414a"), []);
  useEffect(() => { scene.fog = new THREE.FogExp2("#021015", 0.0034); scene.background = new THREE.Color("#021015"); }, [scene]);
  useFrame((_, dt) => {
    const p = THREE.MathUtils.clamp(progress.get(), 0, 1);
    CAM.getPointAt(p, tmp.current);
    tmp.current.x += pointer.x * (1.5 + (1 - p) * 6); tmp.current.y += pointer.y * (0.6 + (1 - p) * 3);
    pos.current.lerp(tmp.current, 1 - Math.exp(-dt * 4));
    LOOK.getPointAt(p, tmp.current); look.current.lerp(tmp.current, 1 - Math.exp(-dt * 4));
    camera.position.copy(pos.current); camera.lookAt(look.current);
    const under = camera.position.y < 0.05;
    const fog = scene.fog as THREE.FogExp2 | null; if (!fog) return;
    const tgt = under ? below : above;
    fog.color.lerp(tgt, 1 - Math.exp(-dt * 10)); (scene.background as THREE.Color).copy(fog.color);
    fog.density = THREE.MathUtils.lerp(fog.density, under ? 0.085 : 0.0034, 1 - Math.exp(-dt * 8));
  });
  return null;
}

export default function OceanScene({ progress, active }: { progress: MotionValue<number>; active: boolean }) {
  const [dpr, setDpr] = useState(1.5);
  return (
    <Canvas
      frameloop={active ? "always" : "never"}
      dpr={dpr}
      camera={{ fov: 42, near: 0.1, far: 900, position: [-8, 118, 88] }}
      gl={{ antialias: true, powerPreference: "high-performance", toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.18 }}
    >
      <PerformanceMonitor onIncline={() => setDpr(1.6)} onDecline={() => setDpr(0.8)} flipflops={3} onFallback={() => setDpr(0.7)} />
      <hemisphereLight args={["#cdeeff", "#22301f", 1.1]} />
      <directionalLight position={[60, 90, -70]} intensity={2.4} color="#fff1dc" />
      <Seabed />
      <Meadow />
      <NeptuneBalls />
      <Litter />
      <MarineSnow />
      <Water />
      <Rig progress={progress} />
    </Canvas>
  );
}
