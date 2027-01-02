(() => {
  "use strict";

  const DEG2RAD = Math.PI / 180;
  const RAD2DEG = 180 / Math.PI;
  const TWO_PI = Math.PI * 2;

  // Canonical 45-bone v4 rig contract
  const V4_BONE_NAMES = [
    "Root", "Pelvis", "Spine1", "Spine2", "Spine3", "Chest",
    "Neck1", "Neck2", "Head", "Jaw",
    "Eye_L", "Eye_R",
    "Eyelid_Up_L", "Eyelid_Up_R", "Eyelid_Lo_L", "Eyelid_Lo_R",
    "Ear_L", "Ear_R",
    "Scapula_L", "Scapula_R", "UpperArm_L", "UpperArm_R",
    "Forearm_L", "Forearm_R", "Carpus_L", "Carpus_R", "ForeDigits_L", "ForeDigits_R",
    "Hip_L", "Hip_R", "Thigh_L", "Thigh_R", "Hock_L", "Hock_R", "HindDigits_L", "HindDigits_R",
    "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7",
    "Belly_Pouch", "Ribcage_Breath",
  ];

  // Legacy v3 fallback aliases when running against older rigs
  const BONE_ALIASES = {
    Eyelid_Up_L: ["Eyelid_L"],
    Eyelid_Up_R: ["Eyelid_R"],
    Scapula_L: ["Shoulder_L"],
    Scapula_R: ["Shoulder_R"],
    ForeDigits_L: ["Paw_FL"],
    ForeDigits_R: ["Paw_FR"],
    Hock_L: ["Shin_L"],
    Hock_R: ["Shin_R"],
    HindDigits_L: ["Paw_BL"],
    HindDigits_R: ["Paw_BR"],
  };

  // Canonical 18-clip v4 contract
  const V4_CLIP_NAMES = [
    "Idle_Stand", "Walk_Plush", "Walk_Cobby", "Walk_Brisk", "Trot_Play",
    "Turn_Left_90", "Turn_Right_90",
    "Stand_To_Sit", "Sit_Alert", "Sit_To_Loaf", "Loaf_Rest",
    "Sleep_Curl", "Wake_Stretch",
    "Eat_Kibble", "Drink_Lap", "Groom_Face", "Play_Pounce", "Happy_Purr",
  ];

  const CLIP_ALIASES = {
    Idle_Stand: ["Idle_LookAround", "Idle_Breathe"],
    Walk_Plush: ["Walk"],
    Walk_Cobby: ["Walk_Plush", "Walk"],
    Walk_Brisk: ["Walk_Plush", "Walk"],
    Trot_Play: ["Walk_Brisk", "Walk_Plush"],
    Turn_Left_90: ["Turn_Step"],
    Turn_Right_90: ["Turn_Step"],
    Stand_To_Sit: ["Sit_Alert", "Sit_Loaf"],
    Sit_Alert: ["Sit_Loaf", "Idle_Stand"],
    Sit_To_Loaf: ["Loaf_Rest", "Sit_Loaf"],
    Loaf_Rest: ["Sit_Loaf"],
    Sleep_Curl: ["Flop_Melt"],
    Wake_Stretch: ["Idle_Stand", "Idle_LookAround"],
    Eat_Kibble: ["Eat_Drink"],
    Drink_Lap: ["Eat_Drink"],
    Groom_Face: ["Sit_Alert", "Sit_Loaf", "Idle_Stand"],
    Play_Pounce: ["Trot_Play", "Walk_Brisk"],
    Happy_Purr: ["Idle_Stand", "Idle_LookAround"],
  };

  // Bones whose baked clip tracks are stripped so Stage 4 & Stage 7 own them exclusively
  const EXCLUSIVE_OWNED_BONES = new Set([
    "Eye_L", "Eye_R",
    "Eyelid_Up_L", "Eyelid_Up_R", "Eyelid_Lo_L", "Eyelid_Lo_R",
    "Eyelid_L", "Eyelid_R",
  ]);

  // Exact Blender (x, y, z) -> glTF (x, z, -y) morph eye-pivot offsets (kills Ragdoll pop-out!)
  // Order: [Morph_CobbyBSH, Morph_DollPersian, Morph_RegalRagdoll, Morph_SleekTabby]
  const EYE_MORPH_DELTAS_GLTF_L = [
    [ 0.0008,  0.0004, -0.0010],
    [ 0.0012,  0.0002, -0.0022],
    [ 0.0004,  0.0020,  0.0045],
    [-0.0006,  0.0005,  0.0012],
  ];

  // Per-breed physical locomotion & spine tuning (all 9 studio breeds)
  const DEFAULT_BREED_FEEL = [
    { id: "01_ragdoll",           walk: "Walk_Plush", natSpeed: 0.34, stride: 0.34, spineMax: 78 * DEG2RAD, omegaF: 6.0, omegaH: 3.6, bankMax: 10 * DEG2RAD, omegaAccel: 5.8, omegaBrake: 8.2,  anticS: 0.20, aGrf: 0.045, jFore: 0.20, sternumOmega: 14.5, sternumZeta: 0.72, settleS: 0.40, bellyGate: 0.68, stimMul: 0.74 },
    { id: "02_bsh_blue_white",    walk: "Walk_Cobby", natSpeed: 0.31, stride: 0.31, spineMax: 64 * DEG2RAD, omegaF: 5.2, omegaH: 3.3, bankMax: 7  * DEG2RAD, omegaAccel: 6.4, omegaBrake: 9.2,  anticS: 0.18, aGrf: 0.050, jFore: 0.19, sternumOmega: 16.0, sternumZeta: 0.74, settleS: 0.38, bellyGate: 0.88, stimMul: 1.05 },
    { id: "03_blh_cream_white",   walk: "Walk_Plush", natSpeed: 0.33, stride: 0.33, spineMax: 70 * DEG2RAD, omegaF: 5.6, omegaH: 3.4, bankMax: 8  * DEG2RAD, omegaAccel: 6.0, omegaBrake: 8.6,  anticS: 0.19, aGrf: 0.048, jFore: 0.19, sternumOmega: 15.5, sternumZeta: 0.73, settleS: 0.39, bellyGate: 0.82, stimMul: 0.92 },
    { id: "04_ginger_tabby",      walk: "Walk_Brisk", natSpeed: 0.44, stride: 0.38, spineMax: 92 * DEG2RAD, omegaF: 8.6, omegaH: 5.2, bankMax: 16 * DEG2RAD, omegaAccel: 9.2, omegaBrake: 12.2, anticS: 0.12, aGrf: 0.085, jFore: 0.16, sternumOmega: 22.0, sternumZeta: 0.62, settleS: 0.28, bellyGate: 0.76, stimMul: 0.82 },
    { id: "05_persian_oddeye",    walk: "Walk_Plush", natSpeed: 0.29, stride: 0.30, spineMax: 68 * DEG2RAD, omegaF: 5.2, omegaH: 3.2, bankMax: 7  * DEG2RAD, omegaAccel: 5.4, omegaBrake: 7.8,  anticS: 0.22, aGrf: 0.040, jFore: 0.18, sternumOmega: 14.0, sternumZeta: 0.78, settleS: 0.42, bellyGate: 0.78, stimMul: 0.85 },
    { id: "06_golden_tabby",      walk: "Walk_Plush", natSpeed: 0.36, stride: 0.34, spineMax: 72 * DEG2RAD, omegaF: 5.8, omegaH: 3.5, bankMax: 8  * DEG2RAD, omegaAccel: 6.8, omegaBrake: 9.6,  anticS: 0.16, aGrf: 0.062, jFore: 0.17, sternumOmega: 17.5, sternumZeta: 0.68, settleS: 0.35, bellyGate: 0.85, stimMul: 0.93 },
    { id: "07_tuxedo_longhair",   walk: "Walk_Brisk", natSpeed: 0.42, stride: 0.37, spineMax: 88 * DEG2RAD, omegaF: 8.2, omegaH: 4.9, bankMax: 14 * DEG2RAD, omegaAccel: 8.6, omegaBrake: 11.4, anticS: 0.13, aGrf: 0.078, jFore: 0.16, sternumOmega: 20.5, sternumZeta: 0.64, settleS: 0.30, bellyGate: 0.84, stimMul: 0.90 },
    { id: "08_silver_chinchilla", walk: "Walk_Plush", natSpeed: 0.34, stride: 0.32, spineMax: 72 * DEG2RAD, omegaF: 6.0, omegaH: 3.8, bankMax: 8  * DEG2RAD, omegaAccel: 7.4, omegaBrake: 10.4, anticS: 0.15, aGrf: 0.058, jFore: 0.14, sternumOmega: 21.0, sternumZeta: 0.66, settleS: 0.31, bellyGate: 0.92, stimMul: 1.00 },
    { id: "09_seal_himalayan",    walk: "Walk_Plush", natSpeed: 0.32, stride: 0.32, spineMax: 70 * DEG2RAD, omegaF: 5.5, omegaH: 3.4, bankMax: 8  * DEG2RAD, omegaAccel: 6.2, omegaBrake: 8.8,  anticS: 0.18, aGrf: 0.046, jFore: 0.18, sternumOmega: 15.8, sternumZeta: 0.75, settleS: 0.38, bellyGate: 0.86, stimMul: 1.18 },
  ];

  // Grounded Posture Transition Graph (BFS shortest path — NEVER spins a sleeping cat on frame 1!)
  const POSTURE_GRAPH = {
    Sleep_Curl:   [{ to: "Wake_Stretch", clip: "Wake_Stretch", dur: 0.65, oneShot: true }],
    Wake_Stretch: [{ to: "Idle_Stand",   clip: "Idle_Stand",   dur: 0.32, oneShot: false }],
    Loaf_Rest:    [{ to: "Sit_Alert",    clip: "Sit_To_Loaf",  dur: 0.58, oneShot: true, reverse: true },
                   { to: "Sleep_Curl",   clip: "Sleep_Curl",   dur: 0.70, oneShot: false }],
    Sit_Alert:    [{ to: "Idle_Stand",   clip: "Stand_To_Sit", dur: 0.48, oneShot: true, reverse: true },
                   { to: "Loaf_Rest",    clip: "Sit_To_Loaf",  dur: 0.68, oneShot: true },
                   { to: "Groom_Face",   clip: "Groom_Face",   dur: 0.35, oneShot: false }],
    Groom_Face:   [{ to: "Sit_Alert",    clip: "Sit_Alert",    dur: 0.32, oneShot: false }],
    Idle_Stand:   [{ to: "Sit_Alert",    clip: "Stand_To_Sit", dur: 0.55, oneShot: true },
                   { to: "Eat_Kibble",   clip: "Eat_Kibble",   dur: 0.36, oneShot: false },
                   { to: "Drink_Lap",    clip: "Drink_Lap",    dur: 0.36, oneShot: false },
                   { to: "Play_Pounce",  clip: "Play_Pounce",  dur: 0.25, oneShot: false },
                   { to: "Happy_Purr",   clip: "Happy_Purr",   dur: 0.28, oneShot: false }],
    Eat_Kibble:   [{ to: "Idle_Stand",   clip: "Idle_Stand",   dur: 0.38, oneShot: false }],
    Drink_Lap:    [{ to: "Idle_Stand",   clip: "Idle_Stand",   dur: 0.38, oneShot: false }],
    Play_Pounce:  [{ to: "Idle_Stand",   clip: "Idle_Stand",   dur: 0.26, oneShot: false }],
    Happy_Purr:   [{ to: "Idle_Stand",   clip: "Idle_Stand",   dur: 0.32, oneShot: false }],
  };

  // 10 anatomical touch zones (exact v4 PetZone contract!)
  const PET_ZONES = {
    None: 0,
    Chin: 1,
    Cheek: 2,
    Forehead: 3,
    Back: 4,
    TailBase: 5,
    Belly: 6,
    Paws: 7,
    Ears: 8,
    NeckChest: 9,
    TailShaft: 10,
  };

  const PET_ZONE_NAMES = [
    "None", "Chin", "Cheek", "Forehead", "Back", "TailBase",
    "Belly", "Paws", "Ears", "NeckChest", "TailShaft",
  ];

  // Schmitt-trigger hysteresis thresholds for 6-stage overstimulation cascade
  const OVERSTIM_ENTER = [0.00, 0.38, 0.52, 0.65, 0.78, 0.89, 0.96];
  const OVERSTIM_EXIT  = [0.00, 0.30, 0.44, 0.57, 0.70, 0.81, 0.86];

  // 7-joint tail vocabulary (additive local rx/rz degrees per joint Tail1..Tail7 on top of clip pose)
  const TAIL_PROFILES = {
    GreetingHook:     { rx: [24, 18, 12,  8,  6,  8, 10], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.04, mode: "sway",   floor: false },
    ExcitementQuiver: { rx: [28, 20, 14,  8,  4,  4,  5], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.10, mode: "quiver", floor: false },
    NeutralWalk:      { rx: [ 0,  0,  0,  0,  0,  0,  0], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.02, mode: "sway",   floor: false },
    TipFlick:         { rx: [ 4,  4,  2,  4,  6,  8,  8], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.06, mode: "flick",  floor: false },
    AnnoyedLash:      { rx: [ 6,  4,  2,  0,  2,  2,  4], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.36, mode: "lash",   floor: false },
    FloorThump:       { rx: [-6, -4, -2,  0,  2,  2,  2], rz: [14,10, 6, 4, 2, 0, 0], puff: 0.18, mode: "thump",  floor: true  },
    StalkLow:         { rx: [-4, -2, -2,  2,  4,  6,  6], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.10, mode: "stalk",  floor: false },
    LoafWrap:         { rx: [-6, -4,  2,  2,  0,  0,  0], rz: [22,30,32,26,20,14,10], puff: 0.02, mode: "still",  floor: true  },
    SleepRest:        { rx: [-4, -2,  2,  0,  0,  0,  0], rz: [16,20,14, 8,-2,-4,-4], puff: 0.02, mode: "sleep",  floor: true  },
    TuckedStartle:    { rx: [-18,-14,-10, -4,  4,  8, 10], rz: [0, 0, 0, 0, 0, 0, 0], puff: 0.85, mode: "still",  floor: false },
  };

  function clamp(v, lo, hi) {
    if (!Number.isFinite(v)) return lo;
    return v < lo ? lo : v > hi ? hi : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothstep(e0, e1, x) {
    const t = clamp((x - e0) / Math.max(1e-6, e1 - e0), 0, 1);
    return t * t * (3 - 2 * t);
  }

  function wrapPi(a) {
    let r = (a + Math.PI) % TWO_PI;
    if (r < 0) r += TWO_PI;
    return r - Math.PI;
  }

  // Exact framerate-invariant critically-damped 2nd-order spring
  function stepCritDamped(spring, target, omega, dt) {
    const e = Math.exp(-omega * dt);
    const dx = spring.pos - target;
    const c = spring.vel + omega * dx;
    spring.pos = target + (dx + c * dt) * e;
    spring.vel = (spring.vel - omega * c * dt) * e;
    return spring.pos;
  }

  function stepCritDampedAngle(spring, targetAngle, omega, dt) {
    const dx = wrapPi(spring.pos - targetAngle);
    const e = Math.exp(-omega * dt);
    const c = spring.vel + omega * dx;
    spring.pos = wrapPi(targetAngle + (dx + c * dt) * e);
    spring.vel = (spring.vel - omega * c * dt) * e;
    return spring.pos;
  }

  // Underdamped 2nd-order spring for lively tail whip & sternum bounce
  function stepUnderDamped(spring, target, omega, zeta, dt) {
    const sub = dt > 0.025 ? 2 : 1;
    const h = dt / sub;
    for (let s = 0; s < sub; s += 1) {
      const accel = (target - spring.pos) * omega * omega - 2.0 * zeta * omega * spring.vel;
      spring.vel += accel * h;
      spring.pos += spring.vel * h;
    }
    return spring.pos;
  }

  // Quaternion pure math helpers (no Euler gimbal coupling, zero GC allocations!)
  function quatFromAxisAngle(out, ax, ay, az, angle) {
    const half = angle * 0.5;
    const s = Math.sin(half);
    out.set(ax * s, ay * s, az * s, Math.cos(half));
    return out;
  }

  function quatFromRotVec(out, rx, ry, rz) {
    const ang = Math.hypot(rx, ry, rz);
    if (ang < 1e-6) {
      out.set(0, 0, 0, 1);
      return out;
    }
    const inv = Math.sin(ang * 0.5) / ang;
    out.set(rx * inv, ry * inv, rz * inv, Math.cos(ang * 0.5));
    return out;
  }

  function quatToRotVec(q, outArr, off) {
    let x = q.x, y = q.y, z = q.z, w = q.w;
    if (w < 0) { x = -x; y = -y; z = -z; w = -w; }
    const sinHalf = Math.hypot(x, y, z);
    if (sinHalf < 1e-6) {
      outArr[off] = 0; outArr[off + 1] = 0; outArr[off + 2] = 0;
      return;
    }
    const ang = 2.0 * Math.atan2(sinHalf, Math.min(1.0, w));
    const s = ang / sinHalf;
    outArr[off] = x * s;
    outArr[off + 1] = y * s;
    outArr[off + 2] = z * s;
  }

  function safeNormalizeQuat(q) {
    const len = Math.hypot(q.x, q.y, q.z, q.w);
    if (len < 1e-7 || !Number.isFinite(len)) {
      q.set(0, 0, 0, 1);
    } else {
      const inv = 1.0 / len;
      q.set(q.x * inv, q.y * inv, q.z * inv, q.w * inv);
    }
    return q;
  }

  // BFS shortest path on POSTURE_GRAPH
  function findPosturePath(fromPosture, toPosture) {
    if (fromPosture === toPosture) return [];
    const visited = new Set([fromPosture]);
    const queue = [[fromPosture, []]];
    while (queue.length > 0) {
      const [cur, path] = queue.shift();
      const edges = POSTURE_GRAPH[cur] || [];
      for (let i = 0; i < edges.length; i += 1) {
        const edge = edges[i];
        if (visited.has(edge.to)) continue;
        const nextPath = path.concat([edge]);
        if (edge.to === toPosture) return nextPath;
        visited.add(edge.to);
        queue.push([edge.to, nextPath]);
      }
    }
    return [{ to: toPosture, clip: toPosture, dur: 0.35, oneShot: false }];
  }

  // Cubic Hermite anticipatory curve builder (Y-up: +X=LEFT, +Z=FWD)
  function buildHermiteArc(p0x, p0z, yaw0, p1x, p1z, yaw1, flankOffset) {
    const dx = p1x - p0x;
    const dz = p1z - p0z;
    const dist = Math.hypot(dx, dz);
    const dYaw = Math.abs(wrapPi(Math.atan2(dx, dz) - yaw0));
    const m0 = clamp(0.45 * dist + 0.14 * dYaw, 0.18, 0.72);
    const m1 = clamp(0.42 * dist, 0.14, 0.58);
    // Optional subtle feline flank-arc lateral bow
    const perpX = dist > 1e-4 ? -dz / dist : 0;
    const perpZ = dist > 1e-4 ? dx / dist : 0;
    const t0x = Math.sin(yaw0) * m0 + perpX * flankOffset * 0.6;
    const t0z = Math.cos(yaw0) * m0 + perpZ * flankOffset * 0.6;
    const t1x = Math.sin(yaw1) * m1 - perpX * flankOffset * 0.4;
    const t1z = Math.cos(yaw1) * m1 - perpZ * flankOffset * 0.4;

    const samples = 20;
    const pts = [];
    let arcLen = 0;
    let prevX = p0x, prevZ = p0z;
    for (let i = 0; i <= samples; i += 1) {
      const u = i / samples;
      const u2 = u * u;
      const u3 = u2 * u;
      const h00 = 2 * u3 - 3 * u2 + 1;
      const h10 = u3 - 2 * u2 + u;
      const h01 = -2 * u3 + 3 * u2;
      const h11 = u3 - u2;
      const x = h00 * p0x + h10 * t0x + h01 * p1x + h11 * t1x;
      const z = h00 * p0z + h10 * t0z + h01 * p1z + h11 * t1z;

      // Exact 1st & 2nd derivatives for signed curvature kappa (LEFT = +kappa!)
      const dh00 = 6 * u2 - 6 * u;
      const dh10 = 3 * u2 - 4 * u + 1;
      const dh01 = -6 * u2 + 6 * u;
      const dh11 = 3 * u2 - 2 * u;
      const xp = dh00 * p0x + dh10 * t0x + dh01 * p1x + dh11 * t1x;
      const zp = dh00 * p0z + dh10 * t0z + dh01 * p1z + dh11 * t1z;

      const d2h00 = 12 * u - 6;
      const d2h10 = 6 * u - 4;
      const d2h01 = -12 * u + 6;
      const d2h11 = 6 * u - 2;
      const xpp = d2h00 * p0x + d2h10 * t0x + d2h01 * p1x + d2h11 * t1x;
      const zpp = d2h00 * p0z + d2h10 * t0z + d2h01 * p1z + d2h11 * t1z;

      const speedSq = xp * xp + zp * zp;
      const speed = Math.sqrt(Math.max(1e-8, speedSq));
      // Y-up (+X=LEFT, +Z=FWD): curving LEFT from +Z toward +X yields (zp*xpp - xp*zpp) > 0!
      const kappa = clamp((zp * xpp - xp * zpp) / Math.max(1e-5, speed * speedSq), -8.0, 8.0);
      if (i > 0) arcLen += Math.hypot(x - prevX, z - prevZ);
      prevX = x; prevZ = z;
      pts.push({ u, s: arcLen, x, z, tx: xp / speed, tz: zp / speed, kappa });
    }
    return { pts, totalLen: Math.max(arcLen, dist, 1e-4) };
  }

  function sampleHermiteLookahead(path, x, z, lookaheadM) {
    if (!path || !path.pts || path.pts.length === 0) {
      return { x, z, tx: 0, tz: 1, kappa: 0, remainS: 0 };
    }
    const pts = path.pts;
    let bestIdx = 0;
    let bestD2 = Infinity;
    for (let i = 0; i < pts.length; i += 1) {
      const d2 = (pts[i].x - x) * (pts[i].x - x) + (pts[i].z - z) * (pts[i].z - z);
      if (d2 < bestD2) {
        bestD2 = d2;
        bestIdx = i;
      }
    }
    const sTarget = pts[bestIdx].s + lookaheadM;
    let chosen = pts[pts.length - 1];
    for (let i = bestIdx; i < pts.length; i += 1) {
      if (pts[i].s >= sTarget) {
        chosen = pts[i];
        break;
      }
    }
    return {
      x: chosen.x,
      z: chosen.z,
      tx: chosen.tx,
      tz: chosen.tz,
      kappa: chosen.kappa,
      remainS: Math.max(0, path.totalLen - pts[bestIdx].s),
    };
  }

  // Compile Three.js AnimationAction / AnimationClip into fast typed-array track table
  function compileClipTable(THREE, actions, boneIndexMap) {
    const table = {};
    if (!actions || typeof actions !== "object") return table;
    const keys = Object.keys(actions);
    const discreteConst = THREE && THREE.InterpolateDiscrete !== undefined ? THREE.InterpolateDiscrete : 2300;

    for (let k = 0; k < keys.length; k += 1) {
      const name = keys[k];
      const act = actions[name];
      if (!act) continue;
      const clip = typeof act.getClip === "function" ? act.getClip() : (act.tracks ? act : null);
      if (!clip || !Array.isArray(clip.tracks)) {
        table[name] = { name, duration: Math.max(0.1, Number(act.duration || 1.0)), tracks: [] };
        continue;
      }
      const compiledTracks = [];
      for (let t = 0; t < clip.tracks.length; t += 1) {
        const tr = clip.tracks[t];
        if (!tr || typeof tr.name !== "string") continue;
        const dotIdx = tr.name.lastIndexOf(".");
        if (dotIdx < 0) continue;
        const rawNode = tr.name.slice(0, dotIdx);
        const prop = tr.name.slice(dotIdx + 1);
        // Strip baked eyelid/eye tracks so Stage 4 & Stage 7 own them exclusively!
        if (EXCLUSIVE_OWNED_BONES.has(rawNode)) continue;
        const boneIdx = boneIndexMap[rawNode];
        if (boneIdx === undefined) continue;
        if (prop !== "position" && prop !== "quaternion" && prop !== "scale") continue;
        const interp = typeof tr.getInterpolation === "function" ? tr.getInterpolation() : 2301;
        compiledTracks.push({
          boneIdx,
          prop,
          isStep: interp === discreteConst,
          times: tr.times,
          values: tr.values,
        });
      }
      table[name] = {
        name,
        duration: Math.max(0.05, Number(clip.duration || 1.0)),
        tracks: compiledTracks,
      };
    }
    return table;
  }

  function findKeyframeIdx(times, t) {
    const n = times.length;
    if (n <= 1 || t <= times[0]) return 0;
    if (t >= times[n - 1]) return n - 2;
    let lo = 0, hi = n - 1;
    while (lo + 1 < hi) {
      const mid = (lo + hi) >> 1;
      if (times[mid] <= t) lo = mid;
      else hi = mid;
    }
    return lo;
  }

  // Asymmetric slow-blink curve (matches real cat footage: 22% close, 22% seal, 56% lingering reopen!)
  function evalSlowBlinkClosure(u) {
    const p = clamp(u, 0, 1);
    if (p < 0.22) return smoothstep(0.0, 0.22, p);
    if (p < 0.44) return 1.0;
    if (p < 0.72) return lerp(1.0, 0.42, smoothstep(0.44, 0.72, p));
    return lerp(0.42, 0.0, smoothstep(0.72, 1.0, p));
  }

  function evalReflexBlinkClosure(u) {
    const p = clamp(u, 0, 1);
    if (p < 0.32) return smoothstep(0.0, 0.32, p);
    if (p < 0.48) return 1.0;
    return 1.0 - smoothstep(0.48, 1.0, p);
  }

  // Asymmetric sharp snap waveform for tail tip-flick / lash
  function evalAsymSnap(u) {
    const p = ((u % 1) + 1) % 1;
    if (p < 0.14) return smoothstep(0.0, 0.14, p);
    if (p < 0.28) return 1.0;
    if (p < 0.50) return 0.5 * (1.0 + Math.cos(Math.PI * ((p - 0.28) / 0.22)));
    return 0.0;
  }

  class CatPoseGraphV4 {
    constructor(THREE, skeletonBones, actions, breedDefs, opts) {
      const o = opts && typeof opts === "object" ? opts : {};
      this.THREE = THREE;
      this.actions = actions || {};
      this.breedDefs = Array.isArray(breedDefs) && breedDefs.length > 0 ? breedDefs : DEFAULT_BREED_FEEL;
      this._onPawStep = typeof o.onPawStep === "function" ? o.onPawStep : null;
      this._onFoley = typeof o.onFoley === "function" ? o.onFoley : null;
      this._onVocal = typeof o.onVocal === "function" ? o.onVocal : null;
      this._rugConfig = {
        centerX: Number(o.rugCenterX || 0.0),
        centerZ: Number(o.rugCenterZ || 0.0),
        topR: Number(o.rugTopR || 0.92),
        botR: Number(o.rugBotR || 0.94),
        height: Number(o.rugHeight !== undefined ? o.rugHeight : 0.006),
      };

      // Normalize bone dictionary (supports { Name: Bone } or Bone[])
      this.boneMap = {};
      if (Array.isArray(skeletonBones)) {
        for (let i = 0; i < skeletonBones.length; i += 1) {
          const b = skeletonBones[i];
          if (b && b.name) this.boneMap[b.name] = b;
        }
      } else if (skeletonBones && typeof skeletonBones === "object") {
        const bKeys = Object.keys(skeletonBones);
        for (let i = 0; i < bKeys.length; i += 1) {
          const b = skeletonBones[bKeys[i]];
          if (b) this.boneMap[bKeys[i]] = b;
        }
      }

      // Resolve canonical 45-bone slots (with v3 fallback aliases)
      this.bones = [];
      this.boneIndex = {};
      this.slots = {};
      for (let i = 0; i < V4_BONE_NAMES.length; i += 1) {
        const cname = V4_BONE_NAMES[i];
        let b = this.boneMap[cname] || null;
        if (!b && BONE_ALIASES[cname]) {
          for (let a = 0; a < BONE_ALIASES[cname].length; a += 1) {
            if (this.boneMap[BONE_ALIASES[cname][a]]) {
              b = this.boneMap[BONE_ALIASES[cname][a]];
              break;
            }
          }
        }
        if (b) {
          const idx = this.bones.length;
          this.bones.push(b);
          this.boneIndex[cname] = idx;
          if (b.name && this.boneIndex[b.name] === undefined) {
            this.boneIndex[b.name] = idx;
          }
          this.slots[cname] = b;
        } else {
          this.slots[cname] = null;
        }
      }
      // Include any extra bones present in skeletonBones not in V4_BONE_NAMES
      const extraKeys = Object.keys(this.boneMap);
      for (let i = 0; i < extraKeys.length; i += 1) {
        const k = extraKeys[i];
        const b = this.boneMap[k];
        if (b && this.boneIndex[k] === undefined && this.boneIndex[b.name] === undefined) {
          const idx = this.bones.length;
          this.bones.push(b);
          this.boneIndex[k] = idx;
        }
      }

      const B = this.bones.length;
      this.boneCount = B;

      // Capture clean bind-rest transforms once (eliminates ALL undo-before-mixer hacks!)
      this._restPos = new Float32Array(B * 3);
      this._restQuat = new Float32Array(B * 4);
      this._restScale = new Float32Array(B * 3);
      for (let i = 0; i < B; i += 1) {
        const b = this.bones[i];
        this._restPos[i * 3]     = b.position ? b.position.x : 0;
        this._restPos[i * 3 + 1] = b.position ? b.position.y : 0;
        this._restPos[i * 3 + 2] = b.position ? b.position.z : 0;
        this._restQuat[i * 4]     = b.quaternion ? b.quaternion.x : 0;
        this._restQuat[i * 4 + 1] = b.quaternion ? b.quaternion.y : 0;
        this._restQuat[i * 4 + 2] = b.quaternion ? b.quaternion.z : 0;
        this._restQuat[i * 4 + 3] = b.quaternion ? b.quaternion.w : 1;
        this._restScale[i * 3]     = b.scale ? b.scale.x : 1;
        this._restScale[i * 3 + 1] = b.scale ? b.scale.y : 1;
        this._restScale[i * 3 + 2] = b.scale ? b.scale.z : 1;
      }

      // Flat zero-alloc Pose & Inertializer buffers
      this._posePos = new Float32Array(B * 3);
      this._poseQuat = new Float32Array(B * 4);
      this._poseScale = new Float32Array(B * 3);
      this._prevOutPos = new Float32Array(B * 3);
      this._prevOutQuat = new Float32Array(B * 4);
      this._velPos = new Float32Array(B * 3);
      this._velRot = new Float32Array(B * 3);
      this._inertPos = new Float32Array(B * 3);
      this._inertVelPos = new Float32Array(B * 3);
      this._inertRot = new Float32Array(B * 3);
      this._inertVelRot = new Float32Array(B * 3);
      this._inertOmega = 16.0;
      this._inertActive = false;
      this._hasPrevPose = false;

      // Scratch Three.js objects (zero per-frame heap allocs!)
      this._qTmp0 = new THREE.Quaternion();
      this._qTmp1 = new THREE.Quaternion();
      this._qTmp2 = new THREE.Quaternion();
      this._qTmp3 = new THREE.Quaternion();
      this._vTmp0 = new THREE.Vector3();
      this._vTmp1 = new THREE.Vector3();
      this._vTmp2 = new THREE.Vector3();

      // Compile clip table
      this._clips = compileClipTable(THREE, this.actions, this.boneIndex);

      // Active breed & morph weights
      this._breedIdx = 0;
      this._breedFeel = this._resolveBreedFeel(0);
      this._morphWeights = [0, 0, 1, 0];
      this._rootScale = 1.0;

      // ── Stage 1: Posture & Clip State ──
      this._posture = "Idle_Stand";
      this._targetPosture = "Idle_Stand";
      this._postureQueue = [];
      this._activeClip = "Idle_Stand";
      this._clipTime = 0;
      this._clipOneShot = false;
      this._clipReverse = false;
      this._clipDur = 1.0;
      this._gaitPhase = 0;
      this._prevGaitPhase = 0;

      // ── Stage 2: 8-State Locomotion FSM & Steering ──
      this._locoState = "IDLE_SETTLED";
      this._steerRegime = "R1_MICRO_STEP";
      this._catPos = new THREE.Vector3(0, this.sampleGroundY(0, 0).y, 0);
      this._catYaw = 0;
      this._targetPos = new THREE.Vector3(0, this._catPos.y, 0);
      this._hasMoveTarget = false;
      this._arrivalYaw = null;
      this._pendingPostureOnArrival = null;
      this._hermitePath = null;
      this._speedSpring = { pos: 0, vel: 0 };
      this._sternumSpring = { pos: 0, vel: 0 };
      this._bankSpring = { pos: 0, vel: 0 };
      this._pitchSpring = { pos: 0, vel: 0 };
      this._ouPace = 0;
      this._stateTimer = 0;
      this._strideWarp = 1.0;
      this._foldDir = 1;
      this._foldPhase = 0;
      this._turnRate = 0;
      this._prevTurnRate = 0;
      this._lastAccel = 0;
      this._furInertiaDisp = new THREE.Vector3(0, 0, 0);
      this._furInertiaVel = new THREE.Vector3(0, 0, 0);
      this._lastCatPos = this._catPos.clone();

      // Paw contact state (FL=0, FR=1, BL=2, BR=3)
      this._pawStance = [true, true, true, true];
      this._pawEvents = [];
      this._contactPoints = [
        new THREE.Vector4( 0.04, 0.006,  0.11, 0.024), // FL
        new THREE.Vector4(-0.04, 0.006,  0.11, 0.024), // FR
        new THREE.Vector4( 0.04, 0.006, -0.11, 0.024), // BL
        new THREE.Vector4(-0.04, 0.006, -0.11, 0.024), // BR
        new THREE.Vector4( 0.00, 0.140,  0.00, 0.095), // Belly
      ];

      // ── Stage 3: Decoupled 4-Heading Springs + Causal Delay Buffers ──
      // Strict causality: Eye (0 ms) -> Head (50 ms) -> Chest (120 ms) -> Pelvis (240 ms)
      this._springEye = { pos: 0, vel: 0 };
      this._springHead = { pos: 0, vel: 0 };
      this._springChest = { pos: 0, vel: 0 };
      this._springPelvis = { pos: 0, vel: 0 };
      this._headingHistLen = 40; // 40 * 10 ms = 400 ms ring buffer
      this._headingHistDt = 0.010;
      this._headingHistAcc = 0;
      this._headingHistIdx = 0;
      this._histGoalYaw = new Float32Array(this._headingHistLen);
      this._histChestYaw = new Float32Array(this._headingHistLen);
      this._histPelvisYaw = new Float32Array(this._headingHistLen);
      this._spineYawTotal = 0;
      this._bankAngleRad = 0;

      // ── Stage 4: 3D Eye-Before-Head Attention Arbiter ──
      this._gazeSlot = "RestNeutral";
      this._gazeTargetWorld = new THREE.Vector3(0, 0.34, 1.2);
      this._gazeDwell = 2.4;
      this._habituation = {};
      this._iorCooldown = {};
      this._eyeYawL = 0;
      this._eyeYawR = 0;
      this._eyePitch = 0;
      this._headPitchSpring = { pos: 0, vel: 0 };
      this._headRollSpring = { pos: 0, vel: 0 };
      this._microSaccadeTimer = 1.4;
      this._microSaccadeYaw = 0;
      this._microSaccadePitch = 0;
      this._prevGazeYaw = 0;
      this._prevGazePitch = 0;
      this._pupilDilation = 0.58;
      this._orientPulse = 0;
      this._ambientLux = 0.58;
      this._elapsedS = 0;

      // ── Stage 5: Unilateral Dual-Ear Radar ──
      this._earL = { pitch: { pos: 3, vel: 0 }, swivel: { pos: 2, vel: 0 }, splay: { pos: 0, vel: 0 } };
      this._earR = { pitch: { pos: 3, vel: 0 }, swivel: { pos: 2, vel: 0 }, splay: { pos: 0, vel: 0 } };
      this._earFlickSide = 0; // -1=L, +1=R
      this._earFlickPhase = 0;
      this._earFlickCountdown = 8.0;
      this._acousticStim = null; // { pos, age, ttl }
      this._groomSide = 0;

      // ── Stage 6: 7-Joint Emotional Tail Solver ──
      this._tailRx = Array.from({ length: 7 }, () => ({ pos: 0, vel: 0 }));
      this._tailRz = Array.from({ length: 7 }, () => ({ pos: 0, vel: 0 }));
      this._tailPuff = 0.02;
      this._tailPhase = 0;
      this._tailThumpTimer = 0;
      this._tailWrapSide = 1;
      this._tailJointWorldY = new Float32Array(7);

      // ── Stage 7: Eyelids + Breath + Jaw + 10-Zone Petting & Overstim ──
      this._blinkMode = "None";
      this._blinkPhase = 0;
      this._blinkDur = 0.20;
      this._blinkCountdown = 3.8;
      this._gazeBlinkCooldown = 0;
      this._followUpHalfBlink = 0;
      this._lidUpperRad = 0;
      this._lidLowerRad = 0;
      this._lidOpenNorm = 1.0;
      this._breathPhase = 0;
      this._jawOpen = 0;

      // Petting & 6-stage hysteresis overstim state
      this._petDragActive = false;
      this._petZone = PET_ZONES.None;
      this._petHitSideX = 0;
      this._petStrokeSpeed = 0;
      this._petGrainAlign = 1.0;
      this._petHoldS = 0;
      this._petTailBaseDwellS = 0;
      this._petAfterglowS = 0;
      this._petLastWorld = new THREE.Vector3();
      this._petActivePosWorld = new THREE.Vector3();
      this._petActiveDirWorld = new THREE.Vector3(0, 0, -1);
      this._stimLoad = 0;
      this._overstimStage = 0;
      this._disengageTimer = 0;
      this._skinRippleAmp = 0;
      this._skinRipplePhase = 0;
      this._trust = 0.50;
      this._elevatorButt = 0;
      this._bellySwatTimer = 0;
      this._pawPullTimer = 0;
      this._lastWarningCue = "";
    }

    _resolveBreedFeel(idxOrId) {
      let idx = 0;
      if (typeof idxOrId === "number" && Number.isFinite(idxOrId)) {
        idx = ((Math.trunc(idxOrId) % DEFAULT_BREED_FEEL.length) + DEFAULT_BREED_FEEL.length) % DEFAULT_BREED_FEEL.length;
      } else if (typeof idxOrId === "string") {
        const low = idxOrId.toLowerCase();
        for (let i = 0; i < DEFAULT_BREED_FEEL.length; i += 1) {
          if (DEFAULT_BREED_FEEL[i].id === low || low.includes(DEFAULT_BREED_FEEL[i].id.slice(3))) {
            idx = i;
            break;
          }
        }
      }
      const base = DEFAULT_BREED_FEEL[idx];
      const ext = this.breedDefs[idx] || {};
      return Object.assign({}, base, {
        walk: ext.walk || base.walk,
        scale: Array.isArray(ext.scale) ? ext.scale[2] : 1.0,
      });
    }

    setBreed(idxOrId, morphWeights, rootScale) {
      const prevWalk = this._breedFeel.walk;
      this._breedIdx = typeof idxOrId === "number" ? idxOrId : this._breedIdx;
      this._breedFeel = this._resolveBreedFeel(idxOrId);
      if (Array.isArray(morphWeights) && morphWeights.length >= 4) {
        this._morphWeights = [morphWeights[0], morphWeights[1], morphWeights[2], morphWeights[3]];
      }
      if (Number.isFinite(rootScale)) {
        this._rootScale = clamp(rootScale, 0.75, 1.35);
      } else if (Number.isFinite(this._breedFeel.scale)) {
        this._rootScale = this._breedFeel.scale;
      }
      // Preserve normalized gait phase seamlessly on live mid-walk breed switch!
      if (this._activeClip === prevWalk && this._breedFeel.walk !== prevWalk) {
        this._switchClip(this._breedFeel.walk, 0.18, false, false, true);
      }
    }

    setMorphWeights(w) {
      if (Array.isArray(w) && w.length >= 4) {
        this._morphWeights[0] = Number(w[0]) || 0;
        this._morphWeights[1] = Number(w[1]) || 0;
        this._morphWeights[2] = Number(w[2]) || 0;
        this._morphWeights[3] = Number(w[3]) || 0;
      }
    }

    setAmbientLux(lux) {
      this._ambientLux = clamp(Number(lux), 0.05, 1.5);
    }

    resetMood() {
      this._stimLoad = 0;
      this._overstimStage = 0;
      this._bellySwatTimer = 0;
      this._pawPullTimer = 0;
      this._disengageTimer = 0;
      this._skinRippleAmp = 0;
      this._petDragActive = false;
      this._petAfterglowS = 0;
      this._elevatorButt = 0;
      this._lastWarningCue = "";
      this._earL.pitch.pos = 3; this._earL.pitch.vel = 0;
      this._earL.swivel.pos = 2; this._earL.swivel.vel = 0;
      this._earL.splay.pos = 0; this._earL.splay.vel = 0;
      this._earR.pitch.pos = 3; this._earR.pitch.vel = 0;
      this._earR.swivel.pos = 2; this._earR.swivel.vel = 0;
      this._earR.splay.pos = 0; this._earR.splay.vel = 0;
    }

    setPositionAndYaw(x, z, yawRad) {
      const g = this.sampleGroundY(x, z);
      this._catPos.set(x, g.y, z);
      this._lastCatPos.copy(this._catPos);
      this._catYaw = wrapPi(yawRad);
      this._springEye.pos = this._catYaw;
      this._springHead.pos = this._catYaw;
      this._springChest.pos = this._catYaw;
      this._springPelvis.pos = this._catYaw;
      this._springEye.vel = this._springHead.vel = this._springChest.vel = this._springPelvis.vel = 0;
      this._speedSpring.pos = this._speedSpring.vel = 0;
      this._bankSpring.pos = this._bankSpring.vel = 0;
      this._sternumSpring.pos = this._sternumSpring.vel = 0;
      this._pitchSpring.pos = this._pitchSpring.vel = 0;
      this._headPitchSpring.pos = this._headPitchSpring.vel = 0;
      this._headRollSpring.pos = this._headRollSpring.vel = 0;
      this._gazeSlot = "RestNeutral";
      this._gazeDwell = 3.2;
      this._gazeTargetWorld.set(x + Math.sin(this._catYaw) * 1.2, g.y + 0.34, z + Math.cos(this._catYaw) * 1.2);
      this._acousticStim = null;
      this._prevGazeYaw = 0;
      this._prevGazePitch = 0;
      this._orientPulse = 0;
      this._hasMoveTarget = false;
      this._hermitePath = null;
      this._locoState = "IDLE_SETTLED";
      this._histGoalYaw.fill(this._catYaw);
      this._histChestYaw.fill(this._catYaw);
      this._histPelvisYaw.fill(this._catYaw);
      this._elapsedS = 0;
      this._tailPhase = 0;
      for (let i = 0; i < 7; i += 1) {
        this._tailRx[i].pos = this._tailRx[i].vel = 0;
        this._tailRz[i].pos = this._tailRz[i].vel = 0;
      }
    }

    // Exact surface & height query (kills 6 mm off-rug floating!)
    sampleGroundY(x, z) {
      const rc = this._rugConfig;
      const d = Math.hypot(x - rc.centerX, z - rc.centerZ);
      const bevelSpan = Math.max(0.005, rc.botR - rc.topR);
      const rugT = 1.0 - clamp((d - rc.topR) / bevelSpan, 0, 1);
      return {
        y: rc.height * rugT,
        surface: rugT > 0.25 ? "WovenRug" : "Wood",
        softness: rugT,
        friction: 0.84 + 0.16 * rugT,
      };
    }

    // Request grounded posture change (BFS routed through legal transitions)
    requestPosture(targetPosture) {
      const canon = this._canonicalPostureName(targetPosture);
      if (canon === this._posture && this._postureQueue.length === 0) return;
      this._targetPosture = canon;
      this._postureQueue = findPosturePath(this._posture, canon);
      if (canon !== "Idle_Stand") {
        this._hasMoveTarget = false;
        this._hermitePath = null;
        if (this._locoState !== "IDLE_SETTLED") {
          this._locoState = "DECEL_SETTLE";
          this._stateTimer = 0;
        }
      }
    }

    _canonicalPostureName(p) {
      if (!p) return "Idle_Stand";
      const s = String(p);
      if (s === "Sleep_Curl" || s === "Flop_Melt" || s === "CurledBall" || s === "SideSprawl" || s === "BellyUp" || s === "sleep") return "Sleep_Curl";
      if (s === "Loaf_Rest" || s === "Sit_Loaf" || s === "Loaf" || s === "loaf") return "Loaf_Rest";
      if (s === "Sit_Alert" || s === "Sit" || s === "sit") return "Sit_Alert";
      if (s === "Wake_Stretch" || s === "StretchWake") return "Wake_Stretch";
      if (s === "Eat_Kibble" || s === "Eat_Drink" || s === "Eat") return "Eat_Kibble";
      if (s === "Drink_Lap" || s === "Drink") return "Drink_Lap";
      if (s === "Groom_Face" || s === "Groom") return "Groom_Face";
      if (s === "Play_Pounce" || s === "Pounce") return "Play_Pounce";
      if (s === "Happy_Purr" || s === "Purr") return "Happy_Purr";
      return "Idle_Stand";
    }

    // Walk to target (automatically wakes/stands through grounded posture graph first!)
    walkTo(x, z, opts) {
      const o = opts && typeof opts === "object" ? opts : {};
      const g = this.sampleGroundY(x, z);
      this._targetPos.set(x, g.y, z);
      this._hasMoveTarget = true;
      this._arrivalYaw = Number.isFinite(o.arrivalYaw) ? wrapPi(o.arrivalYaw) : null;
      this._pendingPostureOnArrival = o.arrivalPosture ? this._canonicalPostureName(o.arrivalPosture) : null;

      // Immediately cue eyes/ears toward target even while waking up!
      this._gazeTargetWorld.set(x, g.y + 0.16, z);
      this._gazeSlot = o.gazeSlot || "MotionTransient";
      this._gazeDwell = 2.0;
      this._orientPulse = Math.max(this._orientPulse, 0.22);
      this.notifyAcousticEvent(x, g.y + 0.05, z);

      // NEVER spin a sleeping/loafing/sitting cat on frame 1! Route to Idle_Stand first!
      if (this._posture !== "Idle_Stand") {
        this._targetPosture = "Idle_Stand";
        this._postureQueue = findPosturePath(this._posture, "Idle_Stand");
      } else {
        this._planSteerRegime(o.caution || 0.25);
      }
    }

    stopLocomotion() {
      this._hasMoveTarget = false;
      this._hermitePath = null;
      if (this._speedSpring.pos > 0.10) {
        this._locoState = "ABRUPT_BRAKE";
        this._stateTimer = 0;
      } else if (this._locoState !== "IDLE_SETTLED") {
        this._locoState = "DECEL_SETTLE";
        this._stateTimer = 0;
      }
    }

    notifyAcousticEvent(x, y, z) {
      this._acousticStim = {
        pos: new this.THREE.Vector3(x, y, z),
        age: 0,
        ttl: 1.4,
      };
    }

    triggerSlowBlink() {
      if (this._overstimStage >= 2) return false;
      this._blinkMode = "SlowBlink";
      this._blinkPhase = 0.001;
      this._blinkDur = 2.0;
      this._followUpHalfBlink = 0;
      return true;
    }

    // ── Stage 7: 10-Zone Anatomical Pet Classifier (works at ANY 360° orbit angle!) ──
    classifyPetZone(hitInfo) {
      if (!hitInfo || typeof hitInfo !== "object") {
        return { code: PET_ZONES.None, name: "None", hitSideX: 0 };
      }
      const boneName = String(hitInfo.boneName || "");
      let lx = 0, ly = 0.22, lz = 0;
      let nx = 0, ny = 1, nz = 0;

      if (hitInfo.localPoint) {
        lx = Number(hitInfo.localPoint.x || 0);
        ly = Number(hitInfo.localPoint.y || 0);
        lz = Number(hitInfo.localPoint.z || 0);
      } else if (hitInfo.worldPoint) {
        // Transform world point into cat-local frame (+X = cat LEFT, +Y = UP, +Z = FWD)
        const dx = hitInfo.worldPoint.x - this._catPos.x;
        const dy = hitInfo.worldPoint.y - this._catPos.y;
        const dz = hitInfo.worldPoint.z - this._catPos.z;
        const cy = Math.cos(-this._catYaw);
        const sy = Math.sin(-this._catYaw);
        lx = (dx * cy + dz * sy) / this._rootScale;
        ly = dy / this._rootScale;
        lz = (-dx * sy + dz * cy) / this._rootScale;
      }

      if (hitInfo.localNormal) {
        nx = Number(hitInfo.localNormal.x || 0);
        ny = Number(hitInfo.localNormal.y || 0);
        nz = Number(hitInfo.localNormal.z || 0);
      } else if (hitInfo.worldNormal) {
        const cy = Math.cos(-this._catYaw);
        const sy = Math.sin(-this._catYaw);
        nx = hitInfo.worldNormal.x * cy + hitInfo.worldNormal.z * sy;
        ny = hitInfo.worldNormal.y;
        nz = -hitInfo.worldNormal.x * sy + hitInfo.worldNormal.z * cy;
      }

      const nLen = Math.hypot(nx, ny, nz);
      if (nLen > 1e-5) { nx /= nLen; ny /= nLen; nz /= nLen; }
      const hitSideX = clamp(lx * 14.0, -1, 1);

      // 1. Direct bone-guided classification (exact for skinned meshes!)
      if (/^Ear_[LR]/i.test(boneName)) {
        return { code: PET_ZONES.Ears, name: "Ears", hitSideX };
      }
      if (/^Tail[2-7]/i.test(boneName)) {
        return { code: PET_ZONES.TailShaft, name: "TailShaft", hitSideX };
      }
      if (/^(ForeDigits|HindDigits|Carpus|Hock|Forearm|Paw_|Shin_)/i.test(boneName)) {
        return { code: PET_ZONES.Paws, name: "Paws", hitSideX };
      }
      if (/^Belly_Pouch/i.test(boneName)) {
        return { code: PET_ZONES.Belly, name: "Belly", hitSideX };
      }
      if (/^Jaw/i.test(boneName)) {
        return { code: PET_ZONES.Chin, name: "Chin", hitSideX };
      }
      if (/^Head/i.test(boneName)) {
        if (ny < -0.25) return { code: PET_ZONES.Chin, name: "Chin", hitSideX };
        if (Math.abs(nx) > 0.45 && ly < 0.36) return { code: PET_ZONES.Cheek, name: "Cheek", hitSideX };
        if (ly > 0.37 && Math.abs(lx) > 0.025) return { code: PET_ZONES.Ears, name: "Ears", hitSideX };
        return { code: PET_ZONES.Forehead, name: "Forehead", hitSideX };
      }
      if (/^Neck/i.test(boneName)) {
        return { code: PET_ZONES.NeckChest, name: "NeckChest", hitSideX };
      }
      if (/^Tail1/i.test(boneName) || (/^Pelvis/i.test(boneName) && ny > -0.10)) {
        return { code: PET_ZONES.TailBase, name: "TailBase", hitSideX };
      }
      if (/^(Spine|Chest)/i.test(boneName)) {
        if (ny < -0.38) return { code: PET_ZONES.Belly, name: "Belly", hitSideX };
        if (/^Chest/i.test(boneName) && (nz > 0.45 || ny < -0.10)) {
          return { code: PET_ZONES.NeckChest, name: "NeckChest", hitSideX };
        }
        return { code: PET_ZONES.Back, name: "Back", hitSideX };
      }

      // 2. Pure geometric anatomical fallback (invariant to orbit angle because lx/ly/lz are cat-local!)
      // Tail region (behind rump z < -0.16)
      if (lz < -0.22) {
        return { code: PET_ZONES.TailShaft, name: "TailShaft", hitSideX };
      }
      if (lz < -0.12 && ly > 0.16 && ny > -0.10) {
        return { code: PET_ZONES.TailBase, name: "TailBase", hitSideX };
      }
      // Paws (low extremities y < 0.105)
      if (ly < 0.105 && Math.abs(lz) > 0.04) {
        return { code: PET_ZONES.Paws, name: "Paws", hitSideX };
      }
      // Head region (forward z > 0.145, high y > 0.24)
      if (lz > 0.145 && ly > 0.24) {
        if (ly > 0.375 && Math.abs(lx) > 0.022) {
          return { code: PET_ZONES.Ears, name: "Ears", hitSideX };
        }
        if (ny < -0.25 || (ly < 0.295 && lz > 0.175)) {
          return { code: PET_ZONES.Chin, name: "Chin", hitSideX };
        }
        if (Math.abs(nx) > 0.42 || Math.abs(lx) > 0.036) {
          return { code: PET_ZONES.Cheek, name: "Cheek", hitSideX };
        }
        return { code: PET_ZONES.Forehead, name: "Forehead", hitSideX };
      }
      // Neck & front chest ruff (0.08 < z <= 0.16)
      if (lz > 0.075 && (ny < 0.25 || nz > 0.35 || ly < 0.27)) {
        return { code: PET_ZONES.NeckChest, name: "NeckChest", hitSideX };
      }
      // Ventral belly (normal downward or low mid-trunk)
      if (ny < -0.38 || (ly < 0.155 && lz > -0.12 && lz < 0.10)) {
        return { code: PET_ZONES.Belly, name: "Belly", hitSideX };
      }
      return { code: PET_ZONES.Back, name: "Back", hitSideX };
    }

    // Orbit-locking drag-petting handlers
    beginCatDrag(hitInfo) {
      const cls = this.classifyPetZone(hitInfo);
      if (cls.code === PET_ZONES.None) {
        return { lockOrbit: false, zone: cls };
      }
      this._petDragActive = true;
      this._petZone = cls.code;
      this._petHitSideX = cls.hitSideX;
      this._petStrokeSpeed = 0.10;
      this._petGrainAlign = 0.8;
      this._petHoldS = 0;
      if (hitInfo.worldPoint) {
        this._petLastWorld.set(hitInfo.worldPoint.x, hitInfo.worldPoint.y, hitInfo.worldPoint.z);
        this._petActivePosWorld.copy(this._petLastWorld);
      }
      // Immediately check aversive belly/paw hit
      if (cls.code === PET_ZONES.Belly && this._trust < this._breedFeel.bellyGate) {
        this._bellySwatTimer = 0.65;
        this._stimLoad = clamp(this._stimLoad + 0.22, 0, 1);
      } else if (cls.code === PET_ZONES.Paws && this._trust < 0.80) {
        this._pawPullTimer = 0.55;
        this._stimLoad = clamp(this._stimLoad + 0.14, 0, 1);
      } else if (cls.code === PET_ZONES.Ears) {
        this._earFlickSide = cls.hitSideX >= 0 ? -1 : 1;
        this._earFlickPhase = 0.001;
      }
      return { lockOrbit: true, zone: cls };
    }

    moveCatDrag(hitInfo, dt) {
      if (!this._petDragActive) return null;
      const safeDt = clamp(dt || 0.016, 0.004, 0.1);
      const cls = this.classifyPetZone(hitInfo);
      if (cls.code !== PET_ZONES.None) {
        this._petZone = cls.code;
        this._petHitSideX = cls.hitSideX;
      }
      if (hitInfo && hitInfo.worldPoint) {
        const vx = (hitInfo.worldPoint.x - this._petLastWorld.x) / safeDt;
        const vy = (hitInfo.worldPoint.y - this._petLastWorld.y) / safeDt;
        const vz = (hitInfo.worldPoint.z - this._petLastWorld.z) / safeDt;
        const spd = Math.hypot(vx, vy, vz);
        this._petStrokeSpeed = lerp(this._petStrokeSpeed, clamp(spd, 0, 2.5), 0.35);
        // Fur grain flows head->tail = -catForward in world space
        const grainX = -Math.sin(this._catYaw);
        const grainZ = -Math.cos(this._catYaw);
        if (spd > 0.025) {
          const inv = 1.0 / spd;
          this._petGrainAlign = clamp(vx * inv * grainX + vz * inv * grainZ, -1, 1);
          this._petActiveDirWorld.set(vx * inv, vy * inv, vz * inv);
        } else {
          this._petGrainAlign = 0.5;
        }
        this._petLastWorld.set(hitInfo.worldPoint.x, hitInfo.worldPoint.y, hitInfo.worldPoint.z);
        this._petActivePosWorld.copy(this._petLastWorld);
      }
      return {
        zone: cls.code,
        zoneName: cls.name,
        strokeSpeed: this._petStrokeSpeed,
        grainAlign: this._petGrainAlign,
        overstimStage: this._overstimStage,
      };
    }

    endCatDrag() {
      const wasActive = this._petDragActive;
      this._petDragActive = false;
      if (wasActive) {
        this._petAfterglowS = this._overstimStage <= 1 ? 1.6 : 0.4;
      }
      return { lockOrbit: false, lastZone: PET_ZONE_NAMES[this._petZone] || "None" };
    }

    // ── Main Per-Frame Evaluation (All 7 Layered Stages!) ──
    update(dtRaw, inputs) {
      const dt = clamp(Number(dtRaw) || 0.016, 0.001, 0.05);
      const inp = inputs && typeof inputs === "object" ? inputs : {};
      const snap = inp.snapshot || null;
      const catSnap = snap && snap.cat ? snap.cat : null;
      const drives = snap && snap.drives ? snap.drives : null;
      const audioSnap = snap && snap.audio ? snap.audio : null;
      const audioSync = inp.audioSync || null;

      this._elapsedS += dt;
      this._pawEvents.length = 0;

      if (drives && Number.isFinite(drives.trust)) {
        this._trust = clamp(drives.trust, 0, 1);
      }
      if (Number.isFinite(inp.ambientLux)) {
        this._ambientLux = clamp(inp.ambientLux, 0.05, 1.5);
      }
      if (audioSnap && Number.isFinite(audioSnap.breathing_phase)) {
        this._breathPhase = ((audioSnap.breathing_phase % 1) + 1) % 1;
      } else {
        const bpm = (catSnap && Number.isFinite(catSnap.breathing_bpm)) ? catSnap.breathing_bpm : 24;
        this._breathPhase = (this._breathPhase + (bpm / 60.0) * dt) % 1.0;
      }

      // Sync external overstimulation stage if core simulation provides one, else run local 6-stage hysteresis
      this._stepPettingAndOverstim(dt, catSnap);

      // ── STAGE 1: Grounded Posture Routing & Base Clip Sampling + Inertialization ──
      this._stepPostureRouter(dt);

      // ── STAGE 2: 8-State Inertia Locomotion FSM + 3-Regime Steering + Grounding ──
      this._stepLocomotionFsm(dt, inp);

      // Evaluate base clip into flat local pose buffer + critically-damped inertializer
      this._evaluateStage1BasePose(dt);

      // ── STAGE 3: Procedural C/S-Curve Spine Bending + Inward Bank ──
      this._stepHeadingSpringsAndSpine(dt, inp);

      // ── STAGE 4: 3D Eye-Before-Head Attention Arbiter + Vergence + Morph Pivot Safety ──
      this._stepAttentionAndEyes(dt, inp, catSnap);

      // ── STAGE 5: Unilateral Dual-Ear Radar & Emotional Vocabulary ──
      this._stepDualEars(dt, inp, catSnap);

      // ── STAGE 6: 7-Joint Spring-Chain Emotional Tail Solver + Floor Clamp (y >= 0.015) ──
      this._stepTailChain(dt, catSnap);

      // ── STAGE 7: Absolute Eyelid Ownership + Breathing + Jaw Sync + Pet Zone Overlays ──
      this._stepEyelidsBreathJawAndPetPose(dt, catSnap, audioSync);

      // Commit clean local TRS buffer directly to Three.js skeleton bones (ZERO Euler +=!)
      this._commitPoseToBones(dt);

      // Update world matrices & live 5-point floor contact AO positions + tail floor clamp check
      this._updateWorldContactsAndFurInertia(dt);

      return this.getDebugState();
    }

    _stepPettingAndOverstim(dt, catSnap) {
      if (this._disengageTimer > 0) this._disengageTimer = Math.max(0, this._disengageTimer - dt);
      if (this._petAfterglowS > 0) this._petAfterglowS = Math.max(0, this._petAfterglowS - dt);
      if (this._bellySwatTimer > 0) this._bellySwatTimer = Math.max(0, this._bellySwatTimer - dt);
      if (this._pawPullTimer > 0) this._pawPullTimer = Math.max(0, this._pawPullTimer - dt);

      const zoneStimTable = [0, 0.28, 0.30, 0.36, 0.80, 1.18, 2.75, 1.80, 0.72, 0.40, 2.10];
      if (this._petDragActive && this._petZone !== PET_ZONES.None) {
        this._petHoldS += dt;
        if (this._petZone === PET_ZONES.TailBase) {
          this._petTailBaseDwellS += dt;
        } else {
          this._petTailBaseDwellS = Math.max(0, this._petTailBaseDwellS - dt * 2.0);
        }
        let zGain = zoneStimTable[this._petZone] || 0.5;
        if (this._petZone === PET_ZONES.Belly && this._trust >= this._breedFeel.bellyGate) zGain = 0.55;
        if (this._petZone === PET_ZONES.Paws && this._trust >= 0.82) zGain = 0.50;
        if (this._petZone === PET_ZONES.TailBase && this._petTailBaseDwellS > 3.0) zGain = 1.85;

        // Direction & speed multipliers (against-fur & frantic scrub escalate rapidly!)
        const dirMul = this._petGrainAlign < -0.25 && this._petZone !== PET_ZONES.Chin
          ? 2.35
          : this._petGrainAlign > 0.35 ? 1.0 : 1.35;
        const spd = this._petStrokeSpeed;
        const spdMul = spd < 0.04 ? 0.35 : spd <= 0.32 ? 1.0 : 1.0 + 2.4 * (spd - 0.32);

        const dStim = 0.075 * zGain * dirMul * spdMul * this._breedFeel.stimMul * dt;
        this._stimLoad = clamp(this._stimLoad + dStim, 0, 1);

        if (this._petZone === PET_ZONES.TailBase && this._overstimStage <= 2) {
          this._elevatorButt = lerp(this._elevatorButt, 1.0, clamp(dt * 6.0, 0, 1));
        } else {
          this._elevatorButt = lerp(this._elevatorButt, 0.0, clamp(dt * 4.5, 0, 1));
        }
        if (this._petGrainAlign < -0.25 && (this._petZone === PET_ZONES.Back || this._petZone === PET_ZONES.TailBase)) {
          this._skinRippleAmp = Math.max(this._skinRippleAmp, 0.65);
        }
      } else {
        this._petTailBaseDwellS = Math.max(0, this._petTailBaseDwellS - dt);
        this._elevatorButt = lerp(this._elevatorButt, 0.0, clamp(dt * 4.0, 0, 1));
        const halfLife = this._posture === "Groom_Face" ? 25.0 : 52.0;
        this._stimLoad *= Math.exp(-Math.LN2 * dt / halfLife);
      }

      // Schmitt-trigger hysteresis stage transitions (zero threshold chatter!)
      let st = this._overstimStage;
      while (st < 6 && this._stimLoad >= OVERSTIM_ENTER[st + 1]) st += 1;
      while (st > 0 && this._stimLoad < OVERSTIM_EXIT[st]) st -= 1;

      if (catSnap && Number.isFinite(catSnap.overstim_stage)) {
        st = Math.max(st, clamp(Math.trunc(catSnap.overstim_stage), 0, 6));
      }

      const prevStage = this._overstimStage;
      this._overstimStage = st;

      if (st >= 2 && st <= 4) {
        this._skinRippleAmp = Math.max(this._skinRippleAmp, st === 2 ? 0.85 : st === 3 ? 0.55 : 0.30);
        this._skinRipplePhase += dt * 13.8;
      } else {
        this._skinRippleAmp *= Math.exp(-dt * 4.0);
      }

      // Stage 5 warning hiss / swat; Stage 6 immediate cancel & retreat!
      if (st >= 5 && prevStage < 5) {
        this._lastWarningCue = "Warning swat — give me space";
        if (this._onVocal) this._onVocal("HissSoft", { intensity: 0.72 });
      }
      if (st >= 6 && prevStage < 6) {
        this._petDragActive = false;
        this._petAfterglowS = 0;
        this._disengageTimer = 14.0;
        this._lastWarningCue = "Overstimulated — retreating to cool off";
        if (this._onVocal) this._onVocal("HissSoft", { intensity: 0.85 });
        // Walk away 0.9 m opposite facing
        const retreatYaw = wrapPi(this._catYaw + Math.PI * 0.82);
        const rx = clamp(this._catPos.x + Math.sin(retreatYaw) * 0.85, -1.2, 1.2);
        const rz = clamp(this._catPos.z + Math.cos(retreatYaw) * 0.85, -1.2, 1.2);
        this.walkTo(rx, rz, { arrivalPosture: "Groom_Face", caution: 0.75 });
      } else if (st === 2) {
        this._lastWarningCue = "Back fur ripples along spine";
      } else if (st === 3) {
        this._lastWarningCue = "Tail lashes briskly";
      } else if (st === 4) {
        this._lastWarningCue = "Airplane ears — glaring at hand";
      } else if (st <= 1) {
        this._lastWarningCue = "";
      }
    }

    _stepPostureRouter(dt) {
      if (this._postureQueue.length > 0) {
        const edge = this._postureQueue[0];
        if (this._activeClip !== edge.clip) {
          this._switchClip(edge.clip, 0.20, Boolean(edge.oneShot), Boolean(edge.reverse), false);
          this._clipDur = Math.max(0.15, edge.dur || this._getClipDuration(edge.clip));
        }
        if (this._clipTime >= this._clipDur - 1e-4) {
          this._posture = edge.to;
          this._postureQueue.shift();
          if (this._postureQueue.length === 0) {
            this._switchClip(this._posture, 0.22, false, false, false);
            if (this._posture === "Idle_Stand" && this._hasMoveTarget) {
              this._planSteerRegime(0.25);
            }
          }
        }
      }
    }

    _planSteerRegime(caution) {
      const dx = this._targetPos.x - this._catPos.x;
      const dz = this._targetPos.z - this._catPos.z;
      const dist = Math.hypot(dx, dz);
      if (dist < 0.035) {
        this._hasMoveTarget = false;
        this._locoState = "IDLE_SETTLED";
        return;
      }
      const desiredYaw = Math.atan2(dx, dz);
      const dYaw = wrapPi(desiredYaw - this._springChest.pos);
      const absDYaw = Math.abs(dYaw);

      // 3-Regime Steering classification (R1 Micro-step / R2 Hermite Arc / R3 C-Spine Fold Turn)
      if (dist < 0.22 && absDYaw < 110 * DEG2RAD) {
        this._steerRegime = "R1_MICRO_STEP";
        this._hermitePath = null;
      } else if (absDYaw > 115 * DEG2RAD) {
        this._steerRegime = "R3_FOLD_TURN";
        this._foldDir = dYaw >= 0 ? 1 : -1;
        this._foldPhase = 0;
        const endYaw = this._arrivalYaw !== null ? this._arrivalYaw : desiredYaw;
        this._hermitePath = buildHermiteArc(this._catPos.x, this._catPos.z, desiredYaw, this._targetPos.x, this._targetPos.z, endYaw, 0);
      } else {
        this._steerRegime = "R2_HERMITE_ARC";
        const endYaw = this._arrivalYaw !== null ? this._arrivalYaw : desiredYaw;
        const flank = (dYaw >= 0 ? 1 : -1) * (0.04 + 0.14 * clamp(caution || 0.2, 0, 1)) * Math.min(dist / 0.8, 1.0);
        this._hermitePath = buildHermiteArc(this._catPos.x, this._catPos.z, this._springChest.pos, this._targetPos.x, this._targetPos.z, endYaw, flank);
      }

      if (this._locoState === "IDLE_SETTLED" || this._locoState === "DECEL_SETTLE" || this._locoState === "ABRUPT_BRAKE") {
        // Always telegraph look BEFORE moving!
        this._locoState = "TELEGRAPH_LOOK";
        this._stateTimer = 0;
      } else if (this._locoState === "CRUISE" && absDYaw > 55 * DEG2RAD && dist > 0.24) {
        // Mid-cruise reversal: brake cleanly before turning (ZERO forward ice-skate!)
        this._locoState = "ABRUPT_BRAKE";
        this._stateTimer = 0;
      }
    }

    _stepLocomotionFsm(dt, inp) {
      const bf = this._breedFeel;
      const toyActive = Boolean(inp.toyActive);
      const isLocomotionLocked = this._posture !== "Idle_Stand" || this._postureQueue.length > 0;

      // Never spin or move a sleeping/loafing/sitting cat!
      if (isLocomotionLocked) {
        stepCritDamped(this._speedSpring, 0, bf.omegaBrake, dt);
        this._turnRate = 0;
        this._lastAccel = 0;
        return;
      }

      const dx = this._targetPos.x - this._catPos.x;
      const dz = this._targetPos.z - this._catPos.z;
      const dist = Math.hypot(dx, dz);
      const directYaw = dist > 1e-4 ? Math.atan2(dx, dz) : this._catYaw;
      const prevSpeed = this._speedSpring.pos;
      this._stateTimer += dt;

      // Update Ornstein-Uhlenbeck subtle stride pacing variance (zero hovercraft flat speed!)
      const ouTau = 2.0;
      const ouSig = 0.055;
      const eOu = Math.exp(-dt / ouTau);
      const randNorm = (Math.sin(this._elapsedS * 7.31) + Math.cos(this._elapsedS * 11.93)) * 0.5;
      this._ouPace = this._ouPace * eOu + ouSig * Math.sqrt(Math.max(0, 1 - eOu * eOu)) * randNorm;
      const paceMul = clamp(1.0 + this._ouPace, 0.88, 1.12);

      const walkClip = toyActive ? "Trot_Play" : bf.walk;
      const natSpd = bf.natSpeed * this._rootScale * (toyActive ? 1.38 : 1.0);
      const natStride = bf.stride * this._rootScale;
      const anticDur = toyActive ? bf.anticS * 0.55 : bf.anticS;

      let kappaPath = 0;
      let desiredChestYaw = this._springChest.pos;
      let targetSpeed = 0;
      let desiredPelvisLagHold = false;

      switch (this._locoState) {
        case "IDLE_SETTLED": {
          targetSpeed = 0;
          desiredChestYaw = this._catYaw;
          if (this._hasMoveTarget && dist > 0.045) {
            this._planSteerRegime(0.25);
          } else {
            // Ensure neutral stand clip when settled (unless petting overlay active)
            if (this._activeClip !== "Idle_Stand" && !this._petDragActive) {
              this._switchClip("Idle_Stand", 0.28, false, false, false);
            }
          }
          break;
        }

        case "TELEGRAPH_LOOK": {
          // Stage 2 telegraph beat: eyes & head lead toward destination while all 4 paws stay locked!
          targetSpeed = 0;
          desiredChestYaw = this._catYaw;
          // Subtle preparatory sternum load before lifting first paw
          stepUnderDamped(this._sternumSpring, -0.004, bf.sternumOmega, bf.sternumZeta, dt);
          if (!this._hasMoveTarget || dist <= 0.035) {
            this._locoState = "IDLE_SETTLED";
            break;
          }
          if (this._stateTimer >= anticDur) {
            this._stateTimer = 0;
            if (this._steerRegime === "R3_FOLD_TURN") {
              this._locoState = "TURN_CASCADE";
              this._foldPhase = 0;
              this._switchClip(this._foldDir >= 0 ? "Turn_Left_90" : "Turn_Right_90", 0.16, false, false, false);
            } else {
              this._locoState = "START_STEP";
              this._switchClip(walkClip, 0.20, false, false, true);
            }
          }
          break;
        }

        case "TURN_CASCADE": {
          // Tight-space C-spine fold turn: chest leads sharply while pelvis lags -> peels out smoothly!
          const angErr = wrapPi(directYaw - this._springChest.pos);
          this._foldPhase += dt;
          desiredChestYaw = directYaw;
          // Hold pelvis slightly pinned during initial deep C-fold (0..0.34 s) for realistic hind lag!
          desiredPelvisLagHold = this._foldPhase < 0.34;
          kappaPath = clamp(Math.sign(angErr || this._foldDir) * 3.8, -6, 6);
          targetSpeed = this._foldPhase > 0.30 ? natSpd * 0.28 : 0.0;

          const turnClip = (angErr >= 0 ? "Turn_Left_90" : "Turn_Right_90");
          if (this._activeClip !== turnClip) {
            this._switchClip(turnClip, 0.16, false, false, true);
          }
          // Advance turn clip phase locked strictly to angular velocity (zero moonwalk!)
          const dPhiTurn = (Math.abs(this._springChest.vel) * dt) / (Math.PI * 0.55);
          this._prevGaitPhase = this._gaitPhase;
          this._gaitPhase = (this._gaitPhase + Math.max(0, dPhiTurn)) % 1.0;

          if (Math.abs(angErr) < 28 * DEG2RAD || this._foldPhase > 1.35) {
            this._stateTimer = 0;
            if (dist > 0.08) {
              this._steerRegime = "R2_HERMITE_ARC";
              const endYaw = this._arrivalYaw !== null ? this._arrivalYaw : directYaw;
              this._hermitePath = buildHermiteArc(this._catPos.x, this._catPos.z, this._springChest.pos, this._targetPos.x, this._targetPos.z, endYaw, 0);
              this._locoState = "CRUISE";
              this._switchClip(walkClip, 0.20, false, false, true);
            } else {
              this._locoState = "DECEL_SETTLE";
            }
          }
          break;
        }

        case "START_STEP": {
          // Delayed hind thrust: first 90 ms gently unloads paw, then accelerates cleanly to 85% cruise
          const la = this._hermitePath
            ? sampleHermiteLookahead(this._hermitePath, this._catPos.x, this._catPos.z, 0.22)
            : { tx: Math.sin(directYaw), tz: Math.cos(directYaw), kappa: 0 };
          desiredChestYaw = Math.atan2(la.tx, la.tz);
          kappaPath = la.kappa;
          const ramp = smoothstep(0.06, 0.32, this._stateTimer);
          targetSpeed = natSpd * (0.14 + 0.76 * ramp);
          if (this._activeClip !== walkClip) {
            this._switchClip(walkClip, 0.18, false, false, true);
          }
          if (this._stateTimer >= 0.32 || dist <= natStride * 0.85) {
            this._stateTimer = 0;
            this._locoState = dist <= natStride * 0.85 ? "DECEL_PREP" : "CRUISE";
          }
          break;
        }

        case "CRUISE": {
          const lookDist = clamp(0.18 + 0.30 * prevSpeed, 0.18, 0.38);
          const la = this._hermitePath
            ? sampleHermiteLookahead(this._hermitePath, this._catPos.x, this._catPos.z, lookDist)
            : { tx: Math.sin(directYaw), tz: Math.cos(directYaw), kappa: 0 };
          desiredChestYaw = Math.atan2(la.tx, la.tz);
          kappaPath = la.kappa;

          // GRF surge-and-brake velocity ripple (mean = 1.000, peaks post-hind-push, dips post-fore-TD!)
          const grfRipple = 1.0 + bf.aGrf * Math.cos(4.0 * Math.PI * (this._gaitPhase - 0.07));
          // Smooth curve slowdown (NEVER drops to 0 mid-arc: v_min >= 0.38 * v_cruise!)
          const curveSlow = Math.max(0.42, 1.0 / (1.0 + 0.16 * Math.abs(kappaPath)));
          targetSpeed = natSpd * paceMul * grfRipple * curveSlow;

          if (this._activeClip !== walkClip) {
            this._switchClip(walkClip, 0.20, false, false, true);
          }
          const dDecelTrigger = Math.max(0.24, 0.90 * natStride);
          if (!this._hasMoveTarget) {
            this._locoState = "DECEL_SETTLE";
            this._stateTimer = 0;
          } else if (dist <= dDecelTrigger) {
            this._locoState = "DECEL_PREP";
            this._stateTimer = 0;
          }
          break;
        }

        case "ABRUPT_BRAKE": {
          targetSpeed = 0;
          desiredChestYaw = this._catYaw;
          stepUnderDamped(this._sternumSpring, -0.008, bf.sternumOmega, bf.sternumZeta, dt);
          if (this._speedSpring.pos < 0.025 || this._stateTimer > 0.32) {
            this._speedSpring.pos = 0;
            this._speedSpring.vel = 0;
            this._stateTimer = 0;
            if (this._hasMoveTarget && dist > 0.05) {
              this._planSteerRegime(0.25);
            } else {
              this._locoState = "DECEL_SETTLE";
            }
          }
          break;
        }

        case "DECEL_PREP": {
          // Stride-length warper lands final forepaw within ±1.5 cm of target!
          const halfStride = Math.max(0.10, 0.5 * natStride);
          const stepsLeft = Math.max(1, Math.round(dist / halfStride));
          this._strideWarp = clamp(dist / (stepsLeft * halfStride), 0.65, 1.15);
          desiredChestYaw = this._arrivalYaw !== null && dist < 0.14 ? this._arrivalYaw : directYaw;
          const vReq = Math.sqrt(Math.max(0, 2.0 * 0.85 * Math.max(0, dist - 0.03)));
          targetSpeed = Math.min(natSpd, Math.max(0.08, vReq));

          // Enter SETTLE_STEP cleanly right at forepaw touchdown (phi ~ 0.22 or 0.72) or close target
          const nearForeTd = Math.abs(this._gaitPhase - 0.22) < 0.08 || Math.abs(this._gaitPhase - 0.72) < 0.08;
          if (dist <= 0.035 || (dist <= 0.11 && nearForeTd)) {
            this._locoState = "DECEL_SETTLE";
            this._stateTimer = 0;
          }
          break;
        }

        case "DECEL_SETTLE": {
          targetSpeed = 0;
          desiredChestYaw = this._arrivalYaw !== null ? this._arrivalYaw : this._catYaw;
          this._strideWarp = 1.0;
          if (this._speedSpring.pos < 0.012 && this._stateTimer >= bf.settleS * 0.65) {
            this._speedSpring.pos = 0;
            this._speedSpring.vel = 0;
            this._hasMoveTarget = false;
            this._hermitePath = null;
            this._locoState = "IDLE_SETTLED";
            if (this._pendingPostureOnArrival) {
              const nextP = this._pendingPostureOnArrival;
              this._pendingPostureOnArrival = null;
              this.requestPosture(nextP);
            } else {
              this._switchClip("Idle_Stand", 0.28, false, false, false);
            }
          }
          break;
        }

        default:
          this._locoState = "IDLE_SETTLED";
          break;
      }

      // Advance framerate-invariant critically-damped ground speed
      const omegaSpd = targetSpeed >= this._speedSpring.pos ? bf.omegaAccel : bf.omegaBrake;
      stepCritDamped(this._speedSpring, targetSpeed, omegaSpd, dt);
      if (this._speedSpring.pos < 0.001) this._speedSpring.pos = 0;
      const curSpd = this._speedSpring.pos;
      this._lastAccel = (curSpd - prevSpeed) / dt;

      // Store steering targets for Stage 3 decoupled heading springs
      this._desiredChestYaw = desiredChestYaw;
      this._desiredKappaPath = kappaPath;
      this._desiredPelvisLagHold = desiredPelvisLagHold;

      // Advance cat root position along blend of chest & pelvis heading (zero skating!)
      const moveYaw = wrapPi(this._springPelvis.pos + 0.65 * wrapPi(this._springChest.pos - this._springPelvis.pos));
      const stepDist = curSpd * dt;
      if (stepDist > 1e-6) {
        this._catPos.x += Math.sin(moveYaw) * stepDist;
        this._catPos.z += Math.cos(moveYaw) * stepDist;
      }
      // Sample exact terrain height (zero 6 mm off-rug floating!)
      const ground = this.sampleGroundY(this._catPos.x, this._catPos.z);
      this._catPos.y = ground.y;
      this._catYaw = this._springPelvis.pos;

      // Velocity-locked walk phase advance (ZERO sliding, NO 0.48x clamp!)
      if (this._locoState === "START_STEP" || this._locoState === "CRUISE" || this._locoState === "DECEL_PREP") {
        const effStride = Math.max(0.08, natStride * this._strideWarp);
        const dPhi = (curSpd * dt) / effStride;
        this._prevGaitPhase = this._gaitPhase;
        this._gaitPhase = (this._gaitPhase + dPhi) % 1.0;
        this._checkLateralPawTouchdowns(curSpd / Math.max(0.1, natSpd), ground);
      } else if (this._locoState === "TURN_CASCADE") {
        this._checkLateralPawTouchdowns(clamp(Math.abs(this._springChest.vel) / 2.8, 0.25, 0.85), ground);
      }

      // Sternum impact rebound spring & accel/brake pitch inertia
      stepUnderDamped(this._sternumSpring, 0, bf.sternumOmega, bf.sternumZeta, dt);
      const pitchTgt = clamp(this._lastAccel * 0.055, -5.0 * DEG2RAD, 5.0 * DEG2RAD);
      stepCritDamped(this._pitchSpring, pitchTgt, 9.0, dt);
    }

    _checkLateralPawTouchdowns(speedNorm, ground) {
      // Canonical feline lateral sequence touchdowns: BL(0.00) -> FL(0.22) -> BR(0.50) -> FR(0.72)
      const tdPhases = [0.22, 0.72, 0.00, 0.50]; // [FL, FR, BL, BR]
      const pawNames = ["FL", "FR", "BL", "BR"];
      const p0 = this._prevGaitPhase;
      const p1 = this._gaitPhase;
      if (Math.abs(p1 - p0) < 1e-6) return;

      for (let i = 0; i < 4; i += 1) {
        const td = tdPhases[i];
        const crossed = p1 >= p0
          ? (p0 < td && p1 >= td)
          : (p0 < td || p1 >= td);
        if (crossed) {
          this._pawStance[i] = true;
          // Inject sternum impact impulse on forepaw/hindpaw landing!
          const isFore = i < 2;
          const imp = (isFore ? -this._breedFeel.jFore : -this._breedFeel.jFore * 0.43) * clamp(speedNorm, 0.3, 1.4);
          this._sternumSpring.vel += imp;

          const cp = this._contactPoints[i];
          const surfInfo = this.sampleGroundY(cp.x, cp.z);
          const ev = {
            paw: pawNames[i],
            surface: surfInfo.surface || ground.surface,
            worldPos: [cp.x, surfInfo.y, cp.z],
            intensity: clamp(0.22 + speedNorm * 0.58, 0.18, 1.0),
          };
          this._pawEvents.push(ev);
          if (this._onPawStep) this._onPawStep(ev);
        }
      }
    }

    _getClipDuration(name) {
      const c = this._resolveClip(name);
      return c ? c.duration : 1.0;
    }

    _resolveClip(name) {
      if (this._clips[name]) return this._clips[name];
      const aliases = CLIP_ALIASES[name];
      if (aliases) {
        for (let i = 0; i < aliases.length; i += 1) {
          if (this._clips[aliases[i]]) return this._clips[aliases[i]];
        }
      }
      return this._clips["Idle_Stand"] || this._clips["Idle_LookAround"] || null;
    }

    _switchClip(name, halfLifeS, oneShot, reverse, preservePhase) {
      if (this._activeClip === name && !oneShot) return;
      // Snapshot outgoing pose & velocity into critically-damped inertializer!
      if (this._hasPrevPose) {
        const B = this.boneCount;
        this._inertOmega = 4.0 / clamp(halfLifeS || 0.22, 0.06, 0.65);
        this._inertActive = true;
        // Sample target at new time before computing error
        this._activeClip = name;
        this._clipOneShot = Boolean(oneShot);
        this._clipReverse = Boolean(reverse);
        this._clipDur = this._getClipDuration(name);
        this._clipTime = preservePhase ? this._gaitPhase * this._clipDur : 0;

        this._sampleClipIntoPose(this._activeClip, this._clipTime, this._clipReverse);

        for (let i = 0; i < B; i += 1) {
          const p3 = i * 3;
          const q4 = i * 4;
          this._inertPos[p3]     = this._prevOutPos[p3]     - this._posePos[p3];
          this._inertPos[p3 + 1] = this._prevOutPos[p3 + 1] - this._posePos[p3 + 1];
          this._inertPos[p3 + 2] = this._prevOutPos[p3 + 2] - this._posePos[p3 + 2];
          this._inertVelPos[p3]     = clamp(this._velPos[p3],     -4, 4);
          this._inertVelPos[p3 + 1] = clamp(this._velPos[p3 + 1], -4, 4);
          this._inertVelPos[p3 + 2] = clamp(this._velPos[p3 + 2], -4, 4);

          this._qTmp0.set(this._prevOutQuat[q4], this._prevOutQuat[q4 + 1], this._prevOutQuat[q4 + 2], this._prevOutQuat[q4 + 3]);
          this._qTmp1.set(this._poseQuat[q4], this._poseQuat[q4 + 1], this._poseQuat[q4 + 2], this._poseQuat[q4 + 3]);
          this._qTmp1.conjugate();
          this._qTmp0.multiply(this._qTmp1);
          safeNormalizeQuat(this._qTmp0);
          quatToRotVec(this._qTmp0, this._inertRot, p3);
          this._inertVelRot[p3]     = clamp(this._velRot[p3],     -16, 16);
          this._inertVelRot[p3 + 1] = clamp(this._velRot[p3 + 1], -16, 16);
          this._inertVelRot[p3 + 2] = clamp(this._velRot[p3 + 2], -16, 16);
        }
        return;
      }

      this._activeClip = name;
      this._clipOneShot = Boolean(oneShot);
      this._clipReverse = Boolean(reverse);
      this._clipDur = this._getClipDuration(name);
      this._clipTime = preservePhase ? this._gaitPhase * this._clipDur : 0;
    }

    _sampleClipIntoPose(clipName, sampleTime, reverse) {
      // Reset to clean bind-rest pose (zero carryover across frames!)
      this._posePos.set(this._restPos);
      this._poseQuat.set(this._restQuat);
      this._poseScale.set(this._restScale);

      const clip = this._resolveClip(clipName);
      if (!clip || clip.tracks.length === 0) return;

      const dur = clip.duration;
      const rawT = this._clipOneShot
        ? clamp(sampleTime, 0, dur)
        : ((sampleTime % dur) + dur) % dur;
      const t = reverse ? clamp(dur - rawT, 0, dur) : rawT;

      for (let i = 0; i < clip.tracks.length; i += 1) {
        const tr = clip.tracks[i];
        const times = tr.times;
        const vals = tr.values;
        const n = times.length;
        if (n === 0) continue;

        const k0 = findKeyframeIdx(times, t);
        const k1 = Math.min(n - 1, k0 + 1);
        const dtKey = times[k1] - times[k0];
        const alpha = (tr.isStep || dtKey <= 1e-6) ? 0 : clamp((t - times[k0]) / dtKey, 0, 1);

        if (tr.prop === "position") {
          const o0 = k0 * 3, o1 = k1 * 3, dst = tr.boneIdx * 3;
          this._posePos[dst]     = lerp(vals[o0],     vals[o1],     alpha);
          this._posePos[dst + 1] = lerp(vals[o0 + 1], vals[o1 + 1], alpha);
          this._posePos[dst + 2] = lerp(vals[o0 + 2], vals[o1 + 2], alpha);
        } else if (tr.prop === "scale") {
          const o0 = k0 * 3, o1 = k1 * 3, dst = tr.boneIdx * 3;
          this._poseScale[dst]     = lerp(vals[o0],     vals[o1],     alpha);
          this._poseScale[dst + 1] = lerp(vals[o0 + 1], vals[o1 + 1], alpha);
          this._poseScale[dst + 2] = lerp(vals[o0 + 2], vals[o1 + 2], alpha);
        } else if (tr.prop === "quaternion") {
          const o0 = k0 * 4, o1 = k1 * 4, dst = tr.boneIdx * 4;
          if (alpha <= 1e-6) {
            this._poseQuat[dst]     = vals[o0];
            this._poseQuat[dst + 1] = vals[o0 + 1];
            this._poseQuat[dst + 2] = vals[o0 + 2];
            this._poseQuat[dst + 3] = vals[o0 + 3];
          } else {
            this._qTmp0.set(vals[o0], vals[o0 + 1], vals[o0 + 2], vals[o0 + 3]);
            this._qTmp1.set(vals[o1], vals[o1 + 1], vals[o1 + 2], vals[o1 + 3]);
            // Shortest-arc hemisphere-safe slerp
            if (this._qTmp0.dot(this._qTmp1) < 0) {
              this._qTmp1.set(-this._qTmp1.x, -this._qTmp1.y, -this._qTmp1.z, -this._qTmp1.w);
            }
            this._qTmp0.slerp(this._qTmp1, alpha);
            safeNormalizeQuat(this._qTmp0);
            this._poseQuat[dst]     = this._qTmp0.x;
            this._poseQuat[dst + 1] = this._qTmp0.y;
            this._poseQuat[dst + 2] = this._qTmp0.z;
            this._poseQuat[dst + 3] = this._qTmp0.w;
          }
        }
      }
    }

    _evaluateStage1BasePose(dt) {
      const isGaitDriven = this._locoState === "START_STEP"
        || this._locoState === "CRUISE"
        || this._locoState === "DECEL_PREP"
        || this._locoState === "TURN_CASCADE";

      if (isGaitDriven) {
        this._clipTime = this._gaitPhase * this._getClipDuration(this._activeClip);
      } else {
        this._clipTime += dt;
      }

      this._sampleClipIntoPose(this._activeClip, this._clipTime, this._clipReverse);

      // Apply critically-damped inertialization decay over base clip pose
      if (this._inertActive) {
        const w = this._inertOmega;
        const e = Math.exp(-w * dt);
        const B = this.boneCount;
        let maxResid = 0;
        for (let i = 0; i < B; i += 1) {
          const p3 = i * 3;
          const q4 = i * 4;
          for (let c = 0; c < 3; c += 1) {
            const x0 = this._inertPos[p3 + c];
            const v0 = this._inertVelPos[p3 + c];
            const k = v0 + w * x0;
            const xn = (x0 + k * dt) * e;
            const vn = (v0 - w * k * dt) * e;
            this._inertPos[p3 + c] = xn;
            this._inertVelPos[p3 + c] = vn;
            this._posePos[p3 + c] += xn;
            if (Math.abs(xn) > maxResid) maxResid = Math.abs(xn);

            const r0 = this._inertRot[p3 + c];
            const vr0 = this._inertVelRot[p3 + c];
            const kr = vr0 + w * r0;
            const rn = (r0 + kr * dt) * e;
            const vrn = (vr0 - w * kr * dt) * e;
            this._inertRot[p3 + c] = rn;
            this._inertVelRot[p3 + c] = vrn;
            if (Math.abs(rn) > maxResid) maxResid = Math.abs(rn);
          }
          quatFromRotVec(this._qTmp0, this._inertRot[p3], this._inertRot[p3 + 1], this._inertRot[p3 + 2]);
          this._qTmp1.set(this._poseQuat[q4], this._poseQuat[q4 + 1], this._poseQuat[q4 + 2], this._poseQuat[q4 + 3]);
          this._qTmp0.multiply(this._qTmp1);
          safeNormalizeQuat(this._qTmp0);
          this._poseQuat[q4]     = this._qTmp0.x;
          this._poseQuat[q4 + 1] = this._qTmp0.y;
          this._poseQuat[q4 + 2] = this._qTmp0.z;
          this._poseQuat[q4 + 3] = this._qTmp0.w;
        }
        if (maxResid < 1e-4) this._inertActive = false;
      }
    }

    // Helper: post-multiply local additive quaternion onto a named bone slot (ZERO Euler +=!)
    _mulBoneLocalRot(slotName, rx, ry, rz) {
      const idx = this.boneIndex[slotName];
      if (idx === undefined) return;
      const q4 = idx * 4;
      this._qTmp0.set(this._poseQuat[q4], this._poseQuat[q4 + 1], this._poseQuat[q4 + 2], this._poseQuat[q4 + 3]);
      // Exact composition order verified in Audit 07 §5: Qz(yaw) * Qy(bank/roll) * Qx(pitch)
      if (Math.abs(rz) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 0, 0, 1, rz);
        this._qTmp0.multiply(this._qTmp1);
      }
      if (Math.abs(ry) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 0, 1, 0, ry);
        this._qTmp0.multiply(this._qTmp1);
      }
      if (Math.abs(rx) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 1, 0, 0, rx);
        this._qTmp0.multiply(this._qTmp1);
      }
      safeNormalizeQuat(this._qTmp0);
      this._poseQuat[q4]     = this._qTmp0.x;
      this._poseQuat[q4 + 1] = this._qTmp0.y;
      this._poseQuat[q4 + 2] = this._qTmp0.z;
      this._poseQuat[q4 + 3] = this._qTmp0.w;
    }

    _addBoneLocalPos(slotName, dx, dy, dz) {
      const idx = this.boneIndex[slotName];
      if (idx === undefined) return;
      const p3 = idx * 3;
      this._posePos[p3]     += dx;
      this._posePos[p3 + 1] += dy;
      this._posePos[p3 + 2] += dz;
    }

    _readHistory(buf, delayS) {
      const stepsBack = clamp(Math.round(delayS / this._headingHistDt), 0, this._headingHistLen - 1);
      const idx = (this._headingHistIdx - stepsBack + this._headingHistLen) % this._headingHistLen;
      return buf[idx];
    }

    // ── STAGE 3: Decoupled Causal Heading Springs + Procedural C/S-Curve Spine + Bank ──
    _stepHeadingSpringsAndSpine(dt, inp) {
      const bf = this._breedFeel;
      const isLocomoting = this._locoState !== "IDLE_SETTLED" && this._posture === "Idle_Stand" && this._postureQueue.length === 0;

      // Determine desired world yaw for gaze/turn cascade
      let goalYaw = this._springChest.pos;
      if (this._hasMoveTarget) {
        goalYaw = Math.atan2(this._targetPos.x - this._catPos.x, this._targetPos.z - this._catPos.z);
      } else if (inp.gazeTargetWorld) {
        goalYaw = Math.atan2(inp.gazeTargetWorld.x - this._catPos.x, inp.gazeTargetWorld.z - this._catPos.z);
      } else if (this._gazeSlot !== "RestNeutral") {
        goalYaw = Math.atan2(this._gazeTargetWorld.x - this._catPos.x, this._gazeTargetWorld.z - this._catPos.z);
      }

      // Push live samples into causal 10 ms ring buffer
      this._headingHistAcc += dt;
      while (this._headingHistAcc >= this._headingHistDt) {
        this._headingHistAcc -= this._headingHistDt;
        this._headingHistIdx = (this._headingHistIdx + 1) % this._headingHistLen;
        this._histGoalYaw[this._headingHistIdx] = goalYaw;
        this._histChestYaw[this._headingHistIdx] = this._springChest.pos;
        this._histPelvisYaw[this._headingHistIdx] = this._springPelvis.pos;
      }
      this._histGoalYaw[this._headingHistIdx] = goalYaw;

      // Strict causal delay cascade:
      // Eye: 0 ms -> Head: 50 ms -> Chest: 120 ms -> Pelvis: 240 ms
      const eyeTargetYaw = goalYaw;
      const headDelayedYaw = this._readHistory(this._histGoalYaw, 0.050);
      const chestDelayedYaw = isLocomoting
        ? (this._locoState === "TELEGRAPH_LOOK" ? this._springChest.pos : this._readHistory(this._histGoalYaw, 0.120))
        : this._springChest.pos;

      stepCritDampedAngle(this._springEye, eyeTargetYaw, 44.0, dt);

      const neckMax = 78 * DEG2RAD;
      const clampedHeadGoal = wrapPi(this._springChest.pos + clamp(wrapPi(headDelayedYaw - this._springChest.pos), -neckMax, neckMax));
      stepCritDampedAngle(this._springHead, clampedHeadGoal, 13.5, dt);

      // Chest tracks Pure Pursuit curve tangent (blended with 120 ms causal gate!)
      const activeChestGoal = (isLocomoting && this._locoState !== "TELEGRAPH_LOOK")
        ? (this._locoState === "TURN_CASCADE" ? chestDelayedYaw : this._desiredChestYaw)
        : this._springChest.pos;
      const prevChestVel = this._springChest.vel;
      stepCritDampedAngle(this._springChest, activeChestGoal, bf.omegaF, dt);
      this._prevTurnRate = this._turnRate;
      this._turnRate = this._springChest.vel;

      // Pelvis follows Chest with 240 ms causal lag (held during deep fold phase!)
      const pelvisDelayedGoal = this._desiredPelvisLagHold
        ? this._springPelvis.pos
        : this._readHistory(this._histChestYaw, 0.120); // 120ms chest + 120ms = 240ms total lag!
      stepCritDampedAngle(this._springPelvis, isLocomoting ? pelvisDelayedGoal : this._springPelvis.pos, bf.omegaH, dt);

      // Enforce anatomical max spine yaw between Chest and Pelvis
      const dLag = clamp(wrapPi(this._springChest.pos - this._springPelvis.pos), -bf.spineMax, bf.spineMax);
      const L_TORSO = 0.3065 * this._rootScale;
      const dGeo = clamp((this._desiredKappaPath || 0) * L_TORSO, -bf.spineMax, bf.spineMax);
      const dSpine = clamp(0.60 * dLag + 0.40 * dGeo, -bf.spineMax, bf.spineMax);
      this._spineYawTotal = dSpine;

      // CRITICAL SIGN RULE (Audit 07 §5):
      // Left turn (+omega_F > 0, +kappa > 0) -> INWARD LEFT BANK = NEGATIVE rot.y!
      const vFwd = this._speedSpring.pos;
      const omegaF = this._springChest.vel;
      const aLat = vFwd * omegaF;
      const turnSign = Math.abs(omegaF) > 0.03 ? Math.sign(omegaF) : (Math.abs(this._desiredKappaPath) > 0.08 ? Math.sign(this._desiredKappaPath) : 0);
      const phiPhys = Math.atan(Math.abs(aLat) / 9.81) * 1.2;
      const phiLean = 0.085 * Math.min(Math.abs(this._desiredKappaPath || 0), 4.5) / 4.5;
      const phiRaw = -turnSign * Math.min(phiPhys + phiLean, bf.bankMax);
      stepCritDamped(this._bankSpring, phiRaw, 7.5, dt);
      this._bankAngleRad = this._bankSpring.pos;

      // Tight-fold dorsal arch & accel/brake pitch (kept gentle so paws never dip below rug!)
      const foldArch = -clamp((Math.abs(dSpine) - 0.50) / 1.20, 0, 1) * 0.065;
      const accelPitch = this._pitchSpring.pos * 0.65;

      // Distribute across Pelvis -> Spine1 -> Spine2 -> Spine3 -> Chest (exact v4 weights sum to 1.00!)
      const hasSpine3 = this.boneIndex["Spine3"] !== undefined;
      const wS1 = hasSpine3 ? 0.20 : 0.30;
      const wS2 = hasSpine3 ? 0.26 : 0.36;
      const wS3 = hasSpine3 ? 0.28 : 0.00;
      const wCh = hasSpine3 ? 0.26 : 0.34;

      // Traveling gait lateral wave (only while walking)
      const waveAmp = clamp(vFwd / Math.max(0.1, bf.natSpeed), 0, 1) * 2.4 * DEG2RAD;
      const gWave = (idx) => waveAmp * Math.sin(TWO_PI * this._gaitPhase - 0.55 * idx);

      // Pelvis CoM lateral shift toward inside turn paw + subtle bank lift compensation
      const comLatX = turnSign * clamp(0.014 * (Math.abs(dSpine) / 1.2 + Math.abs(aLat) / 2.0), 0, 0.018);
      const bankLiftY = Math.abs(this._bankAngleRad) * 0.036;
      const safeSternumY = clamp(this._sternumSpring.pos, -0.003, 0.006);
      this._addBoneLocalPos("Pelvis", comLatX, safeSternumY * 0.35 + bankLiftY, 0);
      this._mulBoneLocalRot("Pelvis", 0, this._bankAngleRad * 0.14, 0);

      this._mulBoneLocalRot("Spine1", foldArch * 0.30 + accelPitch * 0.25, this._bankAngleRad * 0.14, dSpine * wS1 + gWave(0));
      this._mulBoneLocalRot("Spine2", foldArch * 0.45 + accelPitch * 0.35, this._bankAngleRad * 0.20, dSpine * wS2 + gWave(1));
      if (hasSpine3) {
        this._mulBoneLocalRot("Spine3", foldArch * 0.35 + accelPitch * 0.25, this._bankAngleRad * 0.24, dSpine * wS3 + gWave(2));
      }
      this._mulBoneLocalRot("Chest", -foldArch * 0.25 + accelPitch * 0.35, this._bankAngleRad * 0.42, dSpine * wCh + gWave(3));
      this._addBoneLocalPos("Chest", 0, safeSternumY, 0);

      // Keep prevChestVel referenced cleanly for tail angular accel
      this._chestAngularAccel = (this._springChest.vel - prevChestVel) / dt;
    }

    // ── STAGE 4: 3D Eye-Before-Head Attention Arbiter + Vergence + Morph Pivot Safety ──
    _stepAttentionAndEyes(dt, inp, catSnap) {
      // 1. Update habituation & IOR cooldowns
      const habKeys = Object.keys(this._habituation);
      for (let i = 0; i < habKeys.length; i += 1) {
        const k = habKeys[i];
        if (k === this._gazeSlot) {
          this._habituation[k] = clamp(this._habituation[k] + dt / 5.5, 0, 0.92);
        } else {
          this._habituation[k] = Math.max(0, this._habituation[k] - dt / 14.0);
        }
      }
      const iorKeys = Object.keys(this._iorCooldown);
      for (let i = 0; i < iorKeys.length; i += 1) {
        this._iorCooldown[iorKeys[i]] = Math.max(0, this._iorCooldown[iorKeys[i]] - dt / 10.0);
      }

      // 2. Arbitrate highest-salience 3D target (dead-still holds punctuated by discrete snaps!)
      let chosenSlot = this._gazeSlot;
      let chosenPos = this._gazeTargetWorld;
      let novelty = 0.25;

      if (this._overstimStage >= 4 && this._petDragActive) {
        chosenSlot = "ThreatStartle";
        chosenPos = this._petActivePosWorld;
        novelty = 1.0;
      } else if (inp.toyActive && inp.toyPos) {
        chosenSlot = "ActiveToy";
        chosenPos = inp.toyPos;
        novelty = 0.85;
      } else if (this._petDragActive) {
        chosenSlot = "PettingHand";
        chosenPos = this._petActivePosWorld;
        novelty = 0.45;
      } else if (inp.bowlActive && inp.bowlPos) {
        chosenSlot = "FoodWaterBowl";
        chosenPos = inp.bowlPos;
        novelty = 0.65;
      } else if (inp.pointerValid && inp.pointerWorld && (inp.pointerSpeed || 0) > 0.08) {
        chosenSlot = "MotionTransient";
        chosenPos = inp.pointerWorld;
        this._habituation[chosenSlot] = (this._habituation[chosenSlot] || 0) * 0.3;
        novelty = 0.80;
      } else if (this._hasMoveTarget) {
        chosenSlot = "MotionTransient";
        chosenPos = this._vTmp2.set(this._targetPos.x, this._targetPos.y + 0.24, this._targetPos.z);
        novelty = 0.40;
      } else {
        // Hold current fixation dead-still for 1.5..4.8 s before selecting next POI (zero sine turret!)
        this._gazeDwell -= dt;
        if (this._gazeDwell <= 0) {
          this._iorCooldown[this._gazeSlot] = 1.0;
          if (inp.cameraPos && (this._iorCooldown["PlayerCamera"] || 0) < 0.25 && Math.random() < 0.42) {
            chosenSlot = "PlayerCamera";
            chosenPos = inp.cameraPos;
            this._gazeDwell = lerp(1.6, 4.4, this._trust);
            novelty = 0.50;
          } else {
            // Pick deliberate discrete AmbientPoi or gaze-aversion offset
            chosenSlot = "AmbientPoi";
            const ang = this._catYaw + (Math.random() * 2 - 1) * 1.15;
            const dPoi = 0.65 + Math.random() * 1.25;
            const hPoi = 0.12 + Math.random() * 0.52;
            chosenPos = this._vTmp2.set(this._catPos.x + Math.sin(ang) * dPoi, hPoi, this._catPos.z + Math.cos(ang) * dPoi);
            this._gazeDwell = 1.8 + Math.random() * 3.0;
            novelty = 0.40;
          }
        }
      }

      if (chosenSlot !== this._gazeSlot) {
        this._gazeSlot = chosenSlot;
        this._orientPulse = Math.max(this._orientPulse, novelty * 0.28);
      }
      if (chosenPos && chosenPos !== this._gazeTargetWorld) {
        this._gazeTargetWorld.set(chosenPos.x, chosenPos.y, chosenPos.z);
      }

      // 3. Transform target into cat chest-local frame to derive desired yaw, pitch & vergence distance
      const headHeight = (this._posture === "Sleep_Curl" ? 0.10 : this._posture === "Loaf_Rest" ? 0.20 : 0.34) * this._rootScale;
      const headFwdOff = 0.21 * this._rootScale;
      const eyeMidX = this._catPos.x + Math.sin(this._springChest.pos) * headFwdOff;
      const eyeMidY = this._catPos.y + headHeight;
      const eyeMidZ = this._catPos.z + Math.cos(this._springChest.pos) * headFwdOff;

      const dx = this._gazeTargetWorld.x - eyeMidX;
      const dy = this._gazeTargetWorld.y - eyeMidY;
      const dz = this._gazeTargetWorld.z - eyeMidZ;
      const dist3d = Math.hypot(dx, dy, dz);
      const horizDist = Math.max(0.05, Math.hypot(dx, dz));

      const worldTargetYaw = Math.atan2(dx, dz);
      const relYawRaw = wrapPi(worldTargetYaw - this._springChest.pos);
      const relPitchRaw = clamp(Math.atan2(dy, horizDist), -38 * DEG2RAD, 32 * DEG2RAD);

      // Gaze-shift blink trigger on large saccades (> 22 deg)
      const deltaGamma = Math.hypot(wrapPi(relYawRaw - this._prevGazeYaw), relPitchRaw - this._prevGazePitch);
      this._gazeBlinkCooldown = Math.max(0, this._gazeBlinkCooldown - dt);
      if (deltaGamma > 22 * DEG2RAD && this._gazeBlinkCooldown <= 0 && this._blinkPhase <= 0 && this._posture !== "Sleep_Curl") {
        const pBlink = clamp((deltaGamma * RAD2DEG - 22.0) / 28.0, 0, 0.72);
        if (Math.random() < pBlink) {
          this._blinkMode = "GazeShiftBlink";
          this._blinkPhase = 0.001;
          this._blinkDur = 0.19;
          this._gazeBlinkCooldown = 0.85;
        }
      }
      this._prevGazeYaw = relYawRaw;
      this._prevGazePitch = relPitchRaw;

      // Micro-saccades during dead-still fixations (0.6-1.6 deg tiny crisp eye dart)
      this._microSaccadeTimer -= dt;
      if (this._microSaccadeTimer <= 0) {
        this._microSaccadeTimer = 1.1 + Math.random() * 1.8;
        this._microSaccadeYaw = (Math.random() * 2 - 1) * 1.3 * DEG2RAD;
        this._microSaccadePitch = (Math.random() * 2 - 1) * 0.9 * DEG2RAD;
      }

      // Gaze authority smoothly fades to 0 in Sleep_Curl, 0.25 in Eat/Drink/Groom
      const gazeAuth = this._posture === "Sleep_Curl" ? 0.0
        : (this._posture === "Eat_Kibble" || this._posture === "Drink_Lap" || this._posture === "Groom_Face") ? 0.22
        : 1.0;

      // Neck1 / Neck2 / Head yaw split from causal head heading spring
      const dNeckTotal = clamp(wrapPi(this._springHead.pos - this._springChest.pos), -78 * DEG2RAD, 78 * DEG2RAD) * gazeAuth;
      stepCritDamped(this._headPitchSpring, relPitchRaw * gazeAuth, 11.5, dt);

      // Curious head tilt (10-16 deg roll on Head during novel off-axis targets — straight-ahead calm gaze stays level!)
      let rollTgt = 0;
      if (gazeAuth > 0.5 && Math.abs(relYawRaw) > 0.14 && (this._gazeSlot === "MotionTransient" || this._gazeSlot === "AcousticProbe" || this._gazeSlot === "PlayerCamera") && (this._habituation[this._gazeSlot] || 0) < 0.45) {
        const tiltSign = relYawRaw >= 0 ? 1 : -1;
        rollTgt = tiltSign * lerp(10 * DEG2RAD, 16 * DEG2RAD, clamp(novelty, 0, 1));
      }
      stepCritDamped(this._headRollSpring, rollTgt, 6.2, dt);

      // Apply Neck1, Neck2, Head rotations cleanly via quaternions (with vestibular counter-bank!)
      const headCounterBank = -0.60 * this._bankAngleRad;
      const slowBlinkDip = this._blinkMode === "SlowBlink" ? -4.0 * DEG2RAD * evalSlowBlinkClosure(this._blinkPhase) : 0;

      this._mulBoneLocalRot("Neck1", this._headPitchSpring.pos * 0.24, 0, dNeckTotal * 0.26);
      this._mulBoneLocalRot("Neck2", this._headPitchSpring.pos * 0.30, 0, dNeckTotal * 0.34);
      this._mulBoneLocalRot("Head",  this._headPitchSpring.pos * 0.46 + slowBlinkDip, this._headRollSpring.pos + headCounterBank, dNeckTotal * 0.40);

      // VOR residual eyeball yaw + Exact Binocular Vergence (IPD = 53.22 mm!)
      const actualHeadYawWorld = wrapPi(this._springChest.pos + dNeckTotal);
      const residualEyeYaw = clamp(wrapPi(this._springEye.pos - actualHeadYawWorld) + this._microSaccadeYaw, -22 * DEG2RAD, 22 * DEG2RAD) * gazeAuth;
      const residualEyePitch = clamp((relPitchRaw - this._headPitchSpring.pos * 0.85) + this._microSaccadePitch, -18 * DEG2RAD, 15 * DEG2RAD) * gazeAuth;

      const ipdEff = 0.053217 * this._rootScale;
      const dEff = Math.max(dist3d, 0.18); // Near-point accommodation floor (prevents cross-eye!)
      const vergenceEach = clamp(Math.atan2(0.5 * ipdEff, dEff), 0, 9.5 * DEG2RAD) * gazeAuth;

      // Positive yaw = cat's LEFT -> Eye_L turns RIGHT (-vergence), Eye_R turns LEFT (+vergence)!
      this._eyeYawL = clamp(residualEyeYaw - vergenceEach, -22 * DEG2RAD, 22 * DEG2RAD);
      this._eyeYawR = clamp(residualEyeYaw + vergenceEach, -22 * DEG2RAD, 22 * DEG2RAD);
      // Nose-bridge divergence guard (eyes never diverge outward!)
      if (this._eyeYawL > this._eyeYawR) {
        const mid = 0.5 * (this._eyeYawL + this._eyeYawR);
        this._eyeYawL = mid;
        this._eyeYawR = mid;
      }
      this._eyePitch = residualEyePitch;

      // Morph-synced Eye & Eyelid pivot safety shift (kills 2.09 mm Ragdoll eyeball pop-out!)
      let dxL = 0, dyL = 0, dzL = 0;
      for (let m = 0; m < 4; m += 1) {
        const w = this._morphWeights[m] || 0;
        if (Math.abs(w) < 1e-5) continue;
        dxL += w * EYE_MORPH_DELTAS_GLTF_L[m][0];
        dyL += w * EYE_MORPH_DELTAS_GLTF_L[m][1];
        dzL += w * EYE_MORPH_DELTAS_GLTF_L[m][2];
      }
      this._addBoneLocalPos("Eye_L", dxL, dyL, dzL);
      this._addBoneLocalPos("Eye_R", -dxL, dyL, dzL);
      this._addBoneLocalPos("Eyelid_Up_L", dxL, dyL, dzL);
      this._addBoneLocalPos("Eyelid_Up_R", -dxL, dyL, dzL);
      this._addBoneLocalPos("Eyelid_Lo_L", dxL, dyL, dzL);
      this._addBoneLocalPos("Eyelid_Lo_R", -dxL, dyL, dzL);

      // Write absolute eyeball quaternions (Stage 1 stripped baked tracks!)
      this._setBoneAbsLocalRot("Eye_L", this._eyePitch, 0, this._eyeYawL);
      this._setBoneAbsLocalRot("Eye_R", this._eyePitch, 0, this._eyeYawR);

      // Biological pupil dilation driver (calm studio Ragdoll oval-round ~0.58 matching front photo, wide saucer in evening/play)
      this._orientPulse *= Math.exp(-dt / 2.0);
      const luxBase = clamp(0.84 - 0.44 * Math.pow(clamp(this._ambientLux, 0, 1.2), 0.90), 0.52, 0.88);
      const arousal = clamp(
        (inp.toyActive ? 0.55 : 0)
        + (this._overstimStage >= 2 ? 0.14 * this._overstimStage : 0)
        + (this._bellySwatTimer > 0 ? 0.55 : 0)
        + (catSnap && Number.isFinite(catSnap.pupil_dilation) ? Math.max(0, catSnap.pupil_dilation - 0.58) * 0.45 : 0),
        0, 1
      );
      const nearMiosis = -0.04 * smoothstep(0.42, 0.18, dist3d);
      const hippus = 0.012 * Math.sin(this._elapsedS * TWO_PI * 0.43) + 0.006 * Math.sin(this._elapsedS * TWO_PI * 0.71 + 1.3);
      let pupilTgt = clamp(lerp(luxBase, 0.92, arousal) + this._orientPulse + nearMiosis + hippus, 0.48, 0.94);
      if (this._posture === "Sleep_Curl") pupilTgt = Math.min(pupilTgt, 0.32);
      const tauP = pupilTgt < this._pupilDilation ? 0.32 : (this._orientPulse > 0.08 ? 0.24 : 1.05);
      this._pupilDilation += (pupilTgt - this._pupilDilation) * (1.0 - Math.exp(-dt / tauP));
    }

    _setBoneAbsLocalRot(slotName, rx, ry, rz) {
      const idx = this.boneIndex[slotName];
      if (idx === undefined) return;
      const q4 = idx * 4;
      // Start from clean bind-rest quaternion, apply exact rotation
      this._qTmp0.set(this._restQuat[q4], this._restQuat[q4 + 1], this._restQuat[q4 + 2], this._restQuat[q4 + 3]);
      if (Math.abs(rz) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 0, 0, 1, rz);
        this._qTmp0.multiply(this._qTmp1);
      }
      if (Math.abs(ry) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 0, 1, 0, ry);
        this._qTmp0.multiply(this._qTmp1);
      }
      if (Math.abs(rx) > 1e-6) {
        quatFromAxisAngle(this._qTmp1, 1, 0, 0, rx);
        this._qTmp0.multiply(this._qTmp1);
      }
      safeNormalizeQuat(this._qTmp0);
      this._poseQuat[q4]     = this._qTmp0.x;
      this._poseQuat[q4 + 1] = this._qTmp0.y;
      this._poseQuat[q4 + 2] = this._qTmp0.z;
      this._poseQuat[q4 + 3] = this._qTmp0.w;
    }

    // ── STAGE 5: Unilateral Dual-Ear Radar & Emotional Vocabulary ──
    _stepDualEars(dt, inp, catSnap) {
      if (this._acousticStim) {
        this._acousticStim.age += dt;
        if (this._acousticStim.age > this._acousticStim.ttl) this._acousticStim = null;
      }

      // Compute primary acoustic/visual ear stimulus position in head-local azimuth (+ = LEFT)
      let stimPos = null;
      let stimPriority = 0;
      if (this._acousticStim) {
        stimPos = this._acousticStim.pos;
        stimPriority = 1.0 - this._acousticStim.age / this._acousticStim.ttl;
      } else if (inp.toyActive && inp.toyPos) {
        stimPos = inp.toyPos;
        stimPriority = 0.95;
      } else if (inp.pointerValid && inp.pointerWorld && (inp.pointerSpeed || 0) > 0.05) {
        stimPos = inp.pointerWorld;
        stimPriority = 0.75;
      }

      let tgtLPitch = 3, tgtLSwivel = 2, tgtLSplay = 0;
      let tgtRPitch = 3, tgtRSwivel = 2, tgtRSplay = 0;
      let atkOmega = 22.0, decOmega = 3.2;

      // Priority 1: Grooming unilateral clearance fold-back (pin ONLY the wiped ear!)
      if (this._posture === "Groom_Face") {
        this._groomSide = Math.sin(this._elapsedS * 0.65) >= 0 ? -1 : 1;
        if (this._groomSide < 0) {
          tgtLPitch = -28; tgtLSwivel = 72; tgtLSplay = 48;
          tgtRPitch = 4;   tgtRSwivel = 18; tgtRSplay = 2;
        } else {
          tgtLPitch = 4;   tgtLSwivel = 18; tgtLSplay = 2;
          tgtRPitch = -28; tgtRSwivel = 72; tgtRSplay = 48;
        }
        atkOmega = 26.0; decOmega = 12.0;
      }
      // Priority 2: Full Airplane Fold on overstim >= 3 or belly-swat startle!
      else if (this._overstimStage >= 3 || this._bellySwatTimer > 0) {
        const lvl = this._bellySwatTimer > 0 ? 0.92 : clamp((this._overstimStage - 2) / 3.0, 0.45, 1.0);
        tgtLPitch = tgtRPitch = lerp(-16, -34, lvl);
        tgtLSwivel = tgtRSwivel = lerp(65, 122, lvl);
        tgtLSplay = tgtRSplay = lerp(24, 50, lvl);
        atkOmega = 30.0; decOmega = 5.0;
      }
      // Priority 3: Mild irritation (overstim 1-2)
      else if (this._overstimStage >= 1) {
        tgtLPitch = tgtRPitch = -12;
        tgtLSwivel = tgtRSwivel = 52;
        tgtLSplay = tgtRSplay = 18;
        atkOmega = 18.0; decOmega = 5.2;
      }
      // Priority 4: Hunting-V on active toy
      else if (inp.toyActive) {
        tgtLPitch = tgtRPitch = 12;
        tgtLSwivel = tgtRSwivel = 0;
        tgtLSplay = tgtRSplay = -10;
        atkOmega = 28.0; decOmega = 3.5;
      }
      // Priority 5: Unilateral Acoustic / Cursor Radar (works even lightly while sleeping!)
      else if (stimPos && stimPriority > 0.05) {
        const headYaw = this._springHead.pos;
        const dx = stimPos.x - this._catPos.x;
        const dy = stimPos.y - (this._catPos.y + 0.32 * this._rootScale);
        const dz = stimPos.z - this._catPos.z;
        const az = wrapPi(Math.atan2(dx, dz) - headYaw); // + = cat's LEFT
        const el = Math.atan2(dy, Math.max(0.05, Math.hypot(dx, dz)));
        const sleepScale = this._posture === "Sleep_Curl" ? 0.55 : 1.0;

        // Ipsilateral ear swivels independently up to 135 deg toward sound; contralateral stays relaxed!
        if (az >= 0) {
          tgtLSwivel = clamp(az * RAD2DEG * 0.92, 0, 135) * sleepScale;
          tgtLPitch = (10 * Math.cos(az) + clamp(el * RAD2DEG * 0.22, -6, 8)) * sleepScale;
          tgtRSwivel = clamp(14 - az * RAD2DEG * 0.08, 4, 22);
          tgtRPitch = 2 * sleepScale;
        } else {
          tgtRSwivel = clamp(-az * RAD2DEG * 0.92, 0, 135) * sleepScale;
          tgtRPitch = (10 * Math.cos(az) + clamp(el * RAD2DEG * 0.22, -6, 8)) * sleepScale;
          tgtLSwivel = clamp(14 - (-az) * RAD2DEG * 0.08, 4, 22);
          tgtLPitch = 2 * sleepScale;
        }
        atkOmega = 24.0; decOmega = 3.0;
      }
      // Priority 6: Affectionate chin/cheek purr cup or calm sleep guard
      else if (this._petDragActive || this._petAfterglowS > 0) {
        tgtLPitch = tgtRPitch = -4;
        tgtLSwivel = tgtRSwivel = 28;
        tgtLSplay = tgtRSplay = 10;
        atkOmega = 5.5; decOmega = 4.0;
      } else if (this._posture === "Sleep_Curl") {
        tgtLPitch = tgtRPitch = -6;
        tgtLSwivel = tgtRSwivel = 34;
        tgtLSplay = tgtRSplay = 10;
        atkOmega = 5.0; decOmega = 2.8;
      }

      // Blend optional cat-core ear_l/r overrides softly when present
      if (catSnap && Number.isFinite(catSnap.ear_flatten) && catSnap.ear_flatten > 0.2) {
        const fl = clamp(catSnap.ear_flatten, 0, 1);
        tgtLSplay = Math.max(tgtLSplay, fl * 46);
        tgtRSplay = Math.max(tgtRSplay, fl * 46);
        tgtLPitch = Math.min(tgtLPitch, -fl * 26);
        tgtRPitch = Math.min(tgtRPitch, -fl * 26);
      }

      // Stochastic unilateral single-ear flick (dust / tickle / mild alert — NEVER mirrored twins!)
      if (this._earFlickPhase > 0) {
        this._earFlickPhase += dt / 0.11;
        if (this._earFlickPhase >= 1.0) {
          this._earFlickPhase = 0;
          this._earFlickCountdown = 6.5 + Math.random() * 10.0;
        }
      } else {
        this._earFlickCountdown -= dt;
        if (this._earFlickCountdown <= 0) {
          this._earFlickSide = Math.random() < 0.5 ? -1 : 1;
          this._earFlickPhase = 0.001;
        }
      }

      let flickLP = 0, flickLY = 0, flickLZ = 0;
      let flickRP = 0, flickRY = 0, flickRZ = 0;
      if (this._earFlickPhase > 0) {
        const f = Math.pow(Math.sin(Math.PI * clamp(this._earFlickPhase, 0, 1)), 1.6);
        if (this._earFlickSide < 0) {
          flickLP = -24 * f; flickLY = 34 * f; flickLZ = 30 * f;
        } else {
          flickRP = -24 * f; flickRY = 34 * f; flickRZ = 30 * f;
        }
      }

      // Asymmetric attack vs decay critically-damped springs (fast 0.18s snap, slow 1.6s relax!)
      const stepEar = (ear, pT, yT, zT) => {
        const metricT = Math.abs(yT) + 2.0 * Math.max(0, pT) + 1.5 * Math.abs(zT);
        const metricC = Math.abs(ear.swivel.pos) + 2.0 * Math.max(0, ear.pitch.pos) + 1.5 * Math.abs(ear.splay.pos);
        const om = metricT > metricC ? atkOmega : decOmega;
        stepCritDamped(ear.pitch, pT, om, dt);
        stepCritDamped(ear.swivel, yT, om, dt);
        stepCritDamped(ear.splay, zT, om, dt);
      };
      stepEar(this._earL, tgtLPitch, tgtLSwivel, tgtLSplay);
      stepEar(this._earR, tgtRPitch, tgtRSwivel, tgtRSplay);

      // Exact mirrored signs: Ear_L (+swivel_y, -splay_z), Ear_R (-swivel_y, +splay_z)
      // Clamped to realistic feline pinna range (prevents flat Yoda-ear fold even at Stage 6!)
      const lP = clamp(this._earL.pitch.pos + flickLP, -22, 14) * DEG2RAD;
      const lY = clamp(this._earL.swivel.pos + flickLY, -10, 58) * DEG2RAD;
      const lZ = -clamp(this._earL.splay.pos + flickLZ, -12, 28) * DEG2RAD;
      const rP = clamp(this._earR.pitch.pos + flickRP, -22, 14) * DEG2RAD;
      const rY = -clamp(this._earR.swivel.pos + flickRY, -10, 58) * DEG2RAD;
      const rZ = clamp(this._earR.splay.pos + flickRZ, -12, 28) * DEG2RAD;
      this._mulBoneLocalRot("Ear_L", lP, lY, lZ);
      this._mulBoneLocalRot("Ear_R", rP, rY, rZ);
    }

    // ── STAGE 6: 7-Joint Spring-Chain Emotional Tail Solver + Strict y >= 0.015 Floor Clamp ──
    _stepTailChain(dt, catSnap) {
      let profileName = "NeutralWalk";
      if (this._overstimStage >= 5 || this._bellySwatTimer > 0) {
        profileName = "TuckedStartle";
      } else if (this._overstimStage >= 3) {
        profileName = (this._posture === "Loaf_Rest" || this._posture === "Sit_Alert" || this._posture === "Sleep_Curl")
          ? "FloorThump" : "AnnoyedLash";
      } else if (this._overstimStage >= 1) {
        profileName = "TipFlick";
      } else if (this._posture === "Sleep_Curl") {
        profileName = "SleepRest";
      } else if (this._posture === "Loaf_Rest" || this._posture === "Sit_Alert" || this._posture === "Groom_Face") {
        profileName = "LoafWrap";
      } else if (this._posture === "Play_Pounce") {
        profileName = "StalkLow";
      } else if (this._elevatorButt > 0.3 || this._petDragActive || this._petAfterglowS > 0 || this._posture === "Happy_Purr") {
        profileName = this._elevatorButt > 0.45 ? "ExcitementQuiver" : "GreetingHook";
      } else if (this._trust >= 0.65 && this._locoState !== "IDLE_SETTLED") {
        profileName = "GreetingHook";
      }

      const prof = TAIL_PROFILES[profileName] || TAIL_PROFILES.NeutralWalk;
      const targetPuff = Math.max(
        prof.puff,
        catSnap && Number.isFinite(catSnap.tail_puff) ? catSnap.tail_puff : 0
      );
      this._tailPuff += (targetPuff - this._tailPuff) * (1.0 - Math.exp(-dt * 5.0));

      const omegas = [14.0, 12.4, 11.0, 9.8, 8.8, 8.0, 7.3];
      const whipW  = [0.30, 0.24, 0.17, 0.12, 0.08, 0.05, 0.04];

      // Dynamic counterbalance rudder whip opposing turn angular velocity & acceleration
      const whipRz = clamp(-this._turnRate * 14.0 - (this._chestAngularAccel || 0) * 1.6, -42, 42);
      const whipRx = clamp(-this._lastAccel * 12.0, -16, 20);
      this._tailPhase += dt * (prof.mode === "lash" ? 2.2 : prof.mode === "flick" ? 0.78 : 0.72);

      // Floor-thump ballistic envelope (lift 0.32s -> slam 0.09s -> damped bounce)
      let thumpLift = 0;
      if (prof.mode === "thump") {
        this._tailThumpTimer = (this._tailThumpTimer + dt) % 1.25;
        const u = this._tailThumpTimer;
        if (u < 0.32) {
          thumpLift = 18 * smoothstep(0, 0.32, u);
        } else if (u < 0.41) {
          const d = (u - 0.32) / 0.09;
          thumpLift = 18 * (1 - d * d);
          if (u + dt >= 0.41 && this._onFoley) {
            this._onFoley("TailThump", { intensity: 0.75 });
          }
        } else if (u < 0.52) {
          thumpLift = 4.0 * Math.sin(Math.PI * ((u - 0.41) / 0.11));
        }
      }

      const floorY = this._catPos.y;
      const minTipY = floorY + 0.015 + 0.005 * this._tailPuff;
      const segLen = 0.040 * this._rootScale;

      // Approximate world tail root height for analytical forward floor clamp
      let curY = floorY + (this._posture === "Sleep_Curl" ? 0.065 : this._posture === "Loaf_Rest" ? 0.085 : this._posture === "Sit_Alert" ? 0.095 : 0.215) * this._rootScale;
      let cumPitch = 0;

      for (let i = 0; i < 7; i += 1) {
        let waveRx = 0, waveRz = 0;
        if (prof.mode === "sway") {
          const swayRamp = smoothstep(0.0, 0.85, this._elapsedS);
          waveRz = swayRamp * (3.5 + 1.5 * i) * Math.sin(TWO_PI * this._tailPhase - 0.48 * i);
        } else if (prof.mode === "quiver") {
          waveRz = i >= 4 ? (2.5 + 1.1 * (i - 4)) * Math.sin(TWO_PI * 10.5 * this._elapsedS + i * 0.4) : 0;
        } else if (prof.mode === "flick") {
          waveRz = i >= 3 ? (16 + 4.5 * (i - 3)) * evalAsymSnap(this._tailPhase - 0.04 * i) : 0;
        } else if (prof.mode === "lash") {
          waveRz = (8 + 3.2 * i) * Math.tanh(2.0 * Math.sin(TWO_PI * this._tailPhase - 0.35 * i));
        } else if (prof.mode === "stalk") {
          waveRz = i >= 3 ? (14 * evalAsymSnap(this._tailPhase * 0.65 - 0.05 * i)) : 0;
        } else if (prof.mode === "thump") {
          waveRx = i <= 3 ? thumpLift * (0.45 - 0.08 * i) : thumpLift * 0.12;
        }

        // Delayed yaw history from pelvis ring buffer for organic trailing S-wave
        const delayedPelvis = this._readHistory(this._histPelvisYaw, 0.045 * (i + 1));
        const trailRz = clamp(wrapPi(delayedPelvis - this._springPelvis.pos) * RAD2DEG * 0.45, -26, 26);

        const targRx = prof.rx[i] + whipRx * whipW[i] + waveRx;
        const targRz = prof.rz[i] * this._tailWrapSide + (whipRz + trailRz) * whipW[i] + waveRz;

        stepUnderDamped(this._tailRx[i], targRx, omegas[i], 0.78, dt);
        stepUnderDamped(this._tailRz[i], targRz, omegas[i], 0.78, dt);

        let rxRad = this._tailRx[i].pos * DEG2RAD;
        const rzRad = this._tailRz[i].pos * DEG2RAD;

        // Analytical floor clamp: guarantee every tail joint tip stays >= floorY + 0.015 m!
        let nextY = curY + Math.sin(cumPitch + rxRad) * segLen;
        if (nextY < minTipY) {
          const dyNeed = clamp((minTipY - curY) / segLen, -0.98, 0.98);
          const minElev = Math.asin(dyNeed);
          rxRad = Math.max(rxRad, minElev - cumPitch);
          this._tailRx[i].pos = rxRad * RAD2DEG;
          if (this._tailRx[i].vel < 0) this._tailRx[i].vel *= -0.15;
          nextY = Math.max(minTipY, curY + Math.sin(cumPitch + rxRad) * segLen);
        }
        cumPitch += rxRad;
        curY = nextY;
        this._tailJointWorldY[i] = curY;

        this._mulBoneLocalRot("Tail" + (i + 1), rxRad, 0, rzRad);
      }
    }

    // ── STAGE 7: Absolute Eyelids + Breath + Jaw Sync + Physical Zone Pet Reactions ──
    _stepEyelidsBreathJawAndPetPose(dt, catSnap, audioSync) {
      // 1. Advance blink state machine
      if (this._blinkPhase > 0) {
        this._blinkPhase += dt / Math.max(0.08, this._blinkDur);
        if (this._blinkPhase >= 1.0) {
          const finishedMode = this._blinkMode;
          this._blinkPhase = 0;
          this._blinkMode = "None";
          this._blinkCountdown = 3.6 + Math.random() * 4.2;
          // 30% natural follow-up half-blink after SlowBlink!
          if (finishedMode === "SlowBlink" && Math.random() < 0.30) {
            this._followUpHalfBlink = 1.15;
          }
        }
      } else {
        if (this._followUpHalfBlink > 0) {
          this._followUpHalfBlink -= dt;
          if (this._followUpHalfBlink <= 0) {
            this._blinkMode = "HalfBlink";
            this._blinkPhase = 0.001;
            this._blinkDur = 0.95;
          }
        } else {
          this._blinkCountdown -= dt;
          if (this._blinkCountdown <= 0 && this._posture !== "Sleep_Curl") {
            this._blinkMode = "ReflexBlink";
            this._blinkPhase = 0.001;
            this._blinkDur = 0.19;
          }
        }
      }

      // Compute serene almond resting eyelid openness (v6 Ragdoll eyelids are sculpted at exact 31 deg studio drape!)
      let baseOpen = 0.99;
      if (this._posture === "Sleep_Curl") {
        baseOpen = 0.03;
      } else if (this._posture === "Loaf_Rest") {
        baseOpen = 0.86;
      } else if (this._posture === "Groom_Face") {
        baseOpen = 0.44;
      } else if (this._overstimStage >= 4 || this._bellySwatTimer > 0) {
        baseOpen = 1.00; // Wide alert defensive stare
      } else if (this._petDragActive && this._overstimStage <= 1) {
        if (this._petZone === PET_ZONES.Forehead) baseOpen = 0.05;
        else if (this._petZone === PET_ZONES.Chin || this._petZone === PET_ZONES.Cheek) baseOpen = 0.24;
        else if (this._petZone === PET_ZONES.NeckChest) baseOpen = 0.40;
      }
      if (catSnap && Number.isFinite(catSnap.eyelid_open)) {
        const calmSnap = this._overstimStage >= 2 ? catSnap.eyelid_open : clamp(0.28 + catSnap.eyelid_open * 0.72, 0.02, 1.0);
        baseOpen = Math.min(baseOpen, calmSnap);
      }

      // Down-gaze upper-lid droop (subtle so calm resting gaze stays exact Ragdoll almond)
      const lidPitchMult = clamp(1.0 + this._eyePitch * 0.30, 0.90, 1.02);
      const restOpenEff = clamp(baseOpen * lidPitchMult, 0.02, 1.0);

      let blinkClose = 0;
      if (this._blinkPhase > 0) {
        if (this._blinkMode === "SlowBlink") blinkClose = evalSlowBlinkClosure(this._blinkPhase);
        else if (this._blinkMode === "HalfBlink") blinkClose = 0.42 * evalSlowBlinkClosure(this._blinkPhase);
        else blinkClose = evalReflexBlinkClosure(this._blinkPhase);
      }

      const restClose = 1.0 - restOpenEff;
      const finalClose = clamp(Math.max(restClose, blinkClose), 0, 1);
      this._lidOpenNorm = 1.0 - finalClose;

      // Exact v6 eyelid closure range (rest = ~0.0 rad exact studio almond, full blink/sleep = -1.05 rad)
      const rxUp = clamp(-finalClose * 1.05, -1.12, 0.06);
      const rxLo = clamp(finalClose * 0.24, -0.02, 0.36);
      this._lidUpperRad = rxUp;
      this._lidLowerRad = rxLo;

      // Absolute quaternion write on BOTH upper and lower eyelids (impossible to double-stack!)
      this._setBoneAbsLocalRot("Eyelid_Up_L", rxUp, 0, 0);
      this._setBoneAbsLocalRot("Eyelid_Up_R", rxUp, 0, 0);
      this._setBoneAbsLocalRot("Eyelid_Lo_L", rxLo, 0, 0);
      this._setBoneAbsLocalRot("Eyelid_Lo_R", rxLo, 0, 0);

      // 2. Ribcage Breathing & Belly Pouch Expansion
      const isInhale = this._breathPhase < 0.42;
      const breathWave = isInhale
        ? Math.sin(Math.PI * (this._breathPhase / 0.42))
        : Math.cos(Math.PI * 0.5 * ((this._breathPhase - 0.42) / 0.58));
      const sleepAmp = this._posture === "Sleep_Curl" ? 1.45 : 1.0;
      const ribIdx = this.boneIndex["Ribcage_Breath"];
      if (ribIdx !== undefined) {
        const s3 = ribIdx * 3;
        const expand = 1.0 + 0.042 * breathWave * sleepAmp;
        this._poseScale[s3]     = this._restScale[s3]     * expand;
        this._poseScale[s3 + 1] = this._restScale[s3 + 1] * (1.0 + 0.015 * breathWave * sleepAmp);
        this._poseScale[s3 + 2] = this._restScale[s3 + 2] * expand;
      }
      const pouchIdx = this.boneIndex["Belly_Pouch"];
      if (pouchIdx !== undefined) {
        const walkSway = clamp(this._speedSpring.pos / 0.35, 0, 1) * 0.008 * Math.sin(TWO_PI * this._gaitPhase);
        this._addBoneLocalPos("Belly_Pouch", walkSway, -0.003 * breathWave * sleepAmp, 0);
      }
      this._mulBoneLocalRot("Chest", 1.8 * DEG2RAD * breathWave * sleepAmp, 0, 0);

      // 3. Jaw & Throat Sync (from audio_v4 visual sync, core snapshot, or active eating/drinking/yawning!)
      let jawTarget = 0;
      if (audioSync && Number.isFinite(audioSync.jawOpen)) {
        jawTarget = Math.max(jawTarget, audioSync.jawOpen);
      }
      if (catSnap && Number.isFinite(catSnap.jaw_open)) {
        jawTarget = Math.max(jawTarget, catSnap.jaw_open);
      }
      if (this._posture === "Eat_Kibble") {
        jawTarget = Math.max(jawTarget, 0.28 * Math.pow(0.5 + 0.5 * Math.sin(this._elapsedS * 14.5), 2));
      } else if (this._posture === "Drink_Lap") {
        jawTarget = Math.max(jawTarget, 0.24 * Math.pow(0.5 + 0.5 * Math.sin(this._elapsedS * 22.0), 2));
      } else if (this._posture === "Wake_Stretch") {
        jawTarget = Math.max(jawTarget, 0.72 * Math.sin(Math.PI * clamp(this._clipTime / Math.max(0.1, this._clipDur), 0, 1)));
      }
      this._jawOpen += (clamp(jawTarget, 0, 1) - this._jawOpen) * (1.0 - Math.exp(-dt * 24.0));
      if (this._jawOpen > 0.005) {
        // Negative local X opens lower jaw downward cleanly
        this._mulBoneLocalRot("Jaw", -this._jawOpen * 36 * DEG2RAD, 0, 0);
      }

      // 4. Physical 10-Zone Petting Additive Overlays (Lean-in / Elevator-Butt / Belly-Swat / Paw Pull)
      if ((this._petDragActive || this._petAfterglowS > 0) && this._overstimStage <= 2) {
        const wPet = this._petDragActive ? 1.0 : clamp(this._petAfterglowS / 1.6, 0, 1);
        if (this._petZone === PET_ZONES.Chin) {
          this._mulBoneLocalRot("Head", 20 * DEG2RAD * wPet, 8 * DEG2RAD * this._petHitSideX * wPet, 0);
          this._mulBoneLocalRot("Neck2", 8 * DEG2RAD * wPet, 0, 0);
        } else if (this._petZone === PET_ZONES.Cheek) {
          // Asymmetric cheek lean-in toward touched side!
          this._mulBoneLocalRot("Head", 4 * DEG2RAD * wPet, 14 * DEG2RAD * this._petHitSideX * wPet, 18 * DEG2RAD * this._petHitSideX * wPet);
          this._mulBoneLocalRot("Neck2", 0, 0, 10 * DEG2RAD * this._petHitSideX * wPet);
        } else if (this._petZone === PET_ZONES.Forehead) {
          const bunt = Math.sin(this._elapsedS * 4.5) * 8 * DEG2RAD * wPet;
          this._mulBoneLocalRot("Head", (6 * DEG2RAD + bunt) * wPet, 0, 0);
        } else if (this._petZone === PET_ZONES.NeckChest) {
          this._mulBoneLocalRot("Head", 10 * DEG2RAD * wPet, 0, 0);
        }
      }

      // TailBase Elevator-Butt lordosis arch!
      if (this._elevatorButt > 0.01) {
        this._addBoneLocalPos("Pelvis", 0, 0.026 * this._elevatorButt * this._rootScale, 0);
        this._mulBoneLocalRot("Spine1", 10 * DEG2RAD * this._elevatorButt, 0, 0);
        this._mulBoneLocalRot("Spine2", 8 * DEG2RAD * this._elevatorButt, 0, 0);
        this._addBoneLocalPos("Chest", 0, -0.012 * this._elevatorButt * this._rootScale, 0);
      }

      // Low-trust Belly-Swat defensive C-curl + forepaw hook!
      if (this._bellySwatTimer > 0) {
        const s = Math.sin(Math.PI * clamp(this._bellySwatTimer / 0.65, 0, 1));
        this._mulBoneLocalRot("Spine2", -14 * DEG2RAD * s, 0, 0);
        this._mulBoneLocalRot("UpperArm_R", 34 * DEG2RAD * s, 0, -18 * DEG2RAD * s);
        this._mulBoneLocalRot("Forearm_R", 26 * DEG2RAD * s, 0, 0);
      }

      // Annoyed Paw Pull-Away reflex
      if (this._pawPullTimer > 0) {
        const p = Math.sin(Math.PI * clamp(this._pawPullTimer / 0.55, 0, 1));
        const side = this._petHitSideX >= 0 ? "L" : "R";
        this._mulBoneLocalRot("UpperArm_" + side, 28 * DEG2RAD * p, 0, 0);
        this._mulBoneLocalRot("Forearm_" + side, -38 * DEG2RAD * p, 0, 0);
      }

      // Dorsal hyperesthesia skin ripple wave on overstim Stage 2-4
      if (this._skinRippleAmp > 0.02) {
        const r1 = 2.4 * DEG2RAD * this._skinRippleAmp * Math.sin(this._skinRipplePhase);
        const r2 = 2.8 * DEG2RAD * this._skinRippleAmp * Math.sin(this._skinRipplePhase - 0.7);
        this._mulBoneLocalRot("Spine2", r1, 0, 0);
        if (this.boneIndex["Spine3"] !== undefined) this._mulBoneLocalRot("Spine3", r2, 0, 0);
      }
    }

    _commitPoseToBones(dt) {
      const B = this.boneCount;
      const invDt = 1.0 / Math.max(0.004, dt);
      for (let i = 0; i < B; i += 1) {
        const b = this.bones[i];
        const p3 = i * 3;
        const q4 = i * 4;

        // Track finite-difference velocity for C1 smooth mid-fade inertialization!
        if (this._hasPrevPose) {
          this._velPos[p3]     = (this._posePos[p3]     - this._prevOutPos[p3])     * invDt;
          this._velPos[p3 + 1] = (this._posePos[p3 + 1] - this._prevOutPos[p3 + 1]) * invDt;
          this._velPos[p3 + 2] = (this._posePos[p3 + 2] - this._prevOutPos[p3 + 2]) * invDt;

          this._qTmp0.set(this._poseQuat[q4], this._poseQuat[q4 + 1], this._poseQuat[q4 + 2], this._poseQuat[q4 + 3]);
          this._qTmp1.set(this._prevOutQuat[q4], this._prevOutQuat[q4 + 1], this._prevOutQuat[q4 + 2], this._prevOutQuat[q4 + 3]);
          this._qTmp1.conjugate();
          this._qTmp0.multiply(this._qTmp1);
          quatToRotVec(this._qTmp0, this._velRot, p3);
          this._velRot[p3] *= invDt;
          this._velRot[p3 + 1] *= invDt;
          this._velRot[p3 + 2] *= invDt;
        }

        if (b.position && typeof b.position.set === "function") {
          b.position.set(this._posePos[p3], this._posePos[p3 + 1], this._posePos[p3 + 2]);
        }
        if (b.quaternion && typeof b.quaternion.set === "function") {
          b.quaternion.set(this._poseQuat[q4], this._poseQuat[q4 + 1], this._poseQuat[q4 + 2], this._poseQuat[q4 + 3]);
        }
        if (b.scale && typeof b.scale.set === "function") {
          b.scale.set(this._poseScale[p3], this._poseScale[p3 + 1], this._poseScale[p3 + 2]);
        }
      }
      this._prevOutPos.set(this._posePos);
      this._prevOutQuat.set(this._poseQuat);
      this._hasPrevPose = true;
    }

    _updateWorldContactsAndFurInertia(dt) {
      // Compute live 5-point world contact positions (FL, FR, BL, BR paws + Belly)
      const pawSlots = ["ForeDigits_L", "ForeDigits_R", "HindDigits_L", "HindDigits_R", "Belly_Pouch"];
      const fallbackOffsets = [
        [ 0.042, 0.014,  0.115, 0.024],
        [-0.042, 0.014,  0.115, 0.024],
        [ 0.044, 0.014, -0.115, 0.024],
        [-0.044, 0.014, -0.115, 0.024],
        [ 0.000, 0.135,  0.000, 0.095],
      ];
      const cy = Math.cos(this._catYaw);
      const sy = Math.sin(this._catYaw);

      for (let i = 0; i < 5; i += 1) {
        const b = this.slots[pawSlots[i]];
        const rad = fallbackOffsets[i][3] * this._rootScale;
        if (b && typeof b.getWorldPosition === "function" && b.matrixWorld) {
          b.getWorldPosition(this._vTmp0);
          // Guard against un-updated origin-zero matrices in headless mode
          if (this._vTmp0.lengthSq() > 1e-6 || this._catPos.lengthSq() < 1e-4) {
            this._contactPoints[i].set(this._vTmp0.x, this._vTmp0.y, this._vTmp0.z, rad);
            continue;
          }
        }
        const ox = fallbackOffsets[i][0] * this._rootScale;
        const oy = fallbackOffsets[i][1] * this._rootScale;
        const oz = fallbackOffsets[i][2] * this._rootScale;
        const wx = this._catPos.x + ox * cy + oz * sy;
        const wz = this._catPos.z - ox * sy + oz * cy;
        const gy = this.sampleGroundY(wx, wz).y;
        const bellyY = i === 4 && (this._posture === "Loaf_Rest" || this._posture === "Sleep_Curl") ? 0.04 : oy;
        this._contactPoints[i].set(wx, gy + bellyY, wz, rad);
      }

      // 2nd-order world fur inertia spring lag (driven by root linear + angular velocity!)
      const vx = (this._catPos.x - this._lastCatPos.x) / dt;
      const vy = (this._catPos.y - this._lastCatPos.y) / dt;
      const vz = (this._catPos.z - this._lastCatPos.z) / dt;
      this._lastCatPos.copy(this._catPos);

      // Tangential swing from yaw turn rate (cross(omega*Y, fwd))
      const turnSwingX = -this._turnRate * Math.cos(this._catYaw) * 0.16;
      const turnSwingZ =  this._turnRate * Math.sin(this._catYaw) * 0.16;
      const tgtX = clamp(-(vx * 0.22) + turnSwingX, -0.38, 0.38);
      const tgtY = clamp(-(vy * 0.22), -0.25, 0.25);
      const tgtZ = clamp(-(vz * 0.22) + turnSwingZ, -0.38, 0.38);

      const kSpr = 72.0;
      const cDmp = 13.0;
      this._furInertiaVel.x += ((tgtX - this._furInertiaDisp.x) * kSpr - this._furInertiaVel.x * cDmp) * dt;
      this._furInertiaVel.y += ((tgtY - this._furInertiaDisp.y) * kSpr - this._furInertiaVel.y * cDmp) * dt;
      this._furInertiaVel.z += ((tgtZ - this._furInertiaDisp.z) * kSpr - this._furInertiaVel.z * cDmp) * dt;
      this._furInertiaDisp.addScaledVector(this._furInertiaVel, dt);
      const len = this._furInertiaDisp.length();
      if (len > 0.42) this._furInertiaDisp.multiplyScalar(0.42 / len);
    }

    // Exported shader & world telemetry getters
    getRootTransform() {
      return {
        position: this._catPos,
        yaw: this._catYaw,
        speed: this._speedSpring.pos,
        turnRate: this._turnRate,
      };
    }

    getShaderUniformState() {
      // Normalized eye-local lid edges for iris/cornea upper-lid shadow band (top ~25% at 0.80 open)
      const lidUpperNorm = lerp(-0.08, 0.66, this._lidOpenNorm);
      const lidLowerNorm = lerp(-0.10, -0.72, this._lidOpenNorm);
      return {
        pupilDilation: this._pupilDilation,
        lidUpper: lidUpperNorm,
        lidLower: lidLowerNorm,
        turnInertiaWorld: this._furInertiaDisp,
        floorY: this._catPos.y,
        tailPuff: this._tailPuff,
        skinRippleAmp: this._skinRippleAmp,
        skinRipplePhase: this._skinRipplePhase,
        petStrength: this._petDragActive ? 0.85 : clamp(this._petAfterglowS * 0.5, 0, 0.6),
        petPosWorld: this._petActivePosWorld,
        petDirWorld: this._petActiveDirWorld,
        contactPoints: this._contactPoints,
      };
    }

    getContactPoints() {
      return this._contactPoints;
    }

    getPawEvents() {
      return this._pawEvents;
    }

    getDebugState() {
      return {
        posture: this._posture,
        targetPosture: this._targetPosture,
        postureQueueLen: this._postureQueue.length,
        activeClip: this._activeClip,
        locoState: this._locoState,
        steerRegime: this._steerRegime,
        pos: [this._catPos.x, this._catPos.y, this._catPos.z],
        yaw: this._catYaw,
        speed: this._speedSpring.pos,
        gaitPhase: this._gaitPhase,
        eyeYawWorld: this._springEye.pos,
        headYawWorld: this._springHead.pos,
        chestYawWorld: this._springChest.pos,
        pelvisYawWorld: this._springPelvis.pos,
        spineYawRad: this._spineYawTotal,
        bankAngleRad: this._bankAngleRad,
        eyeLocalYawL: this._eyeYawL,
        eyeLocalYawR: this._eyeYawR,
        eyeLocalPitch: this._eyePitch,
        pupilDilation: this._pupilDilation,
        lidUpperRad: this._lidUpperRad,
        lidLowerRad: this._lidLowerRad,
        lidOpenNorm: this._lidOpenNorm,
        earL: { pitch: this._earL.pitch.pos, swivel: this._earL.swivel.pos, splay: this._earL.splay.pos },
        earR: { pitch: this._earR.pitch.pos, swivel: this._earR.swivel.pos, splay: this._earR.splay.pos },
        tailPuff: this._tailPuff,
        tailMinWorldY: Math.min(...this._tailJointWorldY),
        jawOpen: this._jawOpen,
        petZone: PET_ZONE_NAMES[this._petZone] || "None",
        overstimStage: this._overstimStage,
        stimLoad: this._stimLoad,
        elevatorButt: this._elevatorButt,
        warningCue: this._lastWarningCue,
        pawEvents: this._pawEvents.slice(),
      };
    }
  }

  function createCatPoseGraphV4(THREE, skeletonBones, actions, breedDefs, opts) {
    return new CatPoseGraphV4(THREE, skeletonBones, actions, breedDefs, opts);
  }

  if (typeof window !== "undefined") {
    window.CatPoseGraphV4 = CatPoseGraphV4;
    window.createCatPoseGraphV4 = createCatPoseGraphV4;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.CatPoseGraphV4 = CatPoseGraphV4;
    globalThis.createCatPoseGraphV4 = createCatPoseGraphV4;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      CatPoseGraphV4,
      createCatPoseGraphV4,
      V4_BONE_NAMES,
      V4_CLIP_NAMES,
      PET_ZONES,
      PET_ZONE_NAMES,
      findPosturePath,
      buildHermiteArc,
      stepCritDamped,
      stepCritDampedAngle,
    };
  }
})();
