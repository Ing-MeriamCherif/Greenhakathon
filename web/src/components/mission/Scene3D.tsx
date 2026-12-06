"use client";
import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";
import { memo, Suspense, useMemo, useRef, type ComponentRef, type MutableRefObject } from "react";
import * as THREE from "three";
import type { CaptureInfo, MapItem, Plan, StationConfig, Telemetry, Vec3 } from "./types";
import { CLASS_COLORS } from "./station";

// World: 1 unit = 1 m. Field x -> X, field y (south) -> Z, height -> Y. The field is centred on the origin.

type Live = MutableRefObject<{ telemetry: Telemetry | null }>;

export interface SceneProps {
  cfg: StationConfig; textureUrl: string; plan?: Plan; live: Live; trail: Vec3[];
  captures: CaptureInfo[]; items: MapItem[]; showGt: boolean; follow: boolean; showFootprints: boolean;
}

const STATUS_COLOR: Record<string, string> = { rendering: "#9fb8b6", queued: "#ffb02e", processing: "#4fd1c5", done: "#3fd08a", partial: "#ffb02e", dropped: "#ff5d5d" };

export default function Scene3D(p: SceneProps) {
  const W = p.cfg.field.width_m, H = p.cfg.field.height_m;
  return (
    <Canvas dpr={[1, 1.75]} camera={{ position: [-W * 0.45, 46, H * 1.55], fov: 42, near: 0.1, far: 2000 }} gl={{ antialias: true }}>
      <color attach="background" args={["#7fb4cc"]} />
      <fog attach="fog" args={["#9cc6d6", 90, 320]} />
      <hemisphereLight args={["#eaf6ff", "#b59a6a", 1.1]} />
      <directionalLight position={[40, 80, 30]} intensity={1.6} />
      <Suspense fallback={null}>
        <Field W={W} H={H} url={p.textureUrl} />
      </Suspense>
      {p.cfg.hd && <FieldHD cfg={p.cfg} base={p.textureUrl.replace(/texture\.jpg$/, "hd")} />}
      <Surroundings W={W} H={H} />
      {p.plan && <PlanPath plan={p.plan} W={W} H={H} />}
      <Trail trail={p.trail} W={W} H={H} />
      {p.showFootprints && <Footprints captures={p.captures} W={W} H={H} />}
      <Items items={p.items} W={W} H={H} />
      {p.showGt && <GroundTruth cfg={p.cfg} W={W} H={H} />}
      <Drone live={p.live} cfg={p.cfg} W={W} H={H} />
      <Controls live={p.live} follow={p.follow} W={W} H={H} />
    </Canvas>
  );
}

/** The field photo is shown unlit and without tone mapping: true colours, like the drone sees it. */
function prepare(tex: THREE.Texture, gl: THREE.WebGLRenderer) {
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = gl.capabilities.getMaxAnisotropy();      // sharp at grazing angles
  tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
  tex.needsUpdate = true;
}

/** Quick preview (4096 px) shown at once, under the full-resolution blocks. */
const Field = memo(function Field({ W, H, url }: { W: number; H: number; url: string }) {
  const tex = useLoader(THREE.TextureLoader, url);
  const gl = useThree((s) => s.gl);
  useMemo(() => prepare(tex, gl), [tex, gl]);
  return (
    <mesh rotation-x={-Math.PI / 2} position={[0, 0.01, 0]}>
      <planeGeometry args={[W, H]} />
      <meshBasicMaterial map={tex} toneMapped={false} />
    </mesh>
  );
});

/** Full resolution (5 mm/px, 8960 x 4480) in 2240 px blocks, loaded one by one over the preview. */
const FieldHD = memo(function FieldHD({ cfg, base }: { cfg: StationConfig; base: string }) {
  const { tile_px, cols, rows } = cfg.hd!;
  const g = cfg.field.gsd_m, W = cfg.field.width_m, H = cfg.field.height_m;
  const blocks = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const w = Math.min(tile_px, cfg.field.width_px - c * tile_px) * g, h = Math.min(tile_px, cfg.field.height_px - r * tile_px) * g;
    const x = c * tile_px * g + w / 2 - W / 2, z = r * tile_px * g + h / 2 - H / 2;
    blocks.push(<Suspense key={`${r}-${c}`} fallback={null}><HDBlock url={`${base}/${r}/${c}.jpg`} x={x} z={z} w={w} h={h} /></Suspense>);
  }
  return <group>{blocks}</group>;
});

function HDBlock({ url, x, z, w, h }: { url: string; x: number; z: number; w: number; h: number }) {
  const tex = useLoader(THREE.TextureLoader, url);
  const gl = useThree((s) => s.gl);
  useMemo(() => prepare(tex, gl), [tex, gl]);
  return (
    <mesh rotation-x={-Math.PI / 2} position={[x, 0.012, z]}>
      <planeGeometry args={[w, h]} />
      <meshBasicMaterial map={tex} toneMapped={false} />
    </mesh>
  );
}

/** Dry sand around the field, a wet strip and the sea to the north, with slow swell. */
function Surroundings({ W, H }: { W: number; H: number }) {
  const sea = useRef<THREE.ShaderMaterial>(null);
  useFrame(({ clock }) => { if (sea.current) sea.current.uniforms.t.value = clock.elapsedTime; });
  const seaShader = useMemo(() => ({
    uniforms: { t: { value: 0 } },
    vertexShader: `uniform float t; varying vec2 vUv; varying float vH;
      void main(){ vUv=uv; vec3 p=position; float h=sin(p.x*0.18+t*0.9)*0.18+sin(p.y*0.31-t*1.3)*0.12; p.z+=h; vH=h;
      gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.0);} `,
    fragmentShader: `varying vec2 vUv; varying float vH; void main(){ vec3 deep=vec3(0.04,0.33,0.45); vec3 shallow=vec3(0.22,0.62,0.66);
      float k=smoothstep(0.0,0.35,1.0-vUv.y); vec3 c=mix(deep,shallow,k)+vH*0.25; float foam=smoothstep(0.93,1.0,vUv.y);
      gl_FragColor=vec4(mix(c,vec3(0.93,0.96,0.95),foam*0.7),1.0);} `,
  }), []);
  return (
    <group>
      <mesh rotation-x={-Math.PI / 2} position={[0, -0.02, 35]}>
        <planeGeometry args={[W + 160, H + 70]} />
        <meshStandardMaterial color="#d8c59c" roughness={1} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, -0.01, -H / 2 - 4]}>
        <planeGeometry args={[W + 160, 8]} />
        <meshStandardMaterial color="#b49e72" roughness={0.6} />
      </mesh>
      <mesh rotation-x={-Math.PI / 2} position={[0, -0.05, -H / 2 - 8 - 60]}>
        <planeGeometry args={[W + 160, 120, 80, 40]} />
        <shaderMaterial args={[seaShader]} />
      </mesh>
      <FieldBorder W={W} H={H} />
    </group>
  );
}

function FieldBorder({ W, H }: { W: number; H: number }) {
  const pts: [number, number, number][] = [[-W / 2, 0.03, -H / 2], [W / 2, 0.03, -H / 2], [W / 2, 0.03, H / 2], [-W / 2, 0.03, H / 2], [-W / 2, 0.03, -H / 2]];
  return <Line points={pts} color="#e9f2ee" lineWidth={1} dashed dashSize={0.6} gapSize={0.4} transparent opacity={0.7} />;
}

const PlanPath = memo(function PlanPath({ plan, W, H }: { plan: Plan; W: number; H: number }) {
  const pts = plan.waypoints.map((w) => [w.x - W / 2, w.z + 0.02, w.y - H / 2] as [number, number, number]);
  const trig = plan.lines.flatMap((l) => l.triggers.map((x) => [x - W / 2, plan.altitude_m, l.y - H / 2] as [number, number, number]));
  return (
    <group>
      <Line points={pts} color="#4fd1c5" lineWidth={1.5} dashed dashSize={0.8} gapSize={0.5} transparent opacity={0.85} />
      {trig.map((t, i) => (
        <mesh key={i} position={t}><sphereGeometry args={[0.18, 10, 10]} /><meshBasicMaterial color="#4fd1c5" transparent opacity={0.7} /></mesh>
      ))}
      <mesh position={[plan.home[0] - W / 2, 0.04, plan.home[1] - H / 2]} rotation-x={-Math.PI / 2}>
        <ringGeometry args={[0.9, 1.2, 40]} /><meshBasicMaterial color="#e9f2ee" />
      </mesh>
      <Html position={[plan.home[0] - W / 2, 0.2, plan.home[1] - H / 2 + 2]} center className="pointer-events-none">
        <span className="hud whitespace-nowrap rounded bg-abyss/70 px-1.5 py-0.5 text-[9px] text-foam">Home</span>
      </Html>
    </group>
  );
});

function Trail({ trail, W, H }: { trail: Vec3[]; W: number; H: number }) {
  const pts = useMemo(() => trail.map((p) => [p[0] - W / 2, Math.max(p[2], 0.05), p[1] - H / 2] as [number, number, number]), [trail, W, H]);
  if (pts.length < 2) return null;
  return <Line points={pts} color="#3fd08a" lineWidth={2.2} />;
}

const Footprints = memo(function Footprints({ captures, W, H }: { captures: CaptureInfo[]; W: number; H: number }) {
  return (
    <group>
      {captures.map((c) => {
        const q = c.footprint_m.map(([x, y]) => [x - W / 2, 0.05 + c.seq * 0.0005, y - H / 2] as [number, number, number]);
        const col = STATUS_COLOR[c.status] ?? "#9fb8b6";
        const shape = new THREE.Shape(q.map(([x, , z]) => new THREE.Vector2(x, -z)));
        return (
          <group key={c.seq}>
            <Line points={[...q, q[0]]} color={col} lineWidth={c.status === "processing" ? 2.5 : 1.2} transparent opacity={0.95} />
            <mesh rotation-x={-Math.PI / 2} position={[0, 0.04, 0]}>
              <shapeGeometry args={[shape]} />
              <meshBasicMaterial color={col} transparent opacity={c.status === "dropped" ? 0.22 : c.status === "done" ? 0.06 : 0.14} depthWrite={false} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
});

const Items = memo(function Items({ items, W, H }: { items: MapItem[]; W: number; H: number }) {
  return (
    <group>
      {items.map((it) => {
        const s = Math.min(Math.max(Math.sqrt(it.area_m2) * 0.9, 0.18), 0.6);
        return (
          <group key={it.id} position={[it.x_m - W / 2, 0, it.y_m - H / 2]}>
            <mesh position={[0, 0.55, 0]}><cylinderGeometry args={[0.015, 0.015, 1.1, 6]} /><meshBasicMaterial color={CLASS_COLORS[it.cls]} /></mesh>
            <mesh position={[0, 1.15, 0]}><sphereGeometry args={[s * 0.45, 14, 14]} /><meshStandardMaterial color={CLASS_COLORS[it.cls]} emissive={CLASS_COLORS[it.cls]} emissiveIntensity={0.45} /></mesh>
            <mesh rotation-x={-Math.PI / 2} position={[0, 0.06, 0]}><ringGeometry args={[s * 0.6, s * 0.75, 24]} /><meshBasicMaterial color={CLASS_COLORS[it.cls]} transparent opacity={0.9} /></mesh>
          </group>
        );
      })}
    </group>
  );
});

const GroundTruth = memo(function GroundTruth({ cfg, W, H }: { cfg: StationConfig; W: number; H: number }) {
  const g = cfg.field.gsd_m;
  return (
    <group>
      {cfg.gt.map((o) => {
        const pts = [...o.poly, o.poly[0]].map(([x, y]) => [x * g - W / 2, 0.07, y * g - H / 2] as [number, number, number]);
        return <Line key={o.id} points={pts} color="#ffffff" lineWidth={1} transparent opacity={0.9} />;
      })}
    </group>
  );
});

/** A small quadcopter, built from primitives: body, arms, motors, spinning props, gimbal camera, LEDs, ground shadow. */
function Drone({ live, cfg, W, H }: { live: Live; cfg: StationConfig; W: number; H: number }) {
  const g = useRef<THREE.Group>(null);
  const props = useRef<THREE.Group[]>([]);
  const shadow = useRef<THREE.Mesh>(null);
  const frustum = useRef<THREE.LineSegments>(null);
  const footprint = useRef<THREE.LineLoop>(null);
  const label = useRef<THREE.Group>(null);
  const pos = useRef(new THREE.Vector3(0, 0, 0));
  const yawS = useRef(0);
  const fr = useMemo(() => { const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(8 * 3), 3)); return geo; }, []);
  const fp = useMemo(() => { const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(4 * 3), 3)); return geo; }, []);
  const labelTex = useMemo(() => {
    const c = document.createElement("canvas"); c.width = 192; c.height = 64;
    const x = c.getContext("2d")!;
    x.fillStyle = "rgba(4,22,28,0.78)"; x.beginPath(); x.roundRect(4, 8, 184, 48, 24); x.fill();
    x.fillStyle = "#e9f2ee"; x.font = "500 26px ui-monospace, monospace"; x.textAlign = "center"; x.textBaseline = "middle";
    x.fillText("DRONE", 96, 33);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  }, []);
  const tanHalf = Math.tan((cfg.camera.hfov_deg * Math.PI) / 360);
  const aspect = cfg.camera.height_px / cfg.camera.width_px;
  useFrame(({ camera }, dt) => {
    const t = live.current.telemetry;
    if (!t || !g.current) return;
    const target = new THREE.Vector3(t.pos[0] - W / 2, Math.max(t.pos[2], 0) + 0.12, t.pos[1] - H / 2);
    pos.current.lerp(target, Math.min(1, dt * 8));
    g.current.position.copy(pos.current);
    // a 0.7 m drone is a few pixels wide from 50 m away: grow it with the viewing distance (visual only)
    g.current.scale.setScalar(Math.max(1, camera.position.distanceTo(pos.current) / 14));
    if (label.current) label.current.position.set(pos.current.x, pos.current.y + 0.6 * g.current.scale.x, pos.current.z);
    if (label.current) label.current.scale.setScalar(g.current.scale.x);
    const yaw = (t.yaw * Math.PI) / 180;
    let d = yaw - yawS.current; d = Math.atan2(Math.sin(d), Math.cos(d)); yawS.current += d * Math.min(1, dt * 6);
    g.current.rotation.set(0, -yawS.current, 0);
    // lean into the motion (pitch / roll from speed), purely visual
    const lean = Math.min(t.speed / 12, 1) * 0.22;
    g.current.rotateZ(-lean);
    const spin = t.pos[2] > 0.05 || t.phase === "climb" ? 60 : 0;
    props.current.forEach((p, i) => { if (p) p.rotation.y += (i % 2 ? -1 : 1) * spin * dt; });
    if (shadow.current) {
      shadow.current.position.set(pos.current.x, 0.08, pos.current.z);
      const h = Math.max(pos.current.y, 0.1); shadow.current.scale.setScalar(1 + h * 0.04);
      (shadow.current.material as THREE.MeshBasicMaterial).opacity = Math.max(0.12, 0.5 - h * 0.02);
    }
    // camera footprint on the ground and frustum lines (nadir camera, long side across the track)
    const alt = Math.max(pos.current.y - 0.12, 0);
    const half = alt * tanHalf, halfAlong = half * aspect;
    const f = new THREE.Vector3(Math.cos(yawS.current), 0, Math.sin(yawS.current));
    const r = new THREE.Vector3(-Math.sin(yawS.current), 0, Math.cos(yawS.current));
    const c = new THREE.Vector3(pos.current.x, 0.09, pos.current.z);
    const corners = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([a, b]) => c.clone().addScaledVector(r, a * half).addScaledVector(f, b * halfAlong));
    const fa = fr.getAttribute("position") as THREE.BufferAttribute;
    corners.forEach((k, i) => { fa.setXYZ(i * 2, pos.current.x, pos.current.y - 0.15, pos.current.z); fa.setXYZ(i * 2 + 1, k.x, k.y, k.z); });
    fa.needsUpdate = true;
    const pa = fp.getAttribute("position") as THREE.BufferAttribute;
    corners.forEach((k, i) => pa.setXYZ(i, k.x, k.y, k.z)); pa.needsUpdate = true;
    const show = alt > 1 && t.phase === "survey";
    if (frustum.current) frustum.current.visible = show;
    if (footprint.current) footprint.current.visible = show;
  });
  const arm = 0.32;
  return (
    <>
      <group ref={g}>
        <mesh><boxGeometry args={[0.34, 0.1, 0.2]} /><meshStandardMaterial color="#2b3035" metalness={0.3} roughness={0.5} /></mesh>
        <mesh position={[0, 0.07, 0]}><boxGeometry args={[0.24, 0.05, 0.15]} /><meshStandardMaterial color="#e9f2ee" metalness={0.2} roughness={0.4} /></mesh>
        {[[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([sx, sz], i) => (
          <group key={i}>
            <mesh position={[sx * arm / 2, 0.01, sz * arm / 2]} rotation-y={Math.atan2(sz, sx) * -1}>
              <boxGeometry args={[arm * 1.25, 0.03, 0.035]} /><meshStandardMaterial color="#2b3035" />
            </mesh>
            <mesh position={[sx * arm, 0.04, sz * arm]}><cylinderGeometry args={[0.035, 0.04, 0.07, 14]} /><meshStandardMaterial color="#14181b" metalness={0.6} /></mesh>
            <group position={[sx * arm, 0.085, sz * arm]} ref={(el) => { if (el) props.current[i] = el; }}>
              <mesh><boxGeometry args={[0.3, 0.004, 0.03]} /><meshStandardMaterial color="#c9d4d2" transparent opacity={0.85} /></mesh>
              <mesh rotation-x={-Math.PI / 2}><circleGeometry args={[0.15, 24]} /><meshBasicMaterial color="#e9f2ee" transparent opacity={0.08} side={THREE.DoubleSide} /></mesh>
            </group>
            <mesh position={[sx * arm, -0.03, sz * arm]}><sphereGeometry args={[0.014, 8, 8]} />
              <meshBasicMaterial color={sx > 0 ? "#3fd08a" : "#ff4d4d"} /></mesh>
          </group>
        ))}
        <group position={[0.14, -0.08, 0]}>
          <mesh><sphereGeometry args={[0.045, 16, 16]} /><meshStandardMaterial color="#14181b" metalness={0.5} /></mesh>
          <mesh position={[0, -0.04, 0]} rotation-x={Math.PI}><cylinderGeometry args={[0.02, 0.025, 0.03, 16]} /><meshStandardMaterial color="#4fd1c5" emissive="#4fd1c5" emissiveIntensity={0.6} /></mesh>
        </group>
        {[-1, 1].map((s) => (
          <mesh key={s} position={[0, -0.1, s * 0.09]}><boxGeometry args={[0.28, 0.015, 0.015]} /><meshStandardMaterial color="#2b3035" /></mesh>
        ))}
      </group>
      <group ref={label}>
        <sprite scale={[0.9, 0.3, 1]}><spriteMaterial map={labelTex} transparent depthTest={false} /></sprite>
      </group>
      <mesh ref={shadow} rotation-x={-Math.PI / 2}>
        <circleGeometry args={[0.35, 24]} /><meshBasicMaterial color="#000000" transparent opacity={0.35} depthWrite={false} />
      </mesh>
      <lineSegments ref={frustum} geometry={fr}><lineBasicMaterial color="#4fd1c5" transparent opacity={0.55} /></lineSegments>
      <lineLoop ref={footprint} geometry={fp}><lineBasicMaterial color="#4fd1c5" /></lineLoop>
    </>
  );
}

function Controls({ live, follow, W, H }: { live: Live; follow: boolean; W: number; H: number }) {
  const ref = useRef<ComponentRef<typeof OrbitControls>>(null);
  useFrame((_, dt) => {
    const c = ref.current; const t = live.current.telemetry;
    if (!c || !follow || !t) return;
    // look at the drone (a little below it, so its footprint stays in view) and keep it within chase range
    const target = new THREE.Vector3(t.pos[0] - W / 2, Math.max(t.pos[2], 0) * 0.55, t.pos[1] - H / 2);
    const k = Math.min(1, dt * 2.5);
    const delta = target.clone().sub(c.target).multiplyScalar(k);
    c.target.add(delta); c.object.position.add(delta);
    const off = c.object.position.clone().sub(c.target);
    const d = off.length(), want = THREE.MathUtils.clamp(d, 14, 34);
    if (Math.abs(d - want) > 0.01) c.object.position.copy(c.target).addScaledVector(off.normalize(), d + (want - d) * k);
    c.update();
  });
  return <OrbitControls ref={ref} makeDefault target={[0, 4, 0]} enableDamping dampingFactor={0.08} maxPolarAngle={Math.PI / 2 - 0.06} minDistance={3} maxDistance={220} />;
}
