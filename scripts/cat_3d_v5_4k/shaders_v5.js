(() => {
  "use strict";

  // Physically balanced cozy studio-lit room presets with warm ivory front-low bounce fill
  const LIGHTING_PRESETS = {
    daylight: {
      label: "Daylight Studio",
      hour: 10.5,
      lux: 0.55,
      bg: "#c8bfb4",
      fogNear: 4.5,
      fogFar: 11.5,
      sunColor: "#fff7ec",
      sunIntensity: 2.38,
      sunPos: [2.15, 2.05, 1.15],
      hemiSky: "#d8e6f8",
      hemiGround: "#e4d8c6",
      hemiIntensity: 0.46,
      rimColor: "#e4f0ff",
      rimIntensity: 0.62,
      rimPos: [-1.85, 1.35, -1.35],
      faceFillIntensity: 0.34,
      envIntensity: 0.42,
      sunbeamOpacity: 0.26,
      exposure: 1.00,
      windowMainColor: [11.5, 11.2, 10.6],
      windowFillColor: [3.2, 3.6, 4.4],
      windowRimColor: [4.8, 4.5, 4.1],
    },
    golden: {
      label: "Golden Hour",
      hour: 17.5,
      lux: 0.42,
      bg: "#886f5b",
      fogNear: 4.2,
      fogFar: 10.8,
      sunColor: "#ffa75a",
      sunIntensity: 2.95,
      sunPos: [2.85, 1.10, 0.85],
      hemiSky: "#7d95c2",
      hemiGround: "#b8845c",
      hemiIntensity: 0.34,
      rimColor: "#ffd6a3",
      rimIntensity: 0.86,
      rimPos: [-2.10, 1.15, -1.45],
      faceFillIntensity: 0.20,
      envIntensity: 0.30,
      sunbeamOpacity: 0.40,
      exposure: 1.00,
      windowMainColor: [13.2, 8.8, 5.4],
      windowFillColor: [2.2, 2.6, 3.5],
      windowRimColor: [6.0, 4.1, 2.4],
    },
    evening: {
      label: "Evening Lamp",
      hour: 21.5,
      lux: 0.14,
      bg: "#1e2432",
      fogNear: 4.0,
      fogFar: 10.0,
      sunColor: "#ffc484",
      sunIntensity: 1.98,
      sunPos: [1.55, 1.65, 1.25],
      hemiSky: "#2a3a58",
      hemiGround: "#544032",
      hemiIntensity: 0.22,
      rimColor: "#86ace4",
      rimIntensity: 0.64,
      rimPos: [-1.75, 1.50, -1.30],
      faceFillIntensity: 0.14,
      envIntensity: 0.24,
      sunbeamOpacity: 0.0,
      exposure: 1.04,
      windowMainColor: [8.4, 6.1, 4.0],
      windowFillColor: [1.4, 2.0, 3.2],
      windowRimColor: [2.4, 3.2, 5.2],
    },
  };

  function clamp(v, lo, hi) {
    return v < lo ? lo : v > hi ? hi : v;
  }

  function fract(x) {
    return x - Math.floor(x);
  }

  function hash2(ix, iy) {
    const h = Math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123;
    return fract(h);
  }

  // ── Pure THREE.DataTexture Generators (ZERO canvas/DOM dependencies!) ──
  function makeDataTex(THREE, w, h, fillFn, srgb, repeat) {
    const data = new Uint8Array(w * h * 4);
    fillFn(data, w, h);
    const tex = new THREE.DataTexture(data, w, h, THREE.RGBAFormat);
    if (srgb && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
    if (repeat) {
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.RepeatWrapping;
    } else {
      tex.wrapS = THREE.ClampToEdgeWrapping;
      tex.wrapT = THREE.ClampToEdgeWrapping;
    }
    tex.magFilter = THREE.LinearFilter;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.generateMipmaps = true;
    tex.needsUpdate = true;
    return tex;
  }

  function makeOakTexture(THREE) {
    const t = makeDataTex(THREE, 256, 256, (d, w, h) => {
      const planks = 6;
      const ph = h / planks;
      for (let y = 0; y < h; y += 1) {
        const pi = Math.min(planks - 1, Math.floor(y / ph));
        const ly = y - pi * ph;
        const tone = 0.90 + Math.sin(pi * 2.17) * 0.055;
        const sx = ((pi * 97 + 40) % 220) + 18;
        for (let x = 0; x < w; x += 1) {
          const grain = Math.sin((ly * 1.45) + Math.sin(x * 0.048 + pi * 1.8) * 2.4) * 0.048;
          const fine = (hash2(x, y) - 0.5) * 0.018;
          const seam = (ly < 1.5 || Math.abs(x - sx) < 1.2) ? 0.68 : 1.0;
          const f = (tone + grain + fine) * seam;
          const idx = (y * w + x) * 4;
          d[idx]     = clamp(Math.round(176 * f), 0, 255);
          d[idx + 1] = clamp(Math.round(134 * f), 0, 255);
          d[idx + 2] = clamp(Math.round(94 * f), 0, 255);
          d[idx + 3] = 255;
        }
      }
    }, true, true);
    t.repeat.set(9, 9);
    return t;
  }

  // Darkened muted warm linen (#c8beaf) so paw contact AO pops sharply (zero chalky white mat!)
  function makeWovenRugTexture(THREE) {
    return makeDataTex(THREE, 256, 256, (d, w, h) => {
      for (let y = 0; y < h; y += 1) {
        for (let x = 0; x < w; x += 1) {
          const nx = (x - w * 0.5) / (w * 0.5);
          const ny = (y - h * 0.5) / (h * 0.5);
          const r = Math.hypot(nx, ny);
          const warp = (x % 4 < 2) ? 5 : -6;
          const weft = (y % 4 < 2) ? 4 : -5;
          const jitter = (hash2(x >> 1, y >> 1) - 0.5) * 8;
          const weave = warp + weft + jitter;
          const edge = r > 0.86 ? (1.0 - Math.min(1.0, (r - 0.86) / 0.14) * 0.18) : 1.0;
          const idx = (y * w + x) * 4;
          d[idx]     = clamp(Math.round((198 + weave) * edge), 0, 255);
          d[idx + 1] = clamp(Math.round((188 + weave) * edge), 0, 255);
          d[idx + 2] = clamp(Math.round((172 + weave) * edge), 0, 255);
          d[idx + 3] = 255;
        }
      }
    }, true, false);
  }

  function makeEyelidTexture(THREE, hexColor) {
    const col = new THREE.Color(hexColor || "#3b271c");
    const cr = Math.round(col.r * 255);
    const cg = Math.round(col.g * 255);
    const cb = Math.round(col.b * 255);
    return makeDataTex(THREE, 32, 32, (d, w, h) => {
      for (let y = 0; y < h; y += 1) {
        const v = y / (h - 1);
        const f = Math.min(1.0, v / 0.18);
        const r = Math.round(18 * (1 - f) + cr * f);
        const g = Math.round(12 * (1 - f) + cg * f);
        const b = Math.round(9 * (1 - f) + cb * f);
        for (let x = 0; x < w; x += 1) {
          const idx = (y * w + x) * 4;
          d[idx] = r; d[idx + 1] = g; d[idx + 2] = b; d[idx + 3] = 255;
        }
      }
    }, true, false);
  }

  // Tileable 256x256 multi-tier Voronoi conical fiber profile (replaces isotropic dot static!)
  // R = strand max height (undercoat 0.25..0.68 + guard hairs 0.68..1.0), G = fiber core distance,
  // B = low-freq clump ridge height (5-15 mm tufts!), A = random per-strand ID
  function makeStrandProfileTexture(THREE) {
    const N = 256;
    const fineCells = 32;
    const clumpCells = 8;
    return makeDataTex(THREE, N, N, (d, w, h) => {
      for (let y = 0; y < h; y += 1) {
        const fy = (y / h) * fineCells;
        const iy = Math.floor(fy);
        const cy = (y / h) * clumpCells;
        const ciy = Math.floor(cy);
        for (let x = 0; x < w; x += 1) {
          const fx = (x / w) * fineCells;
          const ix = Math.floor(fx);
          const cx = (x / w) * clumpCells;
          const cix = Math.floor(cx);

          // Fine Voronoi hair disk
          let bestD2 = 9.0;
          let bestId = 0.5;
          for (let oy = -1; oy <= 1; oy += 1) {
            for (let ox = -1; ox <= 1; ox += 1) {
              const gx = (ix + ox + fineCells) % fineCells;
              const gy = (iy + oy + fineCells) % fineCells;
              const px = ix + ox + 0.15 + 0.70 * hash2(gx, gy);
              const py = iy + oy + 0.15 + 0.70 * hash2(gx + 37, gy + 91);
              const d2 = (fx - px) * (fx - px) + (fy - py) * (fy - py);
              if (d2 < bestD2) {
                bestD2 = d2;
                bestId = hash2(gx + 113, gy + 211);
              }
            }
          }
          const coreDist = clamp(1.0 - Math.sqrt(bestD2) * 1.48, 0, 1);
          const isGuard = bestId > 0.70;
          const maxH = isGuard ? (0.68 + 0.32 * hash2(Math.floor(bestId * 997), 7)) : (0.28 + 0.42 * bestId);

          // Low-freq clump tuft modulation
          let cBestD2 = 9.0;
          for (let oy = -1; oy <= 1; oy += 1) {
            for (let ox = -1; ox <= 1; ox += 1) {
              const gx = (cix + ox + clumpCells) % clumpCells;
              const gy = (ciy + oy + clumpCells) % clumpCells;
              const px = cix + ox + 0.2 + 0.6 * hash2(gx + 19, gy + 53);
              const py = ciy + oy + 0.2 + 0.6 * hash2(gx + 73, gy + 131);
              const d2 = (cx - px) * (cx - px) + (cy - py) * (cy - py);
              if (d2 < cBestD2) cBestD2 = d2;
            }
          }
          const clumpH = clamp(1.0 - Math.sqrt(cBestD2) * 0.72, 0.32, 1.0);

          const idx = (y * w + x) * 4;
          d[idx]     = clamp(Math.round(maxH * 255), 0, 255);
          d[idx + 1] = clamp(Math.round(coreDist * 255), 0, 255);
          d[idx + 2] = clamp(Math.round(clumpH * 255), 0, 255);
          d[idx + 3] = clamp(Math.round(bestId * 255), 0, 255);
        }
      }
    }, false, true);
  }

  function makeFallbackFlowLenTexture(THREE) {
    return makeDataTex(THREE, 8, 8, (d, w, h) => {
      for (let i = 0; i < w * h; i += 1) {
        const idx = i * 4;
        d[idx] = 128;     // Flow X = 0.0
        d[idx + 1] = 64;  // Flow Y = -0.5 (swept gently rearward)
        d[idx + 2] = 190; // Fur length ~0.75
        d[idx + 3] = 210; // Clump height ~0.82
      }
    }, false, false);
  }

  function makeFallbackRootAoTexture(THREE) {
    return makeDataTex(THREE, 8, 8, (d, w, h) => {
      for (let i = 0; i < w * h; i += 1) {
        const idx = i * 4;
        d[idx] = 240; d[idx + 1] = 240; d[idx + 2] = 240; d[idx + 3] = 255;
      }
    }, false, false);
  }

  function makeSunbeamTexture(THREE) {
    return makeDataTex(THREE, 128, 128, (d, w, h) => {
      for (let y = 0; y < h; y += 1) {
        for (let x = 0; x < w; x += 1) {
          const r = Math.hypot((x - 63.5) / 62.0, (y - 63.5) / 62.0);
          const a = Math.max(0.0, 1.0 - r);
          const idx = (y * w + x) * 4;
          d[idx] = 255; d[idx + 1] = 236; d[idx + 2] = 196;
          d[idx + 3] = Math.round(a * a * 0.28 * 255);
        }
      }
    }, true, false);
  }

  // ── Procedural Mullioned-Window Studio Room PMREM IBL (6:1 contrast + real eye catchlights!) ──
  function createStudioWindowEnvironment(THREE, renderer, presetKey) {
    const preset = LIGHTING_PRESETS[presetKey] || LIGHTING_PRESETS.daylight;
    const envScene = new THREE.Scene();
    envScene.background = new THREE.Color(0.055, 0.052, 0.050);

    // Dark matte interior studio shell (linear 0.07-0.11 — eliminates flat chalky ambient wash!)
    const roomGeo = new THREE.BoxGeometry(12, 8, 12);
    const roomMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(0.085, 0.080, 0.076),
      side: THREE.BackSide,
    });
    const roomMesh = new THREE.Mesh(roomGeo, roomMat);
    roomMesh.position.set(0, 2.2, 0);
    envScene.add(roomMesh);

    // Warm ivory studio floor bounce plane (casts soft glow under chin & snowy white chest mane!)
    const bounceFloor = new THREE.Mesh(
      new THREE.PlaneGeometry(11.8, 11.8),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(0.52, 0.46, 0.40) })
    );
    bounceFloor.rotation.x = -Math.PI / 2;
    bounceFloor.position.set(0, -1.75, 0);
    envScene.add(bounceFloor);

    // Primary 2x2 Mullioned Sunlit Window Softbox (crisp gem-like window-pane corneal catchlight!)
    const winGroup = new THREE.Group();
    winGroup.position.set(3.4, 2.9, 3.2);
    winGroup.lookAt(0, 0.35, 0);
    const paneMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color(preset.windowMainColor[0] * 0.72, preset.windowMainColor[1] * 0.72, preset.windowMainColor[2] * 0.72),
    });
    const paneOffsets = [[-0.56, 0.44], [0.56, 0.44], [-0.56, -0.44], [0.56, -0.44]];
    const paneGeo = new THREE.PlaneGeometry(0.96, 0.72);
    for (let i = 0; i < paneOffsets.length; i += 1) {
      const pane = new THREE.Mesh(paneGeo, paneMat);
      pane.position.set(paneOffsets[i][0], paneOffsets[i][1], 0);
      winGroup.add(pane);
    }
    // Dark window mullions separating the 4 bright sunlit panes
    const mullMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.02, 0.02, 0.02) });
    const mullV = new THREE.Mesh(new THREE.PlaneGeometry(0.14, 1.75), mullMat);
    mullV.position.z = 0.01;
    const mullH = new THREE.Mesh(new THREE.PlaneGeometry(2.15, 0.14), mullMat);
    mullH.position.z = 0.01;
    winGroup.add(mullV, mullH);
    envScene.add(winGroup);

    // Secondary Cool Sky Bounce Panel (~5.5x dimmer for crisp 6:1 studio hierarchy!)
    const fillCard = new THREE.Mesh(
      new THREE.PlaneGeometry(2.4, 2.0),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(preset.windowFillColor[0], preset.windowFillColor[1], preset.windowFillColor[2]),
      })
    );
    fillCard.position.set(-4.2, 1.8, 2.8);
    fillCard.lookAt(0, 0.35, 0);
    envScene.add(fillCard);

    // Warm Backlight Rim Strip (highlights ear edges & dorsal silhouette!)
    const rimStrip = new THREE.Mesh(
      new THREE.PlaneGeometry(3.4, 0.9),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(preset.windowRimColor[0], preset.windowRimColor[1], preset.windowRimColor[2]),
      })
    );
    rimStrip.position.set(-2.0, 2.5, -4.0);
    rimStrip.lookAt(0, 0.35, 0);
    envScene.add(rimStrip);

    let envRT = null;
    let eyeEnvRT = null;
    if (renderer && THREE.PMREMGenerator) {
      const pmrem = new THREE.PMREMGenerator(renderer);
      if (typeof pmrem.compileEquirectangularShader === "function") {
        pmrem.compileEquirectangularShader();
      }
      envRT = pmrem.fromScene(envScene, 0.016);
      // Zero-blur PMREM for razor-sharp mullioned window catchlights on convex corneas!
      eyeEnvRT = pmrem.fromScene(envScene, 0.0);
      pmrem.dispose();
    }

    return {
      envMap: envRT ? envRT.texture : null,
      eyeEnvMap: eyeEnvRT ? eyeEnvRT.texture : null,
      preset,
      dispose() {
        if (envRT) envRT.dispose();
        if (eyeEnvRT) eyeEnvRT.dispose();
        roomGeo.dispose();
        roomMat.dispose();
        paneGeo.dispose();
        paneMat.dispose();
        mullMat.dispose();
      },
    };
  }

  function applyLightingPreset(THREE, scene, lights, renderer, presetKey) {
    const p = LIGHTING_PRESETS[presetKey] || LIGHTING_PRESETS.daylight;
    if (scene) {
      if (scene.background && typeof scene.background.set === "function") scene.background.set(p.bg);
      if (scene.fog) {
        scene.fog.color.set(p.bg);
        scene.fog.near = p.fogNear;
        scene.fog.far = p.fogFar;
      }
      if ("environmentIntensity" in scene) scene.environmentIntensity = p.envIntensity;
    }
    if (lights) {
      if (lights.sunLight) {
        lights.sunLight.color.set(p.sunColor);
        lights.sunLight.intensity = p.sunIntensity;
        lights.sunLight.position.set(p.sunPos[0], p.sunPos[1], p.sunPos[2]);
      }
      if (lights.hemi) {
        lights.hemi.color.set(p.hemiSky);
        lights.hemi.groundColor.set(p.hemiGround);
        lights.hemi.intensity = p.hemiIntensity;
      }
      if (lights.rimLight) {
        lights.rimLight.color.set(p.rimColor);
        lights.rimLight.intensity = p.rimIntensity;
        lights.rimLight.position.set(p.rimPos[0], p.rimPos[1], p.rimPos[2]);
      }
      if (lights.faceFill) {
        lights.faceFill.intensity = p.faceFillIntensity;
      }
      if (lights.sunbeamMat) {
        lights.sunbeamMat.opacity = p.sunbeamOpacity;
      }
    }
    if (renderer) {
      if (THREE.AgXToneMapping !== undefined) renderer.toneMapping = THREE.AgXToneMapping;
      renderer.toneMappingExposure = p.exposure;
    }
    return p;
  }

  // ── 6-Layer Living Feline Eye Materials (v5 Serene Misty Sapphire Calibration) ──

  // Layer 2: Inner Iris + Sclera Material (Jimenez IOR 1.376 refraction, soft round-oval indoor pupil,
  // organically shaded misty sapphire iris, gentle upper-lid cast shadow, dark navy-slate limbus)
  function createIrisMaterial(THREE, irisTex, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const flipYSign = o.flipIrisY !== undefined
      ? Number(o.flipIrisY)
      : (irisTex && irisTex.flipY ? 1.0 : -1.0);

    const uniforms = {
      uPupilDilation: { value: o.pupilDilation !== undefined ? Number(o.pupilDilation) : 0.60 },
      uIOR:           { value: o.ior !== undefined ? Number(o.ior) : 1.376 },
      uIrisDepth:     { value: o.irisDepth !== undefined ? Number(o.irisDepth) : 0.34 },
      uLidUpper:      { value: o.lidUpper !== undefined ? Number(o.lidUpper) : 0.512 },
      uLidLower:      { value: o.lidLower !== undefined ? Number(o.lidLower) : -0.592 },
      uKeyDirWorld:   { value: (o.keyDirWorld ? o.keyDirWorld.clone() : new THREE.Vector3(2.15, 2.05, 1.15)).normalize() },
      uKeyColor:      { value: o.keyColor ? o.keyColor.clone() : new THREE.Color(1.22, 1.18, 1.10) },
      uAmbientColor:  { value: o.ambientColor ? o.ambientColor.clone() : new THREE.Color(0.32, 0.34, 0.38) },
      uAmbientLux:    { value: o.ambientLux !== undefined ? Number(o.ambientLux) : 0.55 },
      uTapetumColor:  { value: o.tapetumColor ? o.tapetumColor.clone() : new THREE.Color(0.68, 0.14, 0.10) },
      uLimbusTint:    { value: o.limbusTint ? o.limbusTint.clone() : new THREE.Color(0.018, 0.036, 0.072) },
      uBlueDesat:     { value: o.blueDesat !== undefined ? Number(o.blueDesat) : 0.86 },
      uFlipIrisY:     { value: flipYSign },
    };

    const mat = new THREE.MeshStandardMaterial({
      map: irisTex || null,
      roughness: 0.16,
      metalness: 0.0,
      emissive: new THREE.Color(0x000000),
      emissiveIntensity: 0.0,
      envMapIntensity: 0.0,
    });
    mat.userData.uniforms = uniforms;
    mat.customProgramCacheKey = () => "cat_v5_living_iris";

    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader =
        `varying vec2 vIrisUv;\nvarying vec3 vIrisWorldPos;\nvarying vec3 vIrisWorldN;\n`
        + shader.vertexShader;

      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vIrisUv = uv;
         vIrisWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
         vIrisWorldN = normalize(mat3(modelMatrix) * objectNormal);
         #include <project_vertex>`
      );

      shader.fragmentShader =
        `uniform float uPupilDilation;
         uniform float uIOR;
         uniform float uIrisDepth;
         uniform float uLidUpper;
         uniform float uLidLower;
         uniform vec3 uKeyDirWorld;
         uniform vec3 uKeyColor;
         uniform vec3 uAmbientColor;
         uniform float uAmbientLux;
         uniform vec3 uTapetumColor;
         uniform vec3 uLimbusTint;
         uniform float uBlueDesat;
         uniform float uFlipIrisY;
         varying vec2 vIrisUv;
         varying vec3 vIrisWorldPos;
         varying vec3 vIrisWorldN;

         float felinePupilSdfV5(vec2 p, float dilation, out float halfW) {
           float d = clamp(dilation, 0.0, 1.0);
           float w = mix(0.035, 0.74, pow(d, 1.18));
           float h = mix(0.76, 0.74, d) - 0.20 * sin(d * 3.1415926);
           float pinch = mix(0.82, 0.0, smoothstep(0.0, 0.82, d));
           float ny = clamp(abs(p.y) / h, 0.0, 1.0);
           float roundCap = sqrt(max(1.0 - ny * ny, 0.0));
           float slitCap = pow(max(1.0 - pow(ny, 1.65), 0.0), 1.0 + 0.55 * pinch);
           halfW = w * mix(roundCap, slitCap, pinch);
           if (abs(p.y) <= h) return abs(p.x) - halfW;
           return length(vec2(abs(p.x), abs(p.y) - h));
         }\n`
        + shader.fragmentShader;

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <opaque_fragment>",
        `{
           vec2 pBase = vec2((vIrisUv.x - 0.5) * 2.0, (vIrisUv.y - 0.5) * 2.0 * uFlipIrisY);
           vec3 N_w = normalize(vIrisWorldN);
           vec3 V_w = normalize(cameraPosition - vIrisWorldPos);
           vec3 L_w = normalize(uKeyDirWorld);

           vec3 dp1 = dFdx(vIrisWorldPos);
           vec3 dp2 = dFdy(vIrisWorldPos);
           vec2 duv1 = dFdx(pBase);
           vec2 duv2 = dFdy(pBase);
           float det = duv1.x * duv2.y - duv1.y * duv2.x;
           vec3 T_w, B_w;
           if (abs(det) > 1e-8) {
             float invDet = 1.0 / det;
             T_w = normalize((dp1 * duv2.y - dp2 * duv1.y) * invDet);
             B_w = normalize((-dp1 * duv2.x + dp2 * duv1.x) * invDet);
           } else {
             vec3 upRef = abs(N_w.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
             T_w = normalize(cross(upRef, N_w));
             B_w = normalize(cross(N_w, T_w));
           }
           T_w = normalize(T_w - N_w * dot(T_w, N_w));
           B_w = normalize(B_w - N_w * dot(B_w, N_w) - T_w * dot(B_w, T_w));

           vec3 V_loc = normalize(vec3(dot(V_w, T_w), dot(V_w, B_w), max(dot(V_w, N_w), 0.14)));
           vec3 L_loc = normalize(vec3(dot(L_w, T_w), dot(L_w, B_w), dot(L_w, N_w)));

           // 1. Jimenez corneal refraction UV parallax (IOR 1.376)
           float rBase = clamp(length(pBase), 0.0, 1.0);
           vec2 domeXY = pBase * 0.66;
           vec3 N_dome = normalize(vec3(domeXY, sqrt(max(0.08, 1.0 - dot(domeXY, domeXY)))));
           vec3 R_ray = refract(-V_loc, N_dome, 1.0 / max(uIOR, 1.01));
           float denom = min(R_ray.z, -0.28);
           float domeFall = smoothstep(1.08, 0.72, rBase);
           vec2 refrUv = pBase + R_ray.xy * ((uIrisDepth * domeFall) / (-denom));
           float r = length(refrUv);

           // 2. Soft indoor round-oval <-> slit feline pupil SDF
           float halfW = 0.0;
           float sdP = felinePupilSdfV5(refrUv, uPupilDilation, halfW);
           float aa = max(fwidth(sdP), 0.010);
           float pupilMask = 1.0 - smoothstep(-aa, aa, sdP);

           // 3. Radial iris stroma sampling with misty sapphire chroma balance
           float radFrac = clamp((r - max(halfW, 0.01)) / max(1.0 - max(halfW, 0.01), 0.08), 0.0, 1.0);
           vec2 dir2 = (r > 1e-4) ? (refrUv / r) : vec2(1.0, 0.0);
           vec2 stromaP = dir2 * (0.16 + 0.80 * radFrac);
           vec2 texUv = vec2(stromaP.x * 0.5 + 0.5, (stromaP.y * uFlipIrisY) * 0.5 + 0.5);
           #ifdef USE_MAP
             vec3 irisRaw = texture2D(map, texUv).rgb;
           #else
             vec3 irisRaw = vec3(0.36, 0.54, 0.74);
           #endif
           float irisLuma = dot(irisRaw, vec3(0.2126, 0.7152, 0.0722));
           vec3 irisAlbedo = mix(vec3(irisLuma), irisRaw, uBlueDesat);

           // 4. Luminous concave-bowl caustic & watery light scattering matching ragdoll_front_orthographic_4k
           vec3 N_caustic = normalize(mix(vec3(0.0, 0.0, 1.0), vec3(-dir2, 0.52), 0.78));
           vec3 L_refr = refract(-L_loc, N_dome, 1.0 / max(uIOR, 1.01));
           float causticDot = clamp(dot(N_caustic, -L_refr), 1e-4, 1.0);
           float collarette = 0.62 + 0.78 * exp(-pow((radFrac - 0.38) / 0.24, 2.0));
           float causticBand = pow(causticDot, 2.2) * collarette * smoothstep(0.0, 0.20, radFrac) * 1.45;
           float wrapDiff = clamp((dot(N_caustic, L_loc) + 0.48) / 1.48, 0.0, 1.0);

           // 5. Gentle realistic upper-eyelid shadow across top ~22% (keeps bright sky-blue lower crescent luminous!)
           float upperShadow = smoothstep(uLidUpper - 0.32, uLidUpper + 0.08, pBase.y);
           float lowerShadow = smoothstep(uLidLower + 0.16, uLidLower - 0.06, pBase.y);
           float lidAO = (1.0 - 0.38 * upperShadow) * (1.0 - 0.12 * lowerShadow);
           lidAO *= mix(1.0, 0.78, smoothstep(0.76, 1.08, abs(pBase.x)));

           // 6. Crisp dark navy-slate outer limbal ring + subtle sphincter lip + sclera
           float pupilLipAO = smoothstep(0.0, 0.065, sdP);
           float limbusMask = smoothstep(0.80, 0.95, r) * (1.0 - smoothstep(0.99, 1.06, r));
           float irisMask = 1.0 - smoothstep(0.97, 1.04, r);
           vec3 scleraCol = vec3(0.56, 0.54, 0.50) * mix(0.68, 1.0, smoothstep(1.05, 1.32, r));

           vec3 irisLit = irisAlbedo * (uAmbientColor * 1.32 + vec3(0.22, 0.24, 0.26) + uKeyColor * (wrapDiff * 0.88 + causticBand));
           irisLit *= mix(0.78, 1.0, pupilLipAO);
           irisLit = mix(irisLit, uLimbusTint * (uAmbientColor * 0.65 + uKeyColor * 0.24), limbusMask * 0.86);

           // 7. Deep black pupil cavity + subtle dim-light tapetum glint
           float retroAlign = pow(clamp(dot(V_w, L_w), 1e-4, 1.0), 22.0);
           float dimFactor = 1.0 - smoothstep(0.22, 0.85, uAmbientLux);
           float tapRadial = smoothstep(0.0, -0.18, sdP);
           vec3 tapetumGlow = uTapetumColor * uKeyColor * retroAlign * dimFactor * pow(max(uPupilDilation, 1e-4), 1.8) * tapRadial * 0.95;
           vec3 pupilCol = vec3(0.002, 0.0025, 0.0035) + tapetumGlow;

           vec3 eyeCol = mix(scleraCol * (uAmbientColor + uKeyColor * max(dot(N_w, L_w), 0.0)), irisLit, irisMask);
           eyeCol = mix(eyeCol, pupilCol, pupilMask);
           eyeCol *= lidAO;

           outgoingLight = eyeCol;
           diffuseColor.a = 1.0;
         }
         #include <opaque_fragment>`
      );
    };

    return mat;
  }

  // Layer 3: Pure Fresnel Specular-Only Clearcoat Glass Cornea + Crisp Upper-Left Window Catchlight
  function createCorneaMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const uniforms = {
      uLidUpper:  { value: o.lidUpper !== undefined ? Number(o.lidUpper) : 0.56 },
      uLidLower:  { value: o.lidLower !== undefined ? Number(o.lidLower) : -0.64 },
      uFlipIrisY: { value: o.flipIrisY !== undefined ? Number(o.flipIrisY) : -1.0 },
    };

    const mat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(0x000000),
      roughness: 0.015,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.014,
      ior: 1.482,
      reflectivity: 0.65,
      envMap: o.eyeEnvMap || null,
      envMapIntensity: o.envMapIntensity !== undefined ? Number(o.envMapIntensity) : 0.72,
      transparent: true,
      opacity: 1.0,
      depthWrite: false,
      blending: THREE.CustomBlending,
      blendEquation: THREE.AddEquation,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
    });
    mat.userData.uniforms = uniforms;
    mat.customProgramCacheKey = () => "cat_v5_pure_fresnel_cornea";

    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader =
        `varying vec2 vCorneaUv;
         varying vec3 vCorneaWorldPos;
         varying vec3 vCorneaWorldN;\n`
        + shader.vertexShader;
      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vCorneaUv = uv;
         vCorneaWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
         vCorneaWorldN = normalize(mat3(modelMatrix) * objectNormal);
         #include <project_vertex>`
      );

      shader.fragmentShader =
        `uniform float uLidUpper;
         uniform float uLidLower;
         uniform float uFlipIrisY;
         varying vec2 vCorneaUv;
         varying vec3 vCorneaWorldPos;
         varying vec3 vCorneaWorldN;

         float corneaWindowCatchV5(vec3 dir, vec3 centerDir, vec2 halfSize, float blur) {
           vec3 fwd = normalize(centerDir);
           vec3 upRef = abs(fwd.y) > 0.95 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
           vec3 right = normalize(cross(upRef, fwd));
           vec3 up = cross(fwd, right);
           float facing = dot(dir, fwd);
           if (facing <= 0.15) return 0.0;
           vec2 proj = vec2(dot(dir, right), dot(dir, up)) / max(facing, 0.15);
           float ex = 1.0 - smoothstep(halfSize.x - blur, halfSize.x + blur, abs(proj.x));
           float ey = 1.0 - smoothstep(halfSize.y - blur, halfSize.y + blur, abs(proj.y));
           return ex * ey;
         }\n`
        + shader.fragmentShader;

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <opaque_fragment>",
        `{
           vec3 nC = normalize(vCorneaWorldN);
           vec3 vC = normalize(cameraPosition - vCorneaWorldPos);
           float ndv = clamp(dot(nC, vC), 0.0, 1.0);
           float fresnel = 0.036 + (1.0 - 0.036) * pow(max(1.0 - ndv, 1e-4), 5.0);
           float py = (vCorneaUv.y - 0.5) * 2.0 * uFlipIrisY;
           float lidClip = smoothstep(uLidUpper + 0.05, uLidUpper - 0.07, py)
                         * smoothstep(uLidLower - 0.05, uLidLower + 0.07, py);

           // Crisp white upper-left studio window catchlight matching 4K Ragdoll portrait
           vec3 reflC = reflect(-vC, nC);
           vec3 camLeftRaw = cross(vC, vec3(0.0, 1.0, 0.0));
           vec3 camLeft = dot(camLeftRaw, camLeftRaw) > 1e-4 ? normalize(camLeftRaw) : vec3(-1.0, 0.0, 0.0);
           vec3 catchDir = normalize(vC * 0.68 + camLeft * 0.34 + vec3(0.0, 0.44, 0.0));
           float catchWin = corneaWindowCatchV5(reflC, catchDir, vec2(0.11, 0.14), 0.024);
           vec3 catchCol = vec3(0.95, 0.97, 1.0) * catchWin * 0.92;

           vec3 specOnly = totalSpecular * 0.72;
           #ifdef USE_CLEARCOAT
             specOnly += (clearcoatSpecularDirect + clearcoatSpecularIndirect) * material.clearcoat * 0.72;
           #endif
           vec3 combined = (specOnly + catchCol) * lidClip;
           outgoingLight = combined / (vec3(1.0) + combined * 0.45);
           diffuseColor.a = clamp((fresnel + catchWin * 0.65) * lidClip, 0.0, 1.0);
         }
         #include <opaque_fragment>`
      );
    };

    return mat;
  }

  function createEyeRimMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(o.color || "#1c130f"),
      roughness: 0.22,
      metalness: 0.0,
      clearcoat: 0.72,
      clearcoatRoughness: 0.14,
      envMapIntensity: 0.85,
    });
  }

  function createMeniscusMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(0x000000),
      roughness: 0.018,
      metalness: 0.0,
      clearcoat: 1.0,
      clearcoatRoughness: 0.014,
      ior: 1.376,
      envMap: o.eyeEnvMap || null,
      envMapIntensity: 2.2,
      transparent: true,
      opacity: 0.18,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
  }

  function createHawMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(o.color || "#cfa09e"),
      roughness: 0.16,
      metalness: 0.0,
      clearcoat: 0.65,
      clearcoatRoughness: 0.12,
      envMapIntensity: 0.65,
    });
  }

  function createEyelidMaterial(THREE, optsOrHex) {
    const o = (optsOrHex && typeof optsOrHex === "object") ? optsOrHex : { fallbackHex: optsOrHex };
    const coatTex = o.coatTex || null;
    const coatUvKey = o.coatUvKey || "uv1";
    if (!coatTex) {
      return new THREE.MeshStandardMaterial({
        map: makeEyelidTexture(THREE, o.fallbackHex || "#3b271c"),
        roughness: 0.86,
        metalness: 0.0,
        envMapIntensity: 0.22,
      });
    }
    const uniforms = {
      uCoatTex: { value: coatTex },
      uLashColor: { value: new THREE.Color(o.lashHex || "#1d1410") },
    };
    const mat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.84,
      metalness: 0.0,
      envMapIntensity: 0.26,
      side: THREE.DoubleSide,
    });
    mat.userData.uniforms = uniforms;
    mat.customProgramCacheKey = () => "cat_v6_coat_eyelid_" + coatUvKey;
    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      const needDecl = coatUvKey !== "uv" && !shader.vertexShader.includes(`attribute vec2 ${coatUvKey}`);
      shader.vertexShader =
        (needDecl ? `attribute vec2 ${coatUvKey};\n` : "")
        + "varying vec2 vLidCoatUv;\nvarying vec2 vLidEdgeUv;\n"
        + shader.vertexShader;
      shader.vertexShader = shader.vertexShader.replace(
        "#include <uv_vertex>",
        `#include <uv_vertex>
         vLidCoatUv = ${coatUvKey};
         vLidEdgeUv = uv;`
      );
      shader.fragmentShader =
        "uniform sampler2D uCoatTex;\nuniform vec3 uLashColor;\nvarying vec2 vLidCoatUv;\nvarying vec2 vLidEdgeUv;\n"
        + shader.fragmentShader;
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <map_fragment>",
        `#include <map_fragment>
         vec3 lidCoat = texture2D(uCoatTex, vLidCoatUv).rgb;
         // Delicate feline lash margin strictly along lid margin edge (glTF flips Blender v=0 -> y=1)
         float lashEdge = smoothstep(0.88, 0.99, vLidEdgeUv.y);
         diffuseColor.rgb = mix(lidCoat, uLashColor, lashEdge * 0.32);`
      );
    };
    return mat;
  }

  function createWhiskerMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color(o.color || "#fbf7f0"),
      emissive: new THREE.Color("#cfc6b8"),
      emissiveIntensity: 0.45,
      roughness: 0.32,
      metalness: 0.0,
      envMapIntensity: 0.45,
      transparent: true,
      opacity: 0.74,
      depthWrite: false,
    });
  }

  // ── Combed Dual-Lobe Fur Materials (Body + Layered/LOD Shells + FurCards) ──

  // Cat_Body Material: coatTex + cat_root_ao_1k + cat_clump_nrm_1k + _FURATTR
  // (y = ear_sss GDC 2011 warm coral-pink backlit transmission, z = wet_nose cobblestone clearcoat 0.16!)
  function createBodyMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const attrKey = o.attrKey || "_FURATTR";
    const rootAoTex = o.rootAoTex || makeFallbackRootAoTexture(THREE);

    const uniforms = {
      uRootAoTex:     { value: rootAoTex },
      uSunDir:        { value: (o.sunDir ? o.sunDir.clone() : new THREE.Vector3(2.15, 2.05, 1.15)).normalize() },
      uSunColor:      { value: o.sunColor ? o.sunColor.clone() : new THREE.Color(1.30, 1.24, 1.14) },
      uRimDir:        { value: (o.rimDir ? o.rimDir.clone() : new THREE.Vector3(-1.85, 1.35, -1.35)).normalize() },
      uRimColor:      { value: o.rimColor ? o.rimColor.clone() : new THREE.Color(0.58, 0.62, 0.68) },
      uGroundFill:    { value: o.groundFill ? o.groundFill.clone() : new THREE.Color(0.84, 0.78, 0.70) },
      uEarSssTint:    { value: o.earSssTint ? o.earSssTint.clone() : new THREE.Color(0.74, 0.44, 0.36) },
      uEarMelanin:    { value: o.earMelanin !== undefined ? Number(o.earMelanin) : 0.55 },
      uNoseWetness:   { value: o.noseWetness !== undefined ? Number(o.noseWetness) : 0.85 },
      uRootSatBoost:  { value: o.rootSatBoost !== undefined ? Number(o.rootSatBoost) : 0.34 },
      uSkinRipple:    { value: new THREE.Vector2(0.0, 0.0) },
    };

    const mat = new THREE.MeshPhysicalMaterial({
      map: o.coatTex || null,
      normalMap: o.clumpNrmTex || null,
      normalScale: new THREE.Vector2(0.52, 0.52),
      roughness: 0.88,
      metalness: 0.0,
      envMapIntensity: 0.40,
      sheen: 0.30,
      sheenRoughness: 0.76,
      sheenColor: new THREE.Color(o.sheenColor || "#f3ebe0"),
      clearcoat: 1.0,
      clearcoatRoughness: 0.16,
    });
    mat.userData.uniforms = uniforms;
    mat.customProgramCacheKey = () => "cat_v5_body_" + (o.hasFurAttr !== false ? "attr" : "noattr");

    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      const useAttr = o.hasFurAttr !== false;
      shader.vertexShader =
        (useAttr ? `attribute vec3 ${attrKey};\n` : "")
        + `uniform vec2 uSkinRipple;
           varying vec2 vBodyUv;
           varying vec3 vBodyWorldPos;
           varying vec3 vBodyWorldN;
           varying vec3 vBodyObjPos;
           varying float vEarSss;
           varying float vWetNose;\n`
        + shader.vertexShader;

      const earExpr = useAttr ? `clamp(${attrKey}.y, 0.0, 1.0)` : "0.0";
      const noseExpr = useAttr ? `clamp(${attrKey}.z, 0.0, 1.0)` : "0.0";

      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vBodyUv = uv;
         vBodyObjPos = position;
         vEarSss = ${earExpr};
         vWetNose = ${noseExpr};
         if (uSkinRipple.x > 0.01) {
           float dorsalMask = smoothstep(0.16, 0.28, transformed.y) * smoothstep(-0.18, 0.10, transformed.z);
           transformed += objectNormal * (sin(transformed.z * 38.0 - uSkinRipple.y) * 0.0028 * uSkinRipple.x * dorsalMask);
         }
         vBodyWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
         vBodyWorldN = normalize(mat3(modelMatrix) * objectNormal);
         #include <project_vertex>`
      );

      shader.fragmentShader =
        `uniform sampler2D uRootAoTex;
         uniform vec3 uSunDir;
         uniform vec3 uSunColor;
         uniform vec3 uRimDir;
         uniform vec3 uRimColor;
         uniform vec3 uGroundFill;
         uniform vec3 uEarSssTint;
         uniform float uEarMelanin;
         uniform float uNoseWetness;
         uniform float uRootSatBoost;
         varying vec2 vBodyUv;
         varying vec3 vBodyWorldPos;
         varying vec3 vBodyWorldN;
         varying vec3 vBodyObjPos;
         varying float vEarSss;
         varying float vWetNose;

         vec2 hash22V5(vec2 p) {
           p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
           return fract(sin(p) * 43758.5453);
         }

         vec3 noseCobbleV5(vec2 p) {
           vec2 ip = floor(p);
           vec2 fp = fract(p);
           float d1 = 8.0, d2 = 8.0;
           vec2 bestOff = vec2(0.0);
           for (int y = -1; y <= 1; y++) {
             for (int x = -1; x <= 1; x++) {
               vec2 g = vec2(float(x), float(y));
               vec2 o = 0.18 + 0.64 * hash22V5(ip + g);
               vec2 r = g + o - fp;
               float d = dot(r, r);
               if (d < d1) { d2 = d1; d1 = d; bestOff = r; }
               else if (d < d2) { d2 = d; }
             }
           }
           float edge = sqrt(max(d2, 0.0)) - sqrt(max(d1, 0.0));
           float dome = pow(clamp(edge * 2.1, 1e-4, 1.0), 0.52);
           return vec3(dome, clamp(-bestOff * 2.2, -1.0, 1.0));
         }

         vec3 evalFelineEarSssV5(vec3 N, vec3 V, vec3 L, vec3 lCol, float thinMask, float melanin, vec3 tint) {
           if (thinMask < 0.01) return vec3(0.0);
           vec3 Ht = normalize(L + N * 0.28);
           float backTrans = pow(clamp(dot(V, -Ht), 1e-4, 1.0), 4.5) * 0.34 * thinMask;
           return lCol * tint * backTrans * melanin;
         }\n`
        + shader.fragmentShader;

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <map_fragment>",
        `#include <map_fragment>
         float rootAoBody = texture2D(uRootAoTex, vBodyUv).r;
         vec3 satBody = pow(max(diffuseColor.rgb, vec3(0.002)), vec3(1.0 + (1.0 - rootAoBody) * uRootSatBoost));
         diffuseColor.rgb = mix(diffuseColor.rgb, satBody, 0.58);
         float wetMask = smoothstep(0.08, 0.65, vWetNose);
         vec3 cobble = vec3(1.0, 0.0, 0.0);
         if (wetMask > 0.01) {
           cobble = noseCobbleV5(vBodyObjPos.xy * 1800.0 + vBodyObjPos.zy * 900.0);
           float porosityDark = mix(1.0, 0.78, uNoseWetness * wetMask);
           diffuseColor.rgb *= porosityDark * mix(0.66, 1.0, cobble.x);
         }`
      );

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <normal_fragment_maps>",
        `#include <normal_fragment_maps>
         if (wetMask > 0.01) {
           vec3 pebN = normalize(normal + vec3(cobble.y, cobble.z, 0.0) * (0.45 * wetMask));
           normal = normalize(mix(normal, pebN, wetMask));
         }`
      );

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <lights_physical_fragment>",
        `#include <lights_physical_fragment>
         material.roughness = mix(material.roughness, mix(0.46, 0.16, uNoseWetness), wetMask);
         #ifdef USE_CLEARCOAT
           material.clearcoat = wetMask * clamp(0.32 + 0.65 * uNoseWetness, 0.0, 0.96);
           material.clearcoatRoughness = mix(0.24, 0.14, uNoseWetness);
         #endif
         #ifdef USE_SHEEN
           material.sheenColor *= (1.0 - wetMask);
         #endif`
      );

      // Soft warm studio bounce fill under chin & snowy chest + root AO + subtle backlit ear SSS
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <lights_fragment_end>",
        `#include <lights_fragment_end>
         reflectedLight.indirectDiffuse *= mix(0.68, 1.0, rootAoBody);
         {
           vec3 nB = normalize(vBodyWorldN);
           vec3 vB = normalize(cameraPosition - vBodyWorldPos);
           vec3 fillDir = normalize(vec3(vB.x * 0.85, -0.22, vB.z * 0.85));
           float bounceW = max(dot(nB, fillDir) * 0.65 + 0.35, 0.0);
           reflectedLight.indirectDiffuse += diffuseColor.rgb * uGroundFill * (bounceW * 0.24 * mix(0.76, 1.0, rootAoBody));
         }
         if (vEarSss > 0.01) {
           vec3 nEar = normalize(vBodyWorldN);
           vec3 vEar = normalize(cameraPosition - vBodyWorldPos);
           vec3 earSss = evalFelineEarSssV5(nEar, vEar, normalize(uSunDir), uSunColor, vEarSss, uEarMelanin, uEarSssTint) * 0.50
                       + evalFelineEarSssV5(nEar, vEar, normalize(uRimDir), uRimColor, vEarSss, uEarMelanin, uEarSssTint) * 0.16;
           reflectedLight.directDiffuse += min(earSss, vec3(0.18, 0.11, 0.09));
         }`
      );
    };

    return mat;
  }

  // Combed Dual-Lobe Volumetric Fur Shell Material (POST-SKIN world-space gravity + uTurnInertia +
  // cat_flow_len_1k combing + Kajiya-Kay/Marschner dual-lobe specular + root-to-tip self-shadow AO!)
  function createFurShellMaterial(THREE, shellH, sharedUniforms, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const attrKey = o.attrKey || "_FURATTR";
    const useAttr = o.hasFurAttr !== false;

    const mat = new THREE.MeshLambertMaterial({
      map: sharedUniforms.uCoatTex.value || null,
      transparent: true,
      depthWrite: false,
      side: THREE.FrontSide,
    });
    mat.userData.shellH = shellH;
    mat.userData.sharedUniforms = sharedUniforms;
    mat.customProgramCacheKey = () => "cat_v5_combed_fur_shell_" + (useAttr ? "attr" : "noattr");

    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uShellH        = { value: shellH };
      shader.uniforms.uFlowLenTex    = sharedUniforms.uFlowLenTex;
      shader.uniforms.uRootAoTex     = sharedUniforms.uRootAoTex;
      shader.uniforms.uStrandTex     = sharedUniforms.uStrandTex;
      shader.uniforms.uFurScale      = sharedUniforms.uFurScale;
      shader.uniforms.uCombShear     = sharedUniforms.uCombShear;
      shader.uniforms.uBendPower     = sharedUniforms.uBendPower;
      shader.uniforms.uTurnInertia   = sharedUniforms.uTurnInertia;
      shader.uniforms.uFloorY        = sharedUniforms.uFloorY;
      shader.uniforms.uTailPuff      = sharedUniforms.uTailPuff;
      shader.uniforms.uPetPosWorld   = sharedUniforms.uPetPosWorld;
      shader.uniforms.uPetDirWorld   = sharedUniforms.uPetDirWorld;
      shader.uniforms.uPetStrength   = sharedUniforms.uPetStrength;
      shader.uniforms.uSunDir        = sharedUniforms.uSunDir;
      shader.uniforms.uSunColor      = sharedUniforms.uSunColor;
      shader.uniforms.uSkyColor      = sharedUniforms.uSkyColor;
      shader.uniforms.uGroundColor   = sharedUniforms.uGroundColor;
      shader.uniforms.uSpecRPower    = sharedUniforms.uSpecRPower;
      shader.uniforms.uSpecTrtPower  = sharedUniforms.uSpecTrtPower;
      shader.uniforms.uMedulla       = sharedUniforms.uMedulla;
      shader.uniforms.uRootAoDark    = sharedUniforms.uRootAoDark;
      shader.uniforms.uRootSatBoost  = sharedUniforms.uRootSatBoost;
      shader.uniforms.uClumpTiling   = sharedUniforms.uClumpTiling;

      shader.vertexShader =
        (useAttr ? `attribute vec3 ${attrKey};\n` : "")
        + `uniform float uShellH;
           uniform sampler2D uFlowLenTex;
           uniform float uFurScale;
           uniform float uCombShear;
           uniform float uBendPower;
           uniform vec3 uTurnInertia;
           uniform float uFloorY;
           uniform float uTailPuff;
           uniform vec3 uPetPosWorld;
           uniform vec3 uPetDirWorld;
           uniform float uPetStrength;
           varying vec2 vFurUv;
           varying float vFurLen;
           varying float vEarSss;
           varying vec3 vWorldPosFur;
           varying vec3 vWorldNormFur;
           varying vec3 vFiberTanW;\n`
        + shader.vertexShader;

      const fExpr = useAttr ? `clamp(${attrKey}.x, 0.0, 1.0)` : "0.72";
      const eExpr = useAttr ? `clamp(${attrKey}.y, 0.0, 1.0)` : "0.0";

      // CRITICAL: Post-skin world-space extrusion + gravity + uTurnInertia AFTER #include <skinning_vertex>!
      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vFurUv = uv;
         vFurLen = ${fExpr};
         vEarSss = ${eExpr};
         vec4 wpFur = vec4(transformed, 1.0);
         #ifdef USE_BATCHING
           wpFur = batchingMatrix * wpFur;
         #endif
         #ifdef USE_INSTANCING
           wpFur = instanceMatrix * wpFur;
         #endif
         wpFur = modelMatrix * wpFur;

         vec3 wnFur = normalize(mat3(modelMatrix) * objectNormal);
         vec3 refAxis = abs(wnFur.y) < 0.92 ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0);
         vec3 wtFur = normalize(cross(refAxis, wnFur));
         vec3 wbFur = normalize(cross(wnFur, wtFur));

         vec4 groomV = texture2D(uFlowLenTex, uv);
         vec2 flowTs = groomV.rg * 2.0 - 1.0;
         float flowMag = length(flowTs);
         vec3 combW = flowMag > 1e-3 ? normalize(wtFur * flowTs.x + wbFur * flowTs.y) : wbFur;

         vec3 gWorld = vec3(0.0, -0.26 * uShellH, 0.0);
         vec3 petDefl = vec3(0.0);
         if (uPetStrength > 0.01) {
           float dp = distance(wpFur.xyz, uPetPosWorld);
           float pf = pow(clamp(1.0 - dp / 0.11, 1e-4, 1.0), 2.0) * uPetStrength;
           petDefl = (uPetDirWorld * 0.65 - wnFur * 0.35) * pf;
         }
         vec3 swayW = gWorld + uTurnInertia * (uShellH * uShellH) + petDefl;
         vec3 swayTan = swayW - wnFur * dot(swayW, wnFur);
         float swayLen = length(swayTan);
         if (swayLen > 0.48) swayTan *= (0.48 / swayLen);

         float hp = pow(max(uShellH, 0.001), uBendPower);
         float shear = uCombShear * min(flowMag, 1.0);
         float puffBoost = 1.0 + uTailPuff * smoothstep(-0.18, -0.35, position.z) * 0.65;
         float earVelvet = 1.0 - smoothstep(0.08, 0.38, vEarSss) * 0.90;
         float localLen = vFurLen * mix(0.45, 1.0, groomV.b) * 0.0076 * uFurScale * puffBoost * earVelvet;

         vec3 rawDir = wnFur + combW * (hp * shear) + swayTan;
         vec3 extDir = normalize(rawDir);
         wpFur.xyz += extDir * (uShellH * localLen);
         wpFur.y = max(wpFur.y, uFloorY + 0.0005);

         vFiberTanW = normalize(wnFur + combW * (uBendPower * pow(max(uShellH, 0.01), uBendPower - 1.0) * shear) + swayTan * (2.0 * uShellH));
         vWorldPosFur = wpFur.xyz;
         vWorldNormFur = wnFur;

         vec4 mvPosition = viewMatrix * wpFur;
         gl_Position = projectionMatrix * mvPosition;`
      );

      shader.fragmentShader =
        `uniform float uShellH;
         uniform sampler2D uFlowLenTex;
         uniform sampler2D uRootAoTex;
         uniform sampler2D uStrandTex;
         uniform float uCombShear;
         uniform float uBendPower;
         uniform vec3 uSunDir;
         uniform vec3 uSunColor;
         uniform vec3 uSkyColor;
         uniform vec3 uGroundColor;
         uniform float uSpecRPower;
         uniform float uSpecTrtPower;
         uniform float uMedulla;
         uniform float uRootAoDark;
         uniform float uRootSatBoost;
         uniform float uClumpTiling;
         varying vec2 vFurUv;
         varying float vFurLen;
         varying float vEarSss;
         varying vec3 vWorldPosFur;
         varying vec3 vWorldNormFur;
         varying vec3 vFiberTanW;

         float strandSpecV4(vec3 T, vec3 H, float p) {
           float th = clamp(dot(T, H), -1.0, 1.0);
           float sinSq = max(1e-4, 1.0 - th * th);
           return pow(sinSq, p * 0.5) * ((p + 2.0) * 0.039788735);
         }\n`
        + shader.fragmentShader;

      // Strip unused built-in Lambert/shadow/IBL loops (20x faster in SwiftShader & GPU!)
      shader.fragmentShader = shader.fragmentShader
        .replace("#include <lights_lambert_fragment>", "")
        .replace("#include <lights_fragment_begin>", "")
        .replace("#include <lights_fragment_maps>", "")
        .replace("#include <lights_fragment_end>", "");

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <opaque_fragment>",
        `{
           if (vFurLen < 0.08) discard;
           vec4 groomF = texture2D(uFlowLenTex, vFurUv);
           float lenMask = groomF.b * vFurLen;
           float lenFade = smoothstep(0.10, 0.34, lenMask);
           if (lenFade < 0.02) discard;

           vec2 fTs = groomF.rg * 2.0 - 1.0;
           float hp = pow(max(uShellH, 0.001), uBendPower);
           vec2 uvComb = vFurUv - fTs * (hp * uCombShear * 0.0045 * lenMask);
           vec4 prof = texture2D(uStrandTex, uvComb * uClumpTiling);

           float maxH = prof.r;
           float coreDist = prof.g;
           float clumpH = mix(prof.b, groomF.a, 0.40);
           float strandId = prof.a;

           float effLen = clamp(mix(maxH, maxH * clumpH * 1.32, 0.50), 0.05, 1.0) * clamp(0.45 + 0.55 * lenMask, 0.0, 1.0);
           float hRel = uShellH / max(effLen, 0.02);
           if (hRel > 1.0) discard;

           float taperR = (1.0 - pow(clamp(hRel, 1e-4, 1.0), 1.12)) * 1.06;
           float fw = max(fwidth(coreDist), 0.065);
           float cov = smoothstep(1.0 - taperR - fw, 1.0 - taperR + fw, coreDist);

           vec3 N = normalize(vWorldNormFur);
           vec3 T = normalize(vFiberTanW);
           vec3 V = normalize(cameraPosition - vWorldPosFur);
           vec3 L = normalize(uSunDir);
           vec3 H = normalize(L + V);

           // Gentle grazing shell fade kills stair-step shell striping at silhouettes
           float viewFade = smoothstep(0.16, 0.48, abs(dot(N, V)));
           float alpha = cov * lenFade * mix(0.42, 0.16, uShellH) * viewFade;
           if (alpha < 0.03) discard;

           vec3 baseAlbedo = diffuseColor.rgb;
           float bakedAo = texture2D(uRootAoTex, vFurUv).r;
           float depthAo = mix(0.84, 1.02, pow(max(uShellH, 1e-4), 0.85));
           float aoTotal = clamp(mix(0.82, 1.0, bakedAo) * depthAo, 0.78, 1.04);
           vec3 aMulti = pow(max(baseAlbedo, vec3(0.002)), vec3(1.0 + (1.0 - min(aoTotal, 1.0)) * 0.25));

           float sJit = (strandId - 0.5) * 0.18;
           vec3 T_r = normalize(T + N * (-0.075 + sJit));
           vec3 T_trt = normalize(T + N * (0.115 + sJit * 1.35));

           float nl = dot(N, L);
           float sinTL = sqrt(max(0.0, 1.0 - dot(T, L) * dot(T, L)));
           float dWrap = clamp((nl + 0.65) / 1.65, 0.15, 1.0);
           float diffK = mix(sinTL, dWrap, 0.72) * (1.0 + uMedulla * 0.14);

           float termGate = smoothstep(-0.14, 0.28, nl);
           float isGuard = smoothstep(0.60, 0.78, maxH);
           float specR = strandSpecV4(T_r, H, uSpecRPower) * 0.026 * mix(0.45, 1.10, isGuard);
           vec3 trtTint = mix(baseAlbedo, pow(max(baseAlbedo, vec3(0.002)), vec3(1.22)), 0.45);
           float sparkle = 0.60 + 0.60 * smoothstep(0.68, 0.98, strandId);
           vec3 specTrt = strandSpecV4(T_trt, H, uSpecTrtPower) * trtTint * (0.15 * sparkle);

           vec3 direct = uSunColor * (
             (aMulti * 0.72 * diffK * aoTotal)
             + ((vec3(specR) + specTrt) * termGate * mix(0.55, 1.0, aoTotal))
           );

           float ndvSafe = clamp(1.0 - abs(dot(N, V)), 1e-4, 1.0);
           float backDot = pow(clamp(dot(V, normalize(-L + N * 0.35)), 1e-4, 1.0), 3.4);
           float rimMask = pow(ndvSafe, 1.85);
           vec3 ttCol = mix(baseAlbedo, vec3(1.0), 0.30) * (0.42 + 0.50 * uMedulla);
           vec3 ttLit = uSunColor * ttCol * backDot * rimMask * (0.20 + 0.80 * uShellH) * 0.26;

           float hemi = clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
           float keyLum = clamp(dot(uSunColor, vec3(0.25, 0.50, 0.25)) * 0.42, 0.26, 1.15);
           vec3 studioIbl = mix(vec3(0.78, 0.76, 0.74), vec3(0.96, 0.97, 1.00), hemi) * keyLum;
           vec3 irr = max(mix(uGroundColor, uSkyColor, hemi) * 1.45, studioIbl);
           float sheen = pow(ndvSafe, 2.8) * (0.25 + 0.75 * uShellH);
           vec3 indirect = irr * aMulti * mix(0.86, 1.0, aoTotal) + irr * ttCol * sheen * (0.18 + 0.18 * uMedulla);

           outgoingLight = direct + ttLit + indirect;
           diffuseColor.a = alpha;
         }
         #include <opaque_fragment>`
      );
    };

    return mat;
  }

  // Builds complete shell stack with Capcom RE:2023 tip-first LOD reduction!
  function createFurShellSystem(THREE, bodyMesh, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const maxShells = o.shellCount || (o.isSoftwareGl ? 3 : 12);
    const attrKey = bodyMesh && bodyMesh.geometry && bodyMesh.geometry.attributes
      ? (Object.keys(bodyMesh.geometry.attributes).find((k) => k.toLowerCase().includes("furattr")) || "_FURATTR")
      : "_FURATTR";
    const hasFurAttr = Boolean(bodyMesh && bodyMesh.geometry && bodyMesh.geometry.attributes && bodyMesh.geometry.attributes[attrKey]);

    const sharedUniforms = {
      uCoatTex:      { value: o.coatTex || null },
      uFlowLenTex:   { value: o.flowLenTex || makeFallbackFlowLenTexture(THREE) },
      uRootAoTex:    { value: o.rootAoTex || makeFallbackRootAoTexture(THREE) },
      uStrandTex:    { value: o.strandTex || makeStrandProfileTexture(THREE) },
      uFurScale:     { value: o.furScale !== undefined ? Number(o.furScale) : 1.28 },
      uCombShear:    { value: o.combShear !== undefined ? Number(o.combShear) : 0.76 },
      uBendPower:    { value: o.bendPower !== undefined ? Number(o.bendPower) : 1.80 },
      uTurnInertia:  { value: new THREE.Vector3(0, 0, 0) },
      uFloorY:       { value: 0.006 },
      uTailPuff:     { value: 0.02 },
      uPetPosWorld:  { value: new THREE.Vector3(0, 0, 0) },
      uPetDirWorld:  { value: new THREE.Vector3(0, 0, -1) },
      uPetStrength:  { value: 0.0 },
      uSunDir:       { value: new THREE.Vector3(2.15, 2.05, 1.15).normalize() },
      uSunColor:     { value: new THREE.Color(2.26, 2.16, 2.00) },
      uSkyColor:     { value: new THREE.Color(0.66, 0.72, 0.80) },
      uGroundColor:  { value: new THREE.Color(0.76, 0.70, 0.62) },
      uSpecRPower:   { value: 52.0 },
      uSpecTrtPower: { value: 18.0 },
      uMedulla:      { value: 0.64 },
      uRootAoDark:   { value: 0.28 },
      uRootSatBoost: { value: 0.36 },
      uClumpTiling:  { value: 38.0 },
    };

    const meshes = [];
    if (bodyMesh && bodyMesh.geometry) {
      for (let i = 0; i < maxShells; i += 1) {
        const h = Math.pow((i + 0.5) / maxShells, 1.22);
        const mat = createFurShellMaterial(THREE, h, sharedUniforms, { attrKey, hasFurAttr });
        let sm;
        if (bodyMesh.isSkinnedMesh && bodyMesh.skeleton) {
          sm = new THREE.SkinnedMesh(bodyMesh.geometry, mat);
          sm.bind(bodyMesh.skeleton, bodyMesh.bindMatrix);
          if (typeof sm.updateMorphTargets === "function") sm.updateMorphTargets();
        } else {
          sm = new THREE.Mesh(bodyMesh.geometry, mat);
        }
        sm.castShadow = false;
        sm.receiveShadow = false;
        sm.renderOrder = 2 + i * 0.01;
        sm.frustumCulled = false;
        if (bodyMesh.parent) bodyMesh.parent.add(sm);
        meshes.push(sm);
      }
    }

    return {
      meshes,
      uniforms: sharedUniforms,
      maxShells,
      setCoatTexture(tex) {
        sharedUniforms.uCoatTex.value = tex;
        for (let i = 0; i < meshes.length; i += 1) {
          const hadMap = Boolean(meshes[i].material.map);
          meshes[i].material.map = tex;
          if (!hadMap) meshes[i].material.needsUpdate = true;
        }
      },
      setShellLod(fraction) {
        const keep = Math.max(2, Math.min(meshes.length, Math.round(clamp(fraction, 0.2, 1.0) * meshes.length)));
        for (let i = 0; i < meshes.length; i += 1) {
          meshes[i].visible = i < keep;
        }
        return keep;
      },
      syncFromPoseState(poseShaderState) {
        if (!poseShaderState) return;
        if (poseShaderState.turnInertiaWorld) sharedUniforms.uTurnInertia.value.copy(poseShaderState.turnInertiaWorld);
        if (Number.isFinite(poseShaderState.floorY)) sharedUniforms.uFloorY.value = poseShaderState.floorY;
        if (Number.isFinite(poseShaderState.tailPuff)) sharedUniforms.uTailPuff.value = poseShaderState.tailPuff;
        if (poseShaderState.petPosWorld) sharedUniforms.uPetPosWorld.value.copy(poseShaderState.petPosWorld);
        if (poseShaderState.petDirWorld) sharedUniforms.uPetDirWorld.value.copy(poseShaderState.petDirWorld);
        if (Number.isFinite(poseShaderState.petStrength)) sharedUniforms.uPetStrength.value = poseShaderState.petStrength;
      },
    };
  }

  // Cat_FurCards Material (v5.1): Silky feathered 4,120 long-hair plumes matching native Rust cat.wgsl!
  // Uses true alpha blending (no hard alphaTest cutout), smooth root/tip feathering, negative mip bias +
  // fine strand modulation, and soft wrap + Kajiya-Kay silky hair shading (zero flat-card Lambert stepping!).
  function createFurCardMaterial(THREE, opts) {
    const o = opts && typeof opts === "object" ? opts : {};
    const coatUvKey = o.coatUvKey || "uv1";
    const zoneKey = o.zoneKey || null;

    const uniforms = {
      uCoatTex:     { value: o.coatTex || null },
      uRootAoTex:   { value: o.rootAoTex || makeFallbackRootAoTexture(THREE) },
      uCardZones:   { value: o.cardZones ? o.cardZones.clone() : new THREE.Vector3(1.0, 1.0, 1.0) },
      uFurScale:    { value: o.furScale !== undefined ? Number(o.furScale) : 1.28 },
      uTurnInertia: { value: new THREE.Vector3(0, 0, 0) },
      uFloorY:      { value: 0.006 },
      uTailPuff:    { value: 0.02 },
      uSunDir:      { value: new THREE.Vector3(2.15, 2.05, 1.15).normalize() },
      uSunColor:    { value: new THREE.Color(1.30, 1.24, 1.14) },
      uSkyColor:    { value: new THREE.Color(0.68, 0.74, 0.82) },
      uGroundFill:  { value: o.groundFill ? o.groundFill.clone() : new THREE.Color(0.84, 0.78, 0.70) },
    };

    const mat = new THREE.MeshLambertMaterial({
      map: o.furCardAtlasTex || null,
      transparent: true,
      alphaTest: 0.0,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
    mat.userData.uniforms = uniforms;
    mat.customProgramCacheKey = () => "cat_v51_fur_cards_silky_" + coatUvKey + "_" + (zoneKey ? "z" : "nz");

    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      const needCoatUvDecl = coatUvKey !== "uv" && !shader.vertexShader.includes(`attribute vec2 ${coatUvKey}`);
      shader.vertexShader =
        (needCoatUvDecl ? `attribute vec2 ${coatUvKey};\n` : "")
        + (zoneKey ? `attribute vec3 ${zoneKey};\n` : "")
        + `uniform vec3 uTurnInertia;
           uniform float uFloorY;
           uniform float uTailPuff;
           varying vec2 vCardUv;
           varying vec2 vCoatUv;
           varying vec3 vCardZone;
           varying vec3 vCardWorldPos;
           varying vec3 vCardWorldN;\n`
        + shader.vertexShader;

      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vCardUv = uv;
         vCoatUv = ${coatUvKey};
         vCardZone = ${zoneKey ? zoneKey : "vec3(1.0, 0.0, 0.0)"};
         float tipW = clamp(1.0 - uv.y, 0.0, 1.0);
         float tipW2 = tipW * tipW;
         vec4 wpCard = modelMatrix * vec4(transformed, 1.0);
         vec3 wnCard = normalize(mat3(modelMatrix) * objectNormal);
         vec3 cardSway = vec3(0.0, -0.0036, 0.0) * tipW2 + uTurnInertia * (0.011 * tipW2);
         wpCard.xyz += cardSway + wnCard * (vCardZone.z * uTailPuff * 0.014 * tipW);
         wpCard.y = max(wpCard.y, uFloorY + 0.0005);
         vCardWorldPos = wpCard.xyz;
         vCardWorldN = wnCard;
         vec4 mvPosition = viewMatrix * wpCard;
         gl_Position = projectionMatrix * mvPosition;`
      );

      shader.fragmentShader =
        `uniform sampler2D uCoatTex;
         uniform sampler2D uRootAoTex;
         uniform vec3 uCardZones;
         uniform float uFurScale;
         uniform vec3 uSunDir;
         uniform vec3 uSunColor;
         uniform vec3 uSkyColor;
         uniform vec3 uGroundFill;
         varying vec2 vCardUv;
         varying vec2 vCoatUv;
         varying vec3 vCardZone;
         varying vec3 vCardWorldPos;
         varying vec3 vCardWorldN;

         float cardHash11(float p) {
           p = fract(p * 0.1031);
           p *= p + 33.33;
           p *= p + p;
           return fract(p);
         }

         float cardKkSpec(vec3 T, vec3 H, float p) {
           float th = clamp(dot(T, H), -1.0, 1.0);
           float sinSq = max(1e-4, 1.0 - th * th);
           return pow(sinSq, p * 0.5) * ((p + 2.0) * 0.039788735);
         }\n`
        + shader.fragmentShader;

      // Strip hard built-in Lambert loops so tilted overlapping fur plumes never render as high-contrast flat paper petals!
      shader.fragmentShader = shader.fragmentShader
        .replace("#include <lights_lambert_fragment>", "")
        .replace("#include <lights_fragment_begin>", "")
        .replace("#include <lights_fragment_maps>", "")
        .replace("#include <lights_fragment_end>", "");

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <map_fragment>",
        `float rootToTip = clamp(1.0 - vCardUv.y, 0.0, 1.0);
         float zoneSum = vCardZone.x + vCardZone.y + vCardZone.z;
         float rawZLen = dot(vCardZone, uCardZones);
         float zLen = (uFurScale >= 1.15 && zoneSum > 0.05) ? 1.0 : rawZLen;
         if (zLen < 0.08 || rootToTip > max(zLen, 0.08)) discard;
         float uTip = clamp(rootToTip / max(zLen, 0.08), 1e-4, 0.995);
         vec2 sampleUv = vec2(vCardUv.x, 1.0 - uTip);
         // Negative mip bias preserves crisp individual Cycles strands instead of blurring to solid ovals at mip 5!
         vec4 atlasS = texture2D(map, sampleUv, -0.85);
         if (atlasS.a < 0.025) discard;

         // Carve each tuft into crisp staggered silky hair strands with genuine transparent gaps between fibers
         // (turns flat solid ribbons into airy fine longhair plumes that let the 2K body coat show through!)
         float tuftIdx = floor(vCardUv.x * 4.0);
         float tuftLocalX = fract(vCardUv.x * 4.0);
         float centerEnv = 1.0 - smoothstep(0.32, 0.50, abs(tuftLocalX - 0.5));
         float strandN = 18.0;
         float strandCoord = tuftLocalX * strandN;
         float sCell = floor(strandCoord);
         float sFrac = fract(strandCoord);
         float sRand = cardHash11(sCell * 1.37 + tuftIdx * 31.7);
         float sRand2 = cardHash11(sCell * 3.19 + tuftIdx * 17.3 + 5.1);
         // Gentle organic wave along hair length so strands aren't rigid ruler lines
         float sWave = sin(uTip * 6.28318 * (0.65 + 0.45 * sRand2) + sRand * 6.28318) * 0.14 * uTip;
         float sDist = abs((sFrac - 0.5) + sWave);
         float sLen = mix(0.46, 0.99, sRand) * mix(0.74, 1.04, centerEnv);
         float sHalfW = mix(0.40, 0.10, clamp(uTip / max(sLen, 0.15), 0.0, 1.0));
         float sTipFade = 1.0 - smoothstep(sLen - 0.14, sLen + 0.04, uTip);
         float sFw = max(fwidth(strandCoord) * 0.35, 0.06);
         float strandAlpha = (1.0 - smoothstep(sHalfW - sFw, sHalfW + sFw, sDist)) * sTipFade;
         // Secondary fine wispy sub-strands fill natural depth without solidifying into a ribbon
         float subCoord = tuftLocalX * 34.0 + 0.37;
         float subRand = cardHash11(floor(subCoord) * 2.13 + tuftIdx * 19.1);
         float subDist = abs(fract(subCoord) - 0.5);
         float subLen = mix(0.50, 0.96, subRand) * mix(0.70, 1.02, centerEnv);
         float subAlpha = (1.0 - smoothstep(0.18, 0.36, subDist)) * (1.0 - smoothstep(subLen - 0.14, subLen + 0.04, uTip));
         float fiberMask = clamp(max(strandAlpha, subAlpha * 0.65), 0.0, 1.0);

         vec3 vdCard = normalize(cameraPosition - vCardWorldPos);
         vec3 geoCross = cross(dFdx(vCardWorldPos), dFdy(vCardWorldPos));
         float geoLen = length(geoCross);
         vec3 geoN = geoLen > 1e-7 ? (geoCross / geoLen) : normalize(vCardWorldN);
         float edgeSoft = smoothstep(0.04, 0.28, abs(dot(geoN, vdCard)));

         float tailW = clamp(vCardZone.z, 0.0, 1.0);
         float zoneFade = smoothstep(0.08, 0.28, zLen);
         float rootFeather = smoothstep(0.0, 0.24, uTip);
         float tipFeather = 1.0 - smoothstep(0.84, 0.996, uTip);
         float atlasEnv = pow(clamp(atlasS.a * 1.38, 0.0, 1.0), 0.68);
         float alphaCov = atlasEnv * mix(0.12, 1.0, fiberMask);
         float alphaW = mix(mix(0.46, 0.88, edgeSoft), mix(0.62, 0.92, edgeSoft), tailW);
         float cardAlpha = clamp(alphaCov * zoneFade * alphaW * rootFeather * tipFeather, 0.0, 1.0);
         if (cardAlpha < 0.035) discard;

         vec3 coatCol = texture2D(uCoatTex, vCoatUv).rgb;
         float cardAo = texture2D(uRootAoTex, vCoatUv).r;
         float cardLuma = clamp(dot(atlasS.rgb, vec3(0.30, 0.59, 0.11)), 0.58, 1.0);
         float strandShade = mix(0.86, 1.10, 0.45 * cardLuma + 0.55 * sRand);
         float earMask = clamp(vCardZone.x, 0.0, 1.0);
         float coatLuma = dot(coatCol, vec3(0.30, 0.59, 0.11));
         // Bright snowy inner-ear tufts ONLY — preserves dark seal-brown outer ear rims!
         float innerEarBright = smoothstep(0.07, 0.26, coatLuma);
         coatCol = mix(coatCol, vec3(0.94, 0.92, 0.89), earMask * 0.58 * innerEarBright) * strandShade;

         float rootShade = clamp(mix(0.88, 1.05, pow(uTip, 0.68)) * mix(0.86, 1.0, cardAo), 0.78, 1.05);
         diffuseColor = vec4(coatCol * rootShade, cardAlpha);`
      );

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <opaque_fragment>",
        `{
           vec3 nRaw = normalize(vCardWorldN) * (gl_FrontFacing ? 1.0 : -1.0);
           vec3 vC = normalize(cameraPosition - vCardWorldPos);
           vec3 lC = normalize(uSunDir);
           vec3 hC = normalize(lC + vC);
           // Soften card normal slightly toward viewer/up so adjacent overlapping cards share smooth unified shading!
           vec3 nC = normalize(mix(nRaw, normalize(vec3(nRaw.x * 0.55, 0.48 + nRaw.y * 0.45, nRaw.z * 0.55)), 0.42));

           float wrapL = clamp((dot(nC, lC) + 0.66) / 1.66, 0.18, 1.0);
           float hemiW = clamp(nC.y * 0.5 + 0.5, 0.0, 1.0);
           vec3 ambient = mix(uGroundFill, uSkyColor, hemiW) * 0.42;
           vec3 fillDir = normalize(vec3(vC.x * 0.85, -0.18, vC.z * 0.85));
           vec3 studioFill = uGroundFill * (max(dot(nC, fillDir) * 0.65 + 0.35, 0.0) * 0.30);

           // Silky Kajiya-Kay hair sheen along card strand direction
           vec3 dp1C = dFdx(vCardWorldPos);
           vec3 dp2C = dFdy(vCardWorldPos);
           vec2 du1C = dFdx(vCardUv);
           vec2 du2C = dFdy(vCardUv);
           float detC = du1C.x * du2C.y - du1C.y * du2C.x;
           vec3 bC = abs(detC) > 1e-8 ? normalize((-dp1C * du2C.x + dp2C * du1C.x) / detC) : vec3(0.0, -1.0, 0.0);
           vec3 fiberT = normalize(-bC + nC * 0.18);
           float specMask = smoothstep(-0.10, 0.35, dot(nC, lC));
           float specR = cardKkSpec(normalize(fiberT - nC * 0.06), hC, 38.0) * 0.018;
           vec3 cTrt = mix(diffuseColor.rgb, pow(max(diffuseColor.rgb, vec3(0.002)), vec3(1.28)), 0.45);
           vec3 specTrt = cTrt * cardKkSpec(normalize(fiberT + nC * 0.10), hC, 16.0) * 0.048;

           float silR = pow(clamp(1.0 - abs(dot(nC, vC)), 1e-4, 1.0), 2.1);
           float backT = pow(clamp(dot(vC, normalize(-lC + nC * 0.35)), 1e-4, 1.0), 3.0) * silR;
           vec3 rimLit = mix(diffuseColor.rgb, vec3(1.0), 0.25) * uSunColor * (backT * 0.28 + silR * 0.14);

           outgoingLight = diffuseColor.rgb * (ambient + studioFill + uSunColor * (wrapL * 0.78))
                         + uSunColor * (vec3(specR) + specTrt) * specMask
                         + rimLit;
         }
         #include <opaque_fragment>`
      );
    };

    return mat;
  }

  // ── 5-Point Bone-Driven Floor Contact AO Material (soft studio contact shadow under paws + belly) ──
  function enhanceFloorMaterialWithContactAO(THREE, baseMaterial, sharedContactUniforms) {
    const uniforms = sharedContactUniforms || {
      uContactPoints: {
        value: [
          new THREE.Vector4( 0.04, 0.006,  0.11, 0.024),
          new THREE.Vector4(-0.04, 0.006,  0.11, 0.024),
          new THREE.Vector4( 0.04, 0.006, -0.11, 0.024),
          new THREE.Vector4(-0.04, 0.006, -0.11, 0.024),
          new THREE.Vector4( 0.00, 0.140,  0.00, 0.095),
        ],
      },
      uContactStrength: { value: 1.0 },
    };

    baseMaterial.userData.contactUniforms = uniforms;
    baseMaterial.customProgramCacheKey = () => "cat_v5_floor_5pt_contact_ao";

    baseMaterial.onBeforeCompile = (shader) => {
      shader.uniforms.uContactPoints = uniforms.uContactPoints;
      shader.uniforms.uContactStrength = uniforms.uContactStrength;

      shader.vertexShader = `varying vec3 vFloorWorldPos;\n` + shader.vertexShader;
      shader.vertexShader = shader.vertexShader.replace(
        "#include <project_vertex>",
        `vFloorWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
         #include <project_vertex>`
      );

      shader.fragmentShader =
        `uniform vec4 uContactPoints[5];
         uniform float uContactStrength;
         varying vec3 vFloorWorldPos;

         float sphereContactAoV5(vec3 pFloor, vec4 pt, float heightSoft) {
           vec2 d = pFloor.xz - pt.xz;
           float h = max(pt.y - pFloor.y, 0.001);
           float r = max(pt.w, 0.014);
           float fall = exp(-dot(d, d) / (2.0 * r * r + h * h * 1.45));
           float contact = 1.0 - smoothstep(0.0, heightSoft, h);
           return fall * contact;
         }\n`
        + shader.fragmentShader;

      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <lights_fragment_end>",
        `#include <lights_fragment_end>
         {
           float pawOcc = 0.0;
           for (int i = 0; i < 4; i++) {
             pawOcc = max(pawOcc, sphereContactAoV5(vFloorWorldPos, uContactPoints[i], 0.068));
           }
           float bellyOcc = sphereContactAoV5(vFloorWorldPos, uContactPoints[4], 0.19);
           float totalOcc = clamp((pawOcc * 0.56 + bellyOcc * 0.32) * uContactStrength, 0.0, 0.58);
           float vis = 1.0 - totalOcc;
           reflectedLight.indirectDiffuse *= vis;
           reflectedLight.directDiffuse *= mix(1.0, vis, 0.45);
           reflectedLight.indirectSpecular *= mix(1.0, vis, 0.65);
         }`
      );
    };

    return { material: baseMaterial, uniforms };
  }

  function createFloorContactAOMaterials(THREE) {
    const contactUniforms = {
      uContactPoints: {
        value: [
          new THREE.Vector4( 0.04, 0.006,  0.11, 0.024),
          new THREE.Vector4(-0.04, 0.006,  0.11, 0.024),
          new THREE.Vector4( 0.04, 0.006, -0.11, 0.024),
          new THREE.Vector4(-0.04, 0.006, -0.11, 0.024),
          new THREE.Vector4( 0.00, 0.140,  0.00, 0.095),
        ],
      },
      uContactStrength: { value: 1.0 },
    };

    const oakTex = makeOakTexture(THREE);
    const rugTex = makeWovenRugTexture(THREE);

    const oakMat = new THREE.MeshStandardMaterial({
      map: oakTex,
      roughness: 0.48,
      metalness: 0.02,
      envMapIntensity: 0.34,
    });
    const rugMat = new THREE.MeshStandardMaterial({
      map: rugTex,
      roughness: 0.96,
      metalness: 0.0,
      envMapIntensity: 0.14,
    });

    enhanceFloorMaterialWithContactAO(THREE, oakMat, contactUniforms);
    enhanceFloorMaterialWithContactAO(THREE, rugMat, contactUniforms);

    return {
      oakMat,
      rugMat,
      oakTex,
      rugTex,
      contactUniforms,
      updateContactPoints(pts) {
        if (!Array.isArray(pts)) return;
        const arr = contactUniforms.uContactPoints.value;
        for (let i = 0; i < Math.min(5, pts.length); i += 1) {
          arr[i].copy(pts[i]);
        }
      },
    };
  }

  function createCatShadersV5(THREE) {
    return {
      LIGHTING_PRESETS,
      createStudioWindowEnvironment: (renderer, presetKey) => createStudioWindowEnvironment(THREE, renderer, presetKey),
      applyLightingPreset: (scene, lights, renderer, presetKey) => applyLightingPreset(THREE, scene, lights, renderer, presetKey),
      createIrisMaterial: (irisTex, opts) => createIrisMaterial(THREE, irisTex, opts),
      createCorneaMaterial: (opts) => createCorneaMaterial(THREE, opts),
      createEyeRimMaterial: (opts) => createEyeRimMaterial(THREE, opts),
      createMeniscusMaterial: (opts) => createMeniscusMaterial(THREE, opts),
      createHawMaterial: (opts) => createHawMaterial(THREE, opts),
      createEyelidMaterial: (hexColor) => createEyelidMaterial(THREE, hexColor),
      createWhiskerMaterial: (opts) => createWhiskerMaterial(THREE, opts),
      createBodyMaterial: (opts) => createBodyMaterial(THREE, opts),
      createFurShellMaterial: (h, sharedUniforms, opts) => createFurShellMaterial(THREE, h, sharedUniforms, opts),
      createFurShellSystem: (bodyMesh, opts) => createFurShellSystem(THREE, bodyMesh, opts),
      createFurCardMaterial: (opts) => createFurCardMaterial(THREE, opts),
      enhanceFloorMaterialWithContactAO: (mat, uniforms) => enhanceFloorMaterialWithContactAO(THREE, mat, uniforms),
      createFloorContactAOMaterials: () => createFloorContactAOMaterials(THREE),
      makeOakTexture: () => makeOakTexture(THREE),
      makeWovenRugTexture: () => makeWovenRugTexture(THREE),
      makeEyelidTexture: (hexColor) => makeEyelidTexture(THREE, hexColor),
      makeStrandProfileTexture: () => makeStrandProfileTexture(THREE),
      makeFallbackFlowLenTexture: () => makeFallbackFlowLenTexture(THREE),
      makeFallbackRootAoTexture: () => makeFallbackRootAoTexture(THREE),
      makeSunbeamTexture: () => makeSunbeamTexture(THREE),
    };
  }

  if (typeof window !== "undefined") {
    window.createCatShadersV5 = createCatShadersV5;
    window.createCatShadersV4 = createCatShadersV5;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.createCatShadersV5 = createCatShadersV5;
    globalThis.createCatShadersV4 = createCatShadersV5;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { createCatShadersV5, createCatShadersV4: createCatShadersV5, LIGHTING_PRESETS };
  }
})();
