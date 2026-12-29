(() => {
  const ROOM_STATIONS = {
    food: { x: 0.30, y: 0.87, rx: 0.058, ry: 0.048 },
    waterSeparated: { x: 0.67, y: 0.86, rx: 0.056, ry: 0.048 },
    waterNear: { x: 0.38, y: 0.88, rx: 0.046, ry: 0.042 },
    lamp: { x: 0.43, y: 0.36, rx: 0.052, ry: 0.082 },
    tray: { x: 0.90, y: 0.54, rx: 0.058, ry: 0.068 },
  };

  const ZONE_IDS = {
    None: 0,
    Chin: 1,
    Cheek: 2,
    Forehead: 3,
    Back: 4,
    TailBase: 5,
    Belly: 6,
    Paws: 7,
  };

  function clamp(v, lo, hi) {
    if (!Number.isFinite(v)) return lo;
    return v < lo ? lo : v > hi ? hi : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothstep(edge0, edge1, x) {
    const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
    return t * t * (3 - 2 * t);
  }

  function hash01(n) {
    const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return s - Math.floor(s);
  }

  function mixRgb(a, b, t) {
    const k = clamp(t, 0, 1);
    return [
      Math.round(lerp(a[0], b[0], k)),
      Math.round(lerp(a[1], b[1], k)),
      Math.round(lerp(a[2], b[2], k)),
    ];
  }

  function scaleRgb(rgb, factor) {
    return [
      clamp(Math.round(rgb[0] * factor), 0, 255),
      clamp(Math.round(rgb[1] * factor), 0, 255),
      clamp(Math.round(rgb[2] * factor), 0, 255),
    ];
  }

  function tintRgb(rgb, tint, amount) {
    const k = clamp(amount, 0, 1);
    return [
      clamp(Math.round(lerp(rgb[0], (rgb[0] * tint[0]) / 255, k)), 0, 255),
      clamp(Math.round(lerp(rgb[1], (rgb[1] * tint[1]) / 255, k)), 0, 255),
      clamp(Math.round(lerp(rgb[2], (rgb[2] * tint[2]) / 255, k)), 0, 255),
    ];
  }

  function rgbaStr(rgb, a = 1) {
    return `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${clamp(a, 0, 1).toFixed(3)})`;
  }

  function rgbStr(rgb) {
    return `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`;
  }

  function normalizeRgb(arr, fallback) {
    if (!Array.isArray(arr) || arr.length < 3) return fallback;
    return [
      clamp(Math.round(Number(arr[0])), 0, 255),
      clamp(Math.round(Number(arr[1])), 0, 255),
      clamp(Math.round(Number(arr[2])), 0, 255),
    ];
  }

  function normalizeMorph01(v, fallback) {
    if (!Number.isFinite(v)) return fallback;
    if (v < 0) return clamp((v + 1) * 0.5, 0, 1);
    if (v > 1) return clamp((v - 0.5) / 0.9, 0, 1);
    return clamp(v, 0, 1);
  }

  function normalizeScale(v, fallback, lo, hi) {
    if (!Number.isFinite(v)) return fallback;
    if (v < 0) return clamp(1 + v * 0.25, lo, hi);
    if (v < 0.65) return clamp(lo + (v / 0.65) * (1.02 - lo), lo, hi);
    return clamp(v, lo, hi);
  }

  function parseEarAngleRad(v) {
    if (!Number.isFinite(v)) return 0;
    if (Math.abs(v) > 2.6) return clamp((v * Math.PI) / 180, -1.1, 1.1);
    return clamp(v * 0.52, -0.95, 0.95);
  }

  function pointInEllipse(px, py, e) {
    if (!e || e.rx <= 0 || e.ry <= 0) return false;
    const dx = px - e.x;
    const dy = py - e.y;
    const rot = e.rot || 0;
    const c = Math.cos(-rot);
    const s = Math.sin(-rot);
    const lx = dx * c - dy * s;
    const ly = dx * s + dy * c;
    const nx = lx / e.rx;
    const ny = ly / e.ry;
    return nx * nx + ny * ny <= 1;
  }

  class CatRenderer {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d", { alpha: false });
      this.width = 960;
      this.height = 540;
      this.dpr = 1;
      this._lastNowMs = 0;
      this._walkPhase = 0;
      this._facingSmooth = 1;
      this._toyTrail = { x: 0.5, y: 0.5, vx: 0, vy: 0, ready: false };
      this._hitRig = null;
      this._lastSnapshot = null;
      this._grainPattern = this._createGrainPattern();
      this._woodPattern = this._createWoodPattern();
      this._dustMotes = this._createDustMotes(30);
      this._stars = this._createStars(34);
      this._kibbleSeeds = this._createKibbleSeeds(28);
      this.resize();
    }

    _createGrainPattern() {
      const c = document.createElement("canvas");
      c.width = 96;
      c.height = 96;
      const g = c.getContext("2d");
      for (let i = 0; i < 420; i += 1) {
        const x = hash01(i * 3.17) * 96;
        const y = hash01(i * 5.91 + 19) * 96;
        const light = hash01(i * 7.3 + 41) > 0.5;
        const r = 0.6 + hash01(i * 11.1) * 1.1;
        g.fillStyle = light ? "rgba(255,248,236,0.065)" : "rgba(28,18,12,0.065)";
        g.beginPath();
        g.arc(x, y, r, 0, Math.PI * 2);
        g.fill();
      }
      return this.ctx.createPattern(c, "repeat");
    }

    _createWoodPattern() {
      const c = document.createElement("canvas");
      c.width = 192;
      c.height = 96;
      const g = c.getContext("2d");
      for (let i = 0; i < 48; i += 1) {
        const y = hash01(i * 9.7 + 3) * 96;
        const h = 0.8 + hash01(i * 4.3 + 11) * 1.8;
        const dark = hash01(i * 2.1 + 7) > 0.45;
        g.fillStyle = dark ? "rgba(58,34,18,0.075)" : "rgba(255,224,184,0.055)";
        g.fillRect(0, y, 192, h);
      }
      return this.ctx.createPattern(c, "repeat");
    }

    _createDustMotes(count) {
      const list = [];
      for (let i = 0; i < count; i += 1) {
        list.push({
          u: hash01(i * 13.7 + 1),
          v: hash01(i * 29.3 + 5),
          r: 0.9 + hash01(i * 41.1 + 9) * 1.8,
          speed: 0.14 + hash01(i * 17.9 + 13) * 0.28,
          phase: hash01(i * 53.3 + 17) * Math.PI * 2,
        });
      }
      return list;
    }

    _createStars(count) {
      const list = [];
      for (let i = 0; i < count; i += 1) {
        list.push({
          u: 0.04 + hash01(i * 19.3 + 2) * 0.92,
          v: 0.05 + hash01(i * 31.7 + 6) * 0.68,
          r: 0.65 + hash01(i * 47.1 + 11) * 1.25,
          phase: hash01(i * 23.9 + 3) * Math.PI * 2,
        });
      }
      return list;
    }

    _createKibbleSeeds(count) {
      const list = [];
      for (let i = 0; i < count; i += 1) {
        const angle = hash01(i * 11.7 + 3) * Math.PI * 2;
        const dist = Math.sqrt(hash01(i * 23.1 + 9));
        list.push({
          ox: Math.cos(angle) * dist,
          oy: Math.sin(angle) * dist * 0.56,
          size: 0.78 + hash01(i * 37.9 + 15) * 0.42,
          rot: hash01(i * 17.3 + 21) * Math.PI,
          tone: hash01(i * 5.9 + 29),
        });
      }
      return list;
    }

    resize() {
      const rect = this.canvas.getBoundingClientRect();
      const cssW = Math.max(240, Math.round(rect.width || this.canvas.clientWidth || 960));
      const cssH = Math.max(180, Math.round(rect.height || this.canvas.clientHeight || 540));
      const dpr = Math.min(window.devicePixelRatio || 1, 2.0);
      this.width = cssW;
      this.height = cssH;
      this.dpr = dpr;
      const targetW = Math.round(cssW * dpr);
      const targetH = Math.round(cssH * dpr);
      if (this.canvas.width !== targetW || this.canvas.height !== targetH) {
        this.canvas.width = targetW;
        this.canvas.height = targetH;
      }
    }

    _stageScale() {
      return clamp(Math.min(this.width / 1120, this.height / 640), 0.38, 1.55);
    }

    _computeLighting(time) {
      const elev = Number.isFinite(time.sun_elevation_deg) ? time.sun_elevation_deg : 25;
      const lux = clamp(Number.isFinite(time.ambient_lux) ? time.ambient_lux : 0.7, 0, 1.5);
      const warmth = clamp(Number.isFinite(time.sunbeam_warmth) ? time.sunbeam_warmth : 0.5, 0, 1);
      const hour = Number.isFinite(time.local_hour) ? time.local_hour : 13;
      const lampOn = Boolean(time.lamp_on);

      const dayFactor = smoothstep(-6, 20, elev);
      const nightFactor = 1 - smoothstep(-10, 4, elev);
      const goldenPeak = Math.exp(-Math.pow((elev - 7) / 11.5, 2)) * smoothstep(-9, 1, elev);
      const lampGlow = lampOn ? clamp(0.42 + nightFactor * 0.58 + goldenPeak * 0.22, 0.42, 1.0) : 0;

      const skyTopDay = [96, 152, 206];
      const skyTopGold = [74, 86, 134];
      const skyTopNight = [11, 17, 38];
      let skyTop = mixRgb(skyTopNight, skyTopDay, dayFactor);
      skyTop = mixRgb(skyTop, skyTopGold, goldenPeak * 0.8);

      const skyMidDay = [174, 210, 234];
      const skyMidGold = [228, 150, 102];
      const skyMidNight = [22, 31, 60];
      let skyMid = mixRgb(skyMidNight, skyMidDay, dayFactor);
      skyMid = mixRgb(skyMid, skyMidGold, goldenPeak * 0.88);

      const skyHorizDay = [242, 234, 215];
      const skyHorizGold = [249, 190, 122];
      const skyHorizNight = [32, 42, 74];
      let skyHoriz = mixRgb(skyHorizNight, skyHorizDay, dayFactor);
      skyHoriz = mixRgb(skyHoriz, skyHorizGold, goldenPeak * 0.92);

      const wallDayTop = [231, 219, 201];
      const wallGoldTop = [222, 187, 150];
      const wallNightTop = [44, 49, 64];
      let wallTop = mixRgb(wallNightTop, wallDayTop, clamp(dayFactor * 0.8 + lux * 0.3, 0, 1));
      wallTop = mixRgb(wallTop, wallGoldTop, goldenPeak * 0.65);
      if (lampOn) wallTop = mixRgb(wallTop, [132, 97, 66], nightFactor * 0.35);

      const wallDayBot = [212, 197, 176];
      const wallGoldBot = [204, 165, 128];
      const wallNightBot = [34, 38, 52];
      let wallBot = mixRgb(wallNightBot, wallDayBot, clamp(dayFactor * 0.8 + lux * 0.3, 0, 1));
      wallBot = mixRgb(wallBot, wallGoldBot, goldenPeak * 0.62);
      if (lampOn) wallBot = mixRgb(wallBot, [118, 84, 54], nightFactor * 0.42);

      const floorDay = [174, 129, 86];
      const floorGold = [168, 111, 68];
      const floorNight = [42, 34, 30];
      let floorBase = mixRgb(floorNight, floorDay, clamp(dayFactor * 0.78 + lux * 0.32, 0, 1));
      floorBase = mixRgb(floorBase, floorGold, goldenPeak * 0.58);
      if (lampOn) floorBase = mixRgb(floorBase, [120, 82, 50], nightFactor * 0.46);

      const sunbeamRgb = mixRgb([255, 245, 214], [255, 198, 118], clamp(goldenPeak * 0.95 + (1 - dayFactor) * 0.3, 0, 1));
      const catAmbient = mixRgb(
        lampOn ? [184, 152, 122] : [132, 146, 176],
        [255, 250, 242],
        clamp(dayFactor * 0.72 + lux * 0.36, 0, 1)
      );
      const rimColor = warmth > 0.14
        ? mixRgb([255, 244, 214], [255, 198, 120], goldenPeak)
        : lampOn
          ? [255, 196, 122]
          : [152, 178, 224];
      const rimStrength = clamp(
        warmth * 0.82 + lampGlow * 0.55 + nightFactor * (lampOn ? 0.1 : 0.24),
        0.12,
        1.0
      );

      return {
        hour,
        elev,
        lux,
        warmth,
        lampOn,
        dayFactor,
        nightFactor,
        goldenPeak,
        lampGlow,
        skyTop,
        skyMid,
        skyHoriz,
        wallTop,
        wallBot,
        floorBase,
        sunbeamRgb,
        catAmbient,
        rimColor,
        rimStrength,
        brightness: clamp(0.32 + dayFactor * 0.52 + lux * 0.22 + lampGlow * 0.24, 0.28, 1.08),
      };
    }

    render(snapshot, nowMs) {
      if (!snapshot || !snapshot.time || !snapshot.breed || !snapshot.cat || !snapshot.room) {
        return;
      }
      this._lastSnapshot = snapshot;
      const tMs = Number.isFinite(nowMs) ? nowMs : performance.now();
      const dt = this._lastNowMs > 0 ? clamp((tMs - this._lastNowMs) / 1000, 0, 0.12) : 0.016;
      this._lastNowMs = tMs;

      const speed = Math.hypot(snapshot.cat.vx || 0, snapshot.cat.vy || 0);
      if (speed > 0.004) {
        this._walkPhase = (this._walkPhase + dt * (4.6 + speed * 26)) % (Math.PI * 2);
      }
      const targetFacing = snapshot.cat.facing_right ? 1 : -1;
      this._facingSmooth += (targetFacing - this._facingSmooth) * clamp(dt * 12, 0.15, 1);
      if (Math.abs(this._facingSmooth) < 0.08) {
        this._facingSmooth = targetFacing * 0.08;
      }

      if (snapshot.room.toy_active) {
        const tx = clamp(snapshot.room.toy_x, 0.02, 0.98);
        const ty = clamp(snapshot.room.toy_y, 0.02, 0.98);
        if (!this._toyTrail.ready) {
          this._toyTrail = { x: tx, y: ty, vx: 0, vy: 0, ready: true };
        } else {
          const prevX = this._toyTrail.x;
          const prevY = this._toyTrail.y;
          this._toyTrail.x = lerp(prevX, tx, clamp(dt * 14, 0.2, 1));
          this._toyTrail.y = lerp(prevY, ty, clamp(dt * 14, 0.2, 1));
          this._toyTrail.vx = (this._toyTrail.x - prevX) / Math.max(dt, 0.008);
          this._toyTrail.vy = (this._toyTrail.y - prevY) / Math.max(dt, 0.008);
        }
      } else {
        this._toyTrail.ready = false;
      }

      const ctx = this.ctx;
      const w = this.width;
      const h = this.height;
      const s = this._stageScale();
      const lighting = this._computeLighting(snapshot.time);

      ctx.save();
      ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);

      this._drawWallAndWindow(ctx, w, h, s, lighting, tMs);
      this._drawFloorAndRug(ctx, w, h, s, lighting);
      this._drawFloorSunbeam(ctx, w, h, snapshot.time, lighting);
      this._drawSideTableAndLamp(ctx, w, h, s, lighting);
      this._drawTidyCornerAndPalm(ctx, w, h, s, snapshot.room, lighting, tMs);
      this._drawScratchPost(ctx, w, h, s, snapshot.cat, lighting, tMs);
      this._drawArmchair(ctx, w, h, s, lighting);
      this._drawCardboardBoxBack(ctx, w, h, s, lighting);

      const catInFrontOfBowls = snapshot.cat.y > 0.875;
      if (!catInFrontOfBowls) {
        this._drawFoodStation(ctx, w, h, s, snapshot.room, lighting, tMs);
        this._drawWaterStation(ctx, w, h, s, snapshot.room, snapshot.cat, lighting, tMs);
      }

      const rig = this._computePoseRig(snapshot, w, h, s, tMs);
      this._hitRig = rig;
      this._drawCat(ctx, rig, snapshot, lighting, tMs);

      const catInsideBox =
        snapshot.cat.anchor === "CardboardBox" &&
        Math.hypot(snapshot.cat.x - 0.84, snapshot.cat.y - 0.70) < 0.09;
      this._drawCardboardBoxFront(ctx, w, h, s, lighting, catInsideBox);

      if (catInFrontOfBowls) {
        this._drawFoodStation(ctx, w, h, s, snapshot.room, lighting, tMs);
        this._drawWaterStation(ctx, w, h, s, snapshot.room, snapshot.cat, lighting, tMs);
      }

      this._drawSunbeamShaftsAndMotes(ctx, w, h, snapshot.time, lighting, tMs);
      this._drawAtmosphereOverlay(ctx, w, h, lighting);

      if (snapshot.room.toy_active) {
        this._drawFeatherWand(ctx, w, h, s, snapshot.room, lighting, tMs);
      }

      ctx.restore();
    }

    _drawWallAndWindow(ctx, w, h, s, L, nowMs) {
      const horizonY = h * 0.52;

      const wallGrad = ctx.createLinearGradient(0, 0, w * 0.85, horizonY);
      wallGrad.addColorStop(0, rgbStr(L.wallTop));
      wallGrad.addColorStop(0.65, rgbStr(mixRgb(L.wallTop, L.wallBot, 0.55)));
      wallGrad.addColorStop(1, rgbStr(L.wallBot));
      ctx.fillStyle = wallGrad;
      ctx.fillRect(0, 0, w, horizonY + 2);

      if (L.lampOn) {
        const lx = w * 0.43;
        const ly = h * 0.36;
        const wallLampGrad = ctx.createRadialGradient(lx, ly, 6 * s, lx, ly, w * 0.36);
        wallLampGrad.addColorStop(0, rgbaStr([255, 206, 134], 0.46 * L.lampGlow));
        wallLampGrad.addColorStop(0.45, rgbaStr([255, 174, 92], 0.22 * L.lampGlow));
        wallLampGrad.addColorStop(1, "rgba(255,168,88,0)");
        ctx.fillStyle = wallLampGrad;
        ctx.fillRect(0, 0, w, horizonY + 2);
      }

      if (this._grainPattern) {
        ctx.save();
        ctx.globalAlpha = 0.55;
        ctx.fillStyle = this._grainPattern;
        ctx.fillRect(0, 0, w, horizonY);
        ctx.restore();
      }

      const cornerAO = ctx.createLinearGradient(0, 0, w, 0);
      cornerAO.addColorStop(0, "rgba(24,18,14,0.16)");
      cornerAO.addColorStop(0.08, "rgba(24,18,14,0)");
      cornerAO.addColorStop(0.92, "rgba(24,18,14,0)");
      cornerAO.addColorStop(1, "rgba(24,18,14,0.22)");
      ctx.fillStyle = cornerAO;
      ctx.fillRect(0, 0, w, horizonY);

      this._drawWindow(ctx, w, h, s, L, nowMs);
      this._drawWallShelfAndArt(ctx, w, h, s, L);

      const baseTop = h * 0.502;
      const baseH = h * 0.026;
      const baseCol = mixRgb([46, 44, 52], [234, 224, 208], L.brightness * 0.85);
      ctx.fillStyle = rgbStr(baseCol);
      ctx.fillRect(0, baseTop, w, baseH);
      ctx.fillStyle = rgbaStr([255, 248, 236], 0.28 * L.brightness);
      ctx.fillRect(0, baseTop, w, Math.max(1.5, 2 * s));
      ctx.fillStyle = "rgba(24,15,10,0.28)";
      ctx.fillRect(0, baseTop + baseH - 1.5, w, 2.5);
    }

    _drawWindow(ctx, w, h, s, L, nowMs) {
      const wx = w * 0.085;
      const wy = h * 0.045;
      const ww = w * 0.25;
      const wh = h * 0.35;

      ctx.save();
      ctx.fillStyle = "rgba(18,12,8,0.18)";
      ctx.fillRect(wx - 7 * s, wy - 5 * s, ww + 16 * s, wh + 18 * s);

      ctx.save();
      ctx.beginPath();
      ctx.rect(wx, wy, ww, wh);
      ctx.clip();

      const skyGrad = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      skyGrad.addColorStop(0, rgbStr(L.skyTop));
      skyGrad.addColorStop(0.58, rgbStr(L.skyMid));
      skyGrad.addColorStop(1, rgbStr(L.skyHoriz));
      ctx.fillStyle = skyGrad;
      ctx.fillRect(wx, wy, ww, wh);

      if (L.nightFactor > 0.12) {
        const starAlpha = L.nightFactor * 0.88;
        for (let i = 0; i < this._stars.length; i += 1) {
          const st = this._stars[i];
          const twinkle = 0.58 + 0.42 * Math.sin(nowMs * 0.0018 + st.phase);
          ctx.fillStyle = rgbaStr([244, 246, 255], starAlpha * twinkle);
          ctx.beginPath();
          ctx.arc(wx + st.u * ww, wy + st.v * wh, st.r * s, 0, Math.PI * 2);
          ctx.fill();
        }
        const moonT = ((L.hour + 6) % 24) / 24;
        const mx = wx + ww * (0.24 + moonT * 0.52);
        const my = wy + wh * (0.22 + Math.sin(moonT * Math.PI) * 0.08);
        const mr = 13 * s;
        const moonHalo = ctx.createRadialGradient(mx, my, mr * 0.4, mx, my, mr * 3.4);
        moonHalo.addColorStop(0, rgbaStr([224, 234, 255], 0.36 * L.nightFactor));
        moonHalo.addColorStop(1, "rgba(210,225,255,0)");
        ctx.fillStyle = moonHalo;
        ctx.beginPath();
        ctx.arc(mx, my, mr * 3.4, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = rgbaStr([244, 242, 224], 0.94 * L.nightFactor);
        ctx.beginPath();
        ctx.arc(mx, my, mr, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = rgbStr(mixRgb(L.skyTop, L.skyMid, 0.38));
        ctx.beginPath();
        ctx.arc(mx + mr * 0.42, my - mr * 0.16, mr * 0.88, 0, Math.PI * 2);
        ctx.fill();
      }

      if (L.elev > -5) {
        const sunVis = smoothstep(-5, 6, L.elev);
        const sunU = clamp(0.18 + ((L.hour - 6) / 14) * 0.68, 0.12, 0.88);
        const sunV = clamp(0.84 - (L.elev / 70) * 0.72, 0.14, 0.88);
        const sx = wx + sunU * ww;
        const sy = wy + sunV * wh;
        const sr = 28 * s;
        const sunGlow = ctx.createRadialGradient(sx, sy, 2, sx, sy, sr * 2.8);
        sunGlow.addColorStop(0, rgbaStr([255, 248, 224], 0.62 * sunVis));
        sunGlow.addColorStop(0.35, rgbaStr(L.sunbeamRgb, 0.28 * sunVis));
        sunGlow.addColorStop(1, "rgba(255,220,160,0)");
        ctx.fillStyle = sunGlow;
        ctx.beginPath();
        ctx.arc(sx, sy, sr * 2.8, 0, Math.PI * 2);
        ctx.fill();
      }

      const cloudAlpha = clamp(0.24 + L.dayFactor * 0.56 + L.goldenPeak * 0.24, 0.14, 0.85);
      const cloudCol = mixRgb(
        mixRgb([52, 62, 92], [250, 246, 240], L.dayFactor),
        [252, 200, 152],
        L.goldenPeak * 0.82
      );
      for (let i = 0; i < 3; i += 1) {
        const drift = ((nowMs * (0.0000045 + i * 0.0000018) + i * 0.37) % 1.35) - 0.18;
        const cx = wx + drift * ww;
        const cy = wy + (0.24 + i * 0.19) * wh;
        const cw = (52 + i * 18) * s;
        const ch = (15 + i * 5) * s;
        const alpha = cloudAlpha * (0.72 - i * 0.12);
        const puffs = [
          [0, 0, cw * 0.56, ch * 0.72],
          [-cw * 0.28, ch * 0.12, cw * 0.38, ch * 0.55],
          [cw * 0.28, ch * 0.1, cw * 0.4, ch * 0.55],
        ];
        for (let p = 0; p < puffs.length; p += 1) {
          const [ox, oy, prx, pry] = puffs[p];
          const cg = ctx.createRadialGradient(cx + ox, cy + oy - pry * 0.15, prx * 0.1, cx + ox, cy + oy, prx);
          cg.addColorStop(0, rgbaStr(cloudCol, alpha));
          cg.addColorStop(0.65, rgbaStr(cloudCol, alpha * 0.55));
          cg.addColorStop(1, rgbaStr(cloudCol, 0));
          ctx.fillStyle = cg;
          ctx.beginPath();
          ctx.ellipse(cx + ox, cy + oy, prx, pry, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      const foliageCol = mixRgb(
        mixRgb([22, 30, 44], [78, 108, 76], L.dayFactor),
        [98, 72, 58],
        L.goldenPeak * 0.65
      );
      ctx.fillStyle = rgbaStr(foliageCol, 0.86);
      ctx.beginPath();
      ctx.moveTo(wx - 4, wy + wh + 4);
      ctx.lineTo(wx - 4, wy + wh * 0.82);
      ctx.quadraticCurveTo(wx + ww * 0.18, wy + wh * 0.68, wx + ww * 0.36, wy + wh * 0.83);
      ctx.quadraticCurveTo(wx + ww * 0.58, wy + wh * 0.72, wx + ww * 0.78, wy + wh * 0.85);
      ctx.quadraticCurveTo(wx + ww * 0.92, wy + wh * 0.76, wx + ww + 4, wy + wh * 0.82);
      ctx.lineTo(wx + ww + 4, wy + wh + 4);
      ctx.closePath();
      ctx.fill();

      const sheen = ctx.createLinearGradient(wx, wy, wx + ww, wy + wh);
      sheen.addColorStop(0, "rgba(255,255,255,0.14)");
      sheen.addColorStop(0.28, "rgba(255,255,255,0.02)");
      sheen.addColorStop(0.55, "rgba(255,255,255,0.09)");
      sheen.addColorStop(1, "rgba(255,255,255,0.0)");
      ctx.fillStyle = sheen;
      ctx.fillRect(wx, wy, ww, wh);
      ctx.restore();

      const frameCol = mixRgb([56, 54, 62], [238, 229, 214], L.brightness * 0.9);
      const frameDark = scaleRgb(frameCol, 0.74);
      const fw = 9 * s;
      ctx.strokeStyle = rgbStr(frameCol);
      ctx.lineWidth = fw;
      ctx.strokeRect(wx - fw * 0.45, wy - fw * 0.45, ww + fw * 0.9, wh + fw * 0.9);
      ctx.strokeStyle = rgbStr(frameDark);
      ctx.lineWidth = 1.6 * s;
      ctx.strokeRect(wx, wy, ww, wh);

      const muntinW = 5.5 * s;
      ctx.fillStyle = rgbStr(frameCol);
      ctx.fillRect(wx + ww * 0.5 - muntinW * 0.5, wy, muntinW, wh);
      ctx.fillRect(wx, wy + wh * 0.34 - muntinW * 0.5, ww, muntinW);
      ctx.fillRect(wx, wy + wh * 0.68 - muntinW * 0.5, ww, muntinW);
      ctx.fillStyle = rgbaStr(frameDark, 0.55);
      ctx.fillRect(wx + ww * 0.5 + muntinW * 0.35, wy, 1.4 * s, wh);
      ctx.fillRect(wx, wy + wh * 0.34 + muntinW * 0.35, ww, 1.4 * s);
      ctx.fillRect(wx, wy + wh * 0.68 + muntinW * 0.35, ww, 1.4 * s);

      const curtainCol = mixRgb([66, 62, 70], [244, 236, 223], L.brightness * 0.88);
      ctx.fillStyle = rgbaStr(curtainCol, 0.55);
      ctx.beginPath();
      ctx.moveTo(wx - 10 * s, wy - 8 * s);
      ctx.lineTo(wx + 24 * s, wy - 8 * s);
      ctx.quadraticCurveTo(wx + 8 * s, wy + wh * 0.48, wx + 18 * s, wy + wh + 6 * s);
      ctx.lineTo(wx - 10 * s, wy + wh + 6 * s);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(wx + ww + 10 * s, wy - 8 * s);
      ctx.lineTo(wx + ww - 24 * s, wy - 8 * s);
      ctx.quadraticCurveTo(wx + ww - 8 * s, wy + wh * 0.48, wx + ww - 18 * s, wy + wh + 6 * s);
      ctx.lineTo(wx + ww + 10 * s, wy + wh + 6 * s);
      ctx.closePath();
      ctx.fill();

      const sillY = wy + wh + 2 * s;
      const sillCol = mixRgb([62, 46, 36], [192, 152, 114], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(scaleRgb(sillCol, 0.72));
      ctx.beginPath();
      ctx.roundRect(wx - 18 * s, sillY + 6 * s, ww + 36 * s, 10 * s, 4 * s);
      ctx.fill();
      ctx.fillStyle = rgbStr(sillCol);
      ctx.beginPath();
      ctx.roundRect(wx - 20 * s, sillY, ww + 40 * s, 10 * s, 4 * s);
      ctx.fill();

      const cushX = wx + 10 * s;
      const cushW = ww - 20 * s;
      const cushCol = mixRgb([76, 68, 62], [224, 209, 186], L.brightness * 0.9);
      const cushGrad = ctx.createLinearGradient(cushX, sillY - 12 * s, cushX, sillY + 4 * s);
      cushGrad.addColorStop(0, rgbStr(scaleRgb(cushCol, 1.08)));
      cushGrad.addColorStop(1, rgbStr(scaleRgb(cushCol, 0.84)));
      ctx.fillStyle = cushGrad;
      ctx.beginPath();
      ctx.roundRect(cushX, sillY - 11 * s, cushW, 13 * s, 6 * s);
      ctx.fill();
      ctx.strokeStyle = rgbaStr(scaleRgb(cushCol, 0.65), 0.5);
      ctx.lineWidth = 1.2 * s;
      for (let i = 1; i <= 4; i += 1) {
        const tx = cushX + (cushW * i) / 5;
        ctx.beginPath();
        ctx.arc(tx, sillY - 4.5 * s, 1.6 * s, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.restore();
    }

    _drawWallShelfAndArt(ctx, w, h, s, L) {
      const shelfX = w * 0.53;
      const shelfY = h * 0.255;
      const shelfW = w * 0.175;
      const shelfH = 7.5 * s;
      const woodCol = mixRgb([48, 34, 26], [134, 92, 60], L.brightness * 0.9);

      ctx.save();
      ctx.fillStyle = "rgba(18,12,8,0.18)";
      ctx.fillRect(shelfX + 3 * s, shelfY + shelfH, shelfW - 2 * s, 5 * s);
      ctx.fillStyle = rgbStr(woodCol);
      ctx.beginPath();
      ctx.roundRect(shelfX, shelfY, shelfW, shelfH, 2.5 * s);
      ctx.fill();

      const bookColors = [
        [164, 94, 72],
        [98, 122, 102],
        [198, 168, 126],
        [114, 98, 118],
      ];
      let bx = shelfX + 12 * s;
      for (let i = 0; i < bookColors.length; i += 1) {
        const bw = (9 + (i % 2) * 3) * s;
        const bh = (26 + (i % 3) * 5) * s;
        const bc = mixRgb([36, 32, 36], bookColors[i], L.brightness * 0.88);
        ctx.fillStyle = rgbStr(bc);
        ctx.beginPath();
        ctx.roundRect(bx, shelfY - bh, bw, bh, 1.6 * s);
        ctx.fill();
        ctx.fillStyle = "rgba(255,244,225,0.22)";
        ctx.fillRect(bx + 1.5 * s, shelfY - bh + 5 * s, bw - 3 * s, 2 * s);
        bx += bw + 1.5 * s;
      }

      const potX = shelfX + shelfW - 28 * s;
      const potY = shelfY;
      const potCol = mixRgb([68, 42, 34], [186, 110, 78], L.brightness * 0.88);
      ctx.fillStyle = rgbStr(potCol);
      ctx.beginPath();
      ctx.moveTo(potX - 11 * s, potY - 20 * s);
      ctx.lineTo(potX + 11 * s, potY - 20 * s);
      ctx.lineTo(potX + 8.5 * s, potY);
      ctx.lineTo(potX - 8.5 * s, potY);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = rgbStr(scaleRgb(potCol, 1.12));
      ctx.beginPath();
      ctx.roundRect(potX - 12.5 * s, potY - 23 * s, 25 * s, 4.5 * s, 2 * s);
      ctx.fill();

      const leafCol = mixRgb([26, 42, 32], [88, 126, 82], L.brightness * 0.88);
      const leafLight = scaleRgb(leafCol, 1.24);
      const vineOffsets = [
        [-10, -28, -0.5],
        [-2, -31, -0.15],
        [8, -28, 0.45],
        [14, -18, 0.8],
        [18, -5, 0.95],
        [14, 10, 0.7],
        [20, 24, 1.1],
        [-14, -15, -0.8],
      ];
      ctx.strokeStyle = rgbaStr(scaleRgb(leafCol, 0.75), 0.85);
      ctx.lineWidth = 1.4 * s;
      ctx.beginPath();
      ctx.moveTo(potX + 6 * s, potY - 22 * s);
      ctx.quadraticCurveTo(potX + 20 * s, potY - 4 * s, potX + 18 * s, potY + 26 * s);
      ctx.stroke();

      for (let i = 0; i < vineOffsets.length; i += 1) {
        const [ox, oy, ang] = vineOffsets[i];
        ctx.save();
        ctx.translate(potX + ox * s, potY + oy * s);
        ctx.rotate(ang);
        ctx.fillStyle = rgbStr(i % 2 === 0 ? leafCol : leafLight);
        ctx.beginPath();
        ctx.ellipse(0, 0, 6.2 * s, 3.6 * s, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      const artX = w * 0.765;
      const artY = h * 0.115;
      const artW = w * 0.095;
      const artH = h * 0.175;
      ctx.fillStyle = "rgba(18,12,8,0.16)";
      ctx.fillRect(artX + 3 * s, artY + 4 * s, artW, artH);
      const artFrame = mixRgb([56, 42, 32], [158, 120, 82], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(artFrame);
      ctx.fillRect(artX, artY, artW, artH);
      const matCol = mixRgb([58, 56, 60], [239, 232, 218], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(matCol);
      ctx.fillRect(artX + 4 * s, artY + 4 * s, artW - 8 * s, artH - 8 * s);

      ctx.strokeStyle = rgbaStr(mixRgb([40, 48, 42], [96, 118, 92], L.brightness * 0.85), 0.75);
      ctx.lineWidth = 1.4 * s;
      ctx.beginPath();
      ctx.moveTo(artX + artW * 0.36, artY + artH * 0.82);
      ctx.quadraticCurveTo(artX + artW * 0.48, artY + artH * 0.48, artX + artW * 0.65, artY + artH * 0.24);
      ctx.stroke();
      ctx.fillStyle = rgbaStr(mixRgb([44, 54, 44], [116, 138, 106], L.brightness * 0.85), 0.7);
      for (let i = 0; i < 5; i += 1) {
        const t = 0.25 + i * 0.14;
        const lx = artX + artW * lerp(0.38, 0.64, t);
        const ly = artY + artH * lerp(0.76, 0.28, t);
        ctx.beginPath();
        ctx.ellipse(lx + (i % 2 === 0 ? -6 : 6) * s, ly, 6 * s, 2.8 * s, i % 2 === 0 ? -0.5 : 0.6, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    _drawFloorAndRug(ctx, w, h, s, L) {
      const floorY = h * 0.52;
      const floorH = h - floorY;

      const floorGrad = ctx.createLinearGradient(0, floorY, 0, h);
      floorGrad.addColorStop(0, rgbStr(scaleRgb(L.floorBase, 0.84)));
      floorGrad.addColorStop(0.45, rgbStr(L.floorBase));
      floorGrad.addColorStop(1, rgbStr(scaleRgb(L.floorBase, 0.78)));
      ctx.fillStyle = floorGrad;
      ctx.fillRect(0, floorY, w, floorH);

      const plankRows = 11;
      for (let i = 0; i < plankRows; i += 1) {
        const t0 = i / plankRows;
        const t1 = (i + 1) / plankRows;
        const y0 = floorY + Math.pow(t0, 1.18) * floorH;
        const y1 = floorY + Math.pow(t1, 1.18) * floorH;
        const toneShift = (hash01(i * 19.3 + 4) - 0.5) * 0.12;
        ctx.fillStyle = toneShift > 0
          ? rgbaStr([255, 226, 186], toneShift * L.brightness)
          : rgbaStr([28, 16, 8], -toneShift);
        ctx.fillRect(0, y0, w, y1 - y0);

        ctx.strokeStyle = rgbaStr([36, 20, 10], 0.24);
        ctx.lineWidth = Math.max(1, 1.1 * s);
        ctx.beginPath();
        ctx.moveTo(0, y0);
        ctx.lineTo(w, y0);
        ctx.stroke();

        const joints = 3;
        const stagger = hash01(i * 7.7 + 1) * 0.3;
        for (let j = 0; j < joints; j += 1) {
          const jx = w * ((j / joints + stagger) % 1);
          ctx.beginPath();
          ctx.moveTo(jx, y0);
          ctx.lineTo(jx + (jx - w * 0.5) * 0.04, y1);
          ctx.stroke();
        }
      }

      if (this._woodPattern) {
        ctx.save();
        ctx.globalAlpha = 0.52;
        ctx.fillStyle = this._woodPattern;
        ctx.fillRect(0, floorY, w, floorH);
        ctx.restore();
      }

      if (L.lampOn) {
        const lx = w * 0.43;
        const ly = h * 0.62;
        const pool = ctx.createRadialGradient(lx, ly, 12 * s, lx, ly, w * 0.34);
        pool.addColorStop(0, rgbaStr([255, 198, 120], 0.32 * L.lampGlow));
        pool.addColorStop(0.55, rgbaStr([248, 164, 86], 0.14 * L.lampGlow));
        pool.addColorStop(1, "rgba(248,164,86,0)");
        ctx.fillStyle = pool;
        ctx.fillRect(0, floorY, w, floorH);
      }

      const rx = w * 0.49;
      const ry = h * 0.715;
      const rugRx = w * 0.245;
      const rugRy = h * 0.132;

      ctx.save();
      ctx.fillStyle = "rgba(22,12,6,0.22)";
      ctx.beginPath();
      ctx.ellipse(rx + 2 * s, ry + 5 * s, rugRx * 1.01, rugRy * 1.02, 0, 0, Math.PI * 2);
      ctx.fill();

      const rugOuter = mixRgb([56, 46, 44], [186, 124, 96], L.brightness * 0.9);
      const rugMid = mixRgb([68, 60, 56], [228, 212, 188], L.brightness * 0.92);
      const rugInner = mixRgb([62, 54, 50], [216, 194, 164], L.brightness * 0.92);

      ctx.fillStyle = rgbStr(rugOuter);
      ctx.beginPath();
      ctx.ellipse(rx, ry, rugRx, rugRy, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = rgbStr(rugMid);
      ctx.beginPath();
      ctx.ellipse(rx, ry, rugRx * 0.92, rugRy * 0.89, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbaStr(rugOuter, 0.58);
      ctx.lineWidth = 4.2 * s;
      ctx.beginPath();
      ctx.ellipse(rx, ry, rugRx * 0.83, rugRy * 0.79, 0, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = rgbStr(rugInner);
      ctx.beginPath();
      ctx.ellipse(rx, ry, rugRx * 0.78, rugRy * 0.74, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbaStr(scaleRgb(rugMid, 0.78), 0.36);
      ctx.lineWidth = 1.4 * s;
      ctx.setLineDash([5 * s, 4 * s]);
      for (let r = 0.24; r <= 0.72; r += 0.12) {
        ctx.beginPath();
        ctx.ellipse(rx, ry, rugRx * r, rugRy * r, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.setLineDash([]);

      if (this._grainPattern) {
        ctx.save();
        ctx.beginPath();
        ctx.ellipse(rx, ry, rugRx, rugRy, 0, 0, Math.PI * 2);
        ctx.clip();
        ctx.globalAlpha = 0.45;
        ctx.fillStyle = this._grainPattern;
        ctx.fillRect(rx - rugRx, ry - rugRy, rugRx * 2, rugRy * 2);
        ctx.restore();
      }
      ctx.restore();
    }

    _sunbeamPolygon(w, h, time) {
      const cx = clamp(Number.isFinite(time.sunbeam_x) ? time.sunbeam_x : 0.48, 0.18, 0.84) * w;
      const cy = clamp(Number.isFinite(time.sunbeam_y) ? time.sunbeam_y : 0.70, 0.56, 0.84) * h;
      const bw = clamp(Number.isFinite(time.sunbeam_w) ? time.sunbeam_w : 0.24, 0.10, 0.44) * w;
      const bh = clamp(Number.isFinite(time.sunbeam_h) ? time.sunbeam_h : 0.18, 0.08, 0.32) * h;
      const skew = bw * 0.24;
      return {
        cx,
        cy,
        bw,
        bh,
        tl: { x: cx - bw * 0.5 - skew * 0.45, y: Math.max(h * 0.535, cy - bh * 0.5) },
        tr: { x: cx + bw * 0.5 - skew * 0.45, y: Math.max(h * 0.535, cy - bh * 0.5) },
        br: { x: cx + bw * 0.5 + skew * 0.55, y: Math.min(h * 0.96, cy + bh * 0.5) },
        bl: { x: cx - bw * 0.5 + skew * 0.55, y: Math.min(h * 0.96, cy + bh * 0.5) },
      };
    }

    _drawFloorSunbeam(ctx, w, h, time, L) {
      if (L.warmth <= 0.02) return;
      const p = this._sunbeamPolygon(w, h, time);
      ctx.save();
      ctx.globalCompositeOperation = "screen";

      const halo = ctx.createRadialGradient(p.cx, p.cy, 8, p.cx, p.cy, Math.max(p.bw, p.bh) * 0.82);
      halo.addColorStop(0, rgbaStr(L.sunbeamRgb, 0.26 * L.warmth));
      halo.addColorStop(0.65, rgbaStr(L.sunbeamRgb, 0.11 * L.warmth));
      halo.addColorStop(1, "rgba(255,220,160,0)");
      ctx.fillStyle = halo;
      ctx.fillRect(0, h * 0.52, w, h * 0.48);

      const cols = 2;
      const rows = 3;
      const gap = 0.032;
      for (let r = 0; r < rows; r += 1) {
        const v0 = r / rows + gap;
        const v1 = (r + 1) / rows - gap;
        for (let c = 0; c < cols; c += 1) {
          const u0 = c / cols + gap;
          const u1 = (c + 1) / cols - gap;
          const pt = (u, v) => ({
            x: lerp(lerp(p.tl.x, p.tr.x, u), lerp(p.bl.x, p.br.x, u), v),
            y: lerp(lerp(p.tl.y, p.tr.y, u), lerp(p.bl.y, p.br.y, u), v),
          });
          const a = pt(u0, v0);
          const b = pt(u1, v0);
          const d = pt(u1, v1);
          const e = pt(u0, v1);

          const paneGrad = ctx.createLinearGradient(a.x, a.y, d.x, d.y);
          paneGrad.addColorStop(0, rgbaStr(L.sunbeamRgb, 0.34 * L.warmth));
          paneGrad.addColorStop(1, rgbaStr(L.sunbeamRgb, 0.18 * L.warmth));
          ctx.fillStyle = paneGrad;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.lineTo(d.x, d.y);
          ctx.lineTo(e.x, e.y);
          ctx.closePath();
          ctx.fill();
        }
      }
      ctx.restore();
    }

    _drawSunbeamShaftsAndMotes(ctx, w, h, time, L, nowMs) {
      if (L.warmth <= 0.03) return;
      const p = this._sunbeamPolygon(w, h, time);
      const winTopLeft = { x: w * 0.09, y: h * 0.055 };
      const winTopRight = { x: w * 0.33, y: h * 0.055 };

      ctx.save();
      ctx.globalCompositeOperation = "screen";
      const shaftGrad = ctx.createLinearGradient(winTopLeft.x, winTopLeft.y, p.cx, p.cy);
      shaftGrad.addColorStop(0, rgbaStr(L.sunbeamRgb, 0.14 * L.warmth));
      shaftGrad.addColorStop(0.55, rgbaStr(L.sunbeamRgb, 0.075 * L.warmth));
      shaftGrad.addColorStop(1, "rgba(255,236,190,0)");
      ctx.fillStyle = shaftGrad;
      ctx.beginPath();
      ctx.moveTo(winTopLeft.x, winTopLeft.y);
      ctx.lineTo(winTopRight.x, winTopRight.y);
      ctx.lineTo(p.br.x, p.br.y);
      ctx.lineTo(p.bl.x, p.bl.y);
      ctx.closePath();
      ctx.fill();

      for (let i = 0; i < this._dustMotes.length; i += 1) {
        const m = this._dustMotes[i];
        const tSec = nowMs * 0.001;
        const driftV = (m.v + tSec * m.speed * 0.06) % 1;
        const driftU = clamp(m.u + Math.sin(tSec * m.speed + m.phase) * 0.06, 0.04, 0.96);
        const topX = lerp(winTopLeft.x, winTopRight.x, driftU);
        const topY = lerp(winTopLeft.y, winTopRight.y, driftU);
        const botX = lerp(p.bl.x, p.br.x, driftU);
        const botY = lerp(p.bl.y, p.br.y, driftU);
        const mx = lerp(topX, botX, driftV);
        const my = lerp(topY, botY, driftV);
        const pulse = 0.35 + 0.65 * Math.sin(tSec * 1.1 + m.phase);
        const alpha = L.warmth * pulse * 0.55 * Math.sin(driftV * Math.PI);
        if (alpha > 0.02) {
          ctx.fillStyle = rgbaStr([255, 248, 224], alpha);
          ctx.beginPath();
          ctx.arc(mx, my, m.r * this._stageScale(), 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    }

    _drawSideTableAndLamp(ctx, w, h, s, L) {
      const tx = w * 0.43;
      const floorY = h * 0.545;
      const topY = h * 0.435;
      const wood = mixRgb([46, 32, 24], [126, 86, 56], L.brightness * 0.9);
      const woodDark = scaleRgb(wood, 0.72);

      ctx.save();
      ctx.fillStyle = "rgba(18,10,6,0.26)";
      ctx.beginPath();
      ctx.ellipse(tx, floorY + 2 * s, 28 * s, 7 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbStr(woodDark);
      ctx.lineWidth = 4.2 * s;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(tx - 15 * s, topY + 4 * s);
      ctx.lineTo(tx - 21 * s, floorY);
      ctx.moveTo(tx + 15 * s, topY + 4 * s);
      ctx.lineTo(tx + 21 * s, floorY);
      ctx.moveTo(tx, topY + 5 * s);
      ctx.lineTo(tx, floorY - 3 * s);
      ctx.stroke();

      ctx.fillStyle = rgbStr(wood);
      ctx.beginPath();
      ctx.ellipse(tx, topY, 31 * s, 8.5 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbaStr([255, 236, 206], 0.16 * L.brightness);
      ctx.beginPath();
      ctx.ellipse(tx - 4 * s, topY - 1.5 * s, 22 * s, 4.5 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      const baseCol = mixRgb([56, 52, 54], [214, 198, 178], L.brightness * 0.9);
      const baseGrad = ctx.createLinearGradient(tx - 12 * s, topY - 22 * s, tx + 12 * s, topY - 22 * s);
      baseGrad.addColorStop(0, rgbStr(scaleRgb(baseCol, 0.78)));
      baseGrad.addColorStop(0.42, rgbStr(scaleRgb(baseCol, 1.12)));
      baseGrad.addColorStop(1, rgbStr(scaleRgb(baseCol, 0.7)));
      ctx.fillStyle = baseGrad;
      ctx.beginPath();
      ctx.moveTo(tx - 8 * s, topY - 2 * s);
      ctx.bezierCurveTo(tx - 16 * s, topY - 12 * s, tx - 12 * s, topY - 28 * s, tx - 4 * s, topY - 33 * s);
      ctx.lineTo(tx + 4 * s, topY - 33 * s);
      ctx.bezierCurveTo(tx + 12 * s, topY - 28 * s, tx + 16 * s, topY - 12 * s, tx + 8 * s, topY - 2 * s);
      ctx.closePath();
      ctx.fill();

      const shadeBotY = topY - 31 * s;
      const shadeTopY = topY - 65 * s;
      if (L.lampOn) {
        const shadeGlow = ctx.createRadialGradient(tx, shadeBotY - 14 * s, 4 * s, tx, shadeBotY - 14 * s, 72 * s);
        shadeGlow.addColorStop(0, rgbaStr([255, 222, 152], 0.65 * L.lampGlow));
        shadeGlow.addColorStop(0.5, rgbaStr([255, 180, 96], 0.25 * L.lampGlow));
        shadeGlow.addColorStop(1, "rgba(255,176,88,0)");
        ctx.fillStyle = shadeGlow;
        ctx.beginPath();
        ctx.arc(tx, shadeBotY - 14 * s, 72 * s, 0, Math.PI * 2);
        ctx.fill();
      }

      const shadeGrad = ctx.createLinearGradient(tx, shadeTopY, tx, shadeBotY);
      if (L.lampOn) {
        shadeGrad.addColorStop(0, "#f5d396");
        shadeGrad.addColorStop(0.55, "#ffdfa0");
        shadeGrad.addColorStop(1, "#ffbe68");
      } else {
        const sc = mixRgb([68, 64, 68], [232, 220, 198], L.brightness * 0.9);
        shadeGrad.addColorStop(0, rgbStr(scaleRgb(sc, 1.04)));
        shadeGrad.addColorStop(1, rgbStr(scaleRgb(sc, 0.86)));
      }
      ctx.fillStyle = shadeGrad;
      ctx.beginPath();
      ctx.moveTo(tx - 16 * s, shadeTopY);
      ctx.lineTo(tx + 16 * s, shadeTopY);
      ctx.lineTo(tx + 24 * s, shadeBotY);
      ctx.lineTo(tx - 24 * s, shadeBotY);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = rgbaStr([90, 62, 38], 0.35);
      ctx.lineWidth = 1.2 * s;
      ctx.stroke();

      ctx.strokeStyle = "#c89f5c";
      ctx.lineWidth = 1.4 * s;
      ctx.beginPath();
      ctx.moveTo(tx + 8 * s, shadeBotY);
      ctx.lineTo(tx + 8 * s, shadeBotY + 12 * s);
      ctx.stroke();
      ctx.fillStyle = "#d9b16a";
      ctx.beginPath();
      ctx.arc(tx + 8 * s, shadeBotY + 13.5 * s, 2.2 * s, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    _drawTidyCornerAndPalm(ctx, w, h, s, room, L, nowMs) {
      const tx = w * 0.90;
      const ty = h * 0.545;
      const tidy = clamp(Number.isFinite(room.tray_tidy) ? room.tray_tidy : 1, 0, 1);

      ctx.save();
      const palmX = w * 0.955;
      const palmY = h * 0.535;
      const potCol = mixRgb([54, 46, 44], [198, 184, 166], L.brightness * 0.88);
      ctx.fillStyle = "rgba(16,10,6,0.22)";
      ctx.beginPath();
      ctx.ellipse(palmX, palmY + 3 * s, 20 * s, 6 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbStr(potCol);
      ctx.beginPath();
      ctx.moveTo(palmX - 16 * s, palmY - 28 * s);
      ctx.lineTo(palmX + 16 * s, palmY - 28 * s);
      ctx.lineTo(palmX + 12 * s, palmY + 2 * s);
      ctx.lineTo(palmX - 12 * s, palmY + 2 * s);
      ctx.closePath();
      ctx.fill();

      const frondCol = mixRgb([20, 36, 28], [76, 118, 74], L.brightness * 0.88);
      const fronds = [
        [-28, -74, -0.7],
        [-14, -92, -0.35],
        [4, -98, 0.05],
        [20, -86, 0.42],
        [-34, -54, -1.0],
      ];
      for (let i = 0; i < fronds.length; i += 1) {
        const [fx, fy, rot] = fronds[i];
        const sway = Math.sin(nowMs * 0.0008 + i) * 2 * s;
        ctx.strokeStyle = rgbStr(scaleRgb(frondCol, 0.85));
        ctx.lineWidth = 2.2 * s;
        ctx.beginPath();
        ctx.moveTo(palmX, palmY - 28 * s);
        ctx.quadraticCurveTo(palmX + fx * 0.45 * s, palmY + fy * 0.65 * s, palmX + fx * s + sway, palmY + fy * s);
        ctx.stroke();
        ctx.fillStyle = rgbStr(i % 2 === 0 ? frondCol : scaleRgb(frondCol, 1.16));
        ctx.beginPath();
        ctx.ellipse(palmX + fx * 0.78 * s + sway * 0.6, palmY + fy * 0.78 * s, 16 * s, 5.2 * s, rot, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.fillStyle = rgbaStr([48, 44, 42], 0.42);
      ctx.beginPath();
      ctx.ellipse(tx - 6 * s, ty + 15 * s, 38 * s, 12 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      const ceramic = mixRgb([66, 62, 60], [228, 220, 206], L.brightness * 0.9);
      const cerShade = scaleRgb(ceramic, 0.78);
      ctx.fillStyle = rgbStr(cerShade);
      ctx.beginPath();
      ctx.roundRect(tx - 32 * s, ty - 26 * s, 60 * s, 40 * s, [24 * s, 24 * s, 8 * s, 8 * s]);
      ctx.fill();
      ctx.fillStyle = rgbStr(ceramic);
      ctx.beginPath();
      ctx.roundRect(tx - 30 * s, ty - 28 * s, 56 * s, 36 * s, [22 * s, 22 * s, 7 * s, 7 * s]);
      ctx.fill();

      ctx.fillStyle = rgbStr(mixRgb([26, 22, 22], [116, 102, 88], L.brightness * 0.6));
      ctx.beginPath();
      ctx.roundRect(tx - 21 * s, ty - 14 * s, 28 * s, 22 * s, [14 * s, 14 * s, 4 * s, 4 * s]);
      ctx.fill();

      const sandCol = mixRgb([54, 48, 44], tidy > 0.5 ? [216, 205, 184] : [176, 158, 134], L.brightness * 0.85);
      ctx.fillStyle = rgbStr(sandCol);
      ctx.beginPath();
      ctx.ellipse(tx - 7 * s, ty + 5 * s, 12.5 * s, 4 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      if (tidy >= 0.72) {
        const spark = 0.35 + 0.45 * Math.sin(nowMs * 0.003);
        ctx.strokeStyle = rgbaStr([255, 250, 234], spark * 0.75);
        ctx.lineWidth = 1.4 * s;
        const sx = tx + 16 * s;
        const sy = ty - 20 * s;
        ctx.beginPath();
        ctx.moveTo(sx - 4 * s, sy);
        ctx.lineTo(sx + 4 * s, sy);
        ctx.moveTo(sx, sy - 4 * s);
        ctx.lineTo(sx, sy + 4 * s);
        ctx.stroke();
      } else if (tidy < 0.5) {
        ctx.fillStyle = rgbaStr([162, 146, 126], (0.5 - tidy) * 1.1);
        for (let i = 0; i < 6; i += 1) {
          ctx.beginPath();
          ctx.arc(tx - 22 * s + i * 6.5 * s, ty + 14 * s + (i % 2) * 3.5 * s, 1.5 * s, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    }

    _drawScratchPost(ctx, w, h, s, cat, L, nowMs) {
      const px = w * 0.765;
      const baseY = h * 0.565;
      const postH = h * 0.255;
      const topY = baseY - postH;
      const scratching = cat.posture === "ScratchUpright";
      const wobble = scratching ? Math.sin(nowMs * 0.028) * 1.8 * s : 0;

      ctx.save();
      ctx.fillStyle = "rgba(18,10,6,0.26)";
      ctx.beginPath();
      ctx.ellipse(px, baseY + 5 * s, 40 * s, 11 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      const baseCol = mixRgb([50, 38, 30], [148, 108, 76], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(scaleRgb(baseCol, 0.76));
      ctx.beginPath();
      ctx.roundRect(px - 36 * s, baseY - 4 * s, 72 * s, 12 * s, 5 * s);
      ctx.fill();
      ctx.fillStyle = rgbStr(baseCol);
      ctx.beginPath();
      ctx.ellipse(px, baseY - 3 * s, 36 * s, 9 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      const sisalBase = mixRgb([68, 56, 42], [202, 174, 130], L.brightness * 0.92);
      const colW = 22 * s;
      const colGrad = ctx.createLinearGradient(px - colW * 0.5, topY, px + colW * 0.5, topY);
      colGrad.addColorStop(0, rgbStr(scaleRgb(sisalBase, 0.82)));
      colGrad.addColorStop(0.38, rgbStr(scaleRgb(sisalBase, 1.12)));
      colGrad.addColorStop(1, rgbStr(scaleRgb(sisalBase, 0.72)));
      ctx.fillStyle = colGrad;
      ctx.beginPath();
      ctx.roundRect(px - colW * 0.5 + wobble * 0.4, topY, colW, postH, 3 * s);
      ctx.fill();

      ctx.strokeStyle = rgbaStr(scaleRgb(sisalBase, 0.62), 0.52);
      ctx.lineWidth = 1.25 * s;
      const wraps = Math.max(12, Math.floor(postH / (5.2 * s)));
      for (let i = 0; i < wraps; i += 1) {
        const wy = topY + 6 * s + i * (postH - 12 * s) / wraps;
        ctx.beginPath();
        ctx.moveTo(px - colW * 0.48 + wobble * 0.4, wy);
        ctx.lineTo(px + colW * 0.48 + wobble * 0.4, wy + 2.4 * s);
        ctx.stroke();
      }

      const capCol = mixRgb([64, 58, 54], [218, 204, 184], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(scaleRgb(capCol, 0.8));
      ctx.beginPath();
      ctx.ellipse(px + wobble, topY + 3 * s, 30 * s, 9 * s, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbStr(capCol);
      ctx.beginPath();
      ctx.ellipse(px + wobble, topY, 30 * s, 8.5 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      const pomSwing = Math.sin(nowMs * (scratching ? 0.014 : 0.0022)) * (scratching ? 12 : 3.5) * s;
      const pomX = px - 22 * s + wobble + pomSwing;
      const pomY = topY + 34 * s;
      ctx.strokeStyle = rgbaStr(sisalBase, 0.78);
      ctx.lineWidth = 1.3 * s;
      ctx.beginPath();
      ctx.moveTo(px - 20 * s + wobble, topY + 5 * s);
      ctx.quadraticCurveTo(px - 23 * s + pomSwing * 0.5, topY + 20 * s, pomX, pomY);
      ctx.stroke();
      ctx.fillStyle = rgbStr(mixRgb([78, 66, 58], [234, 218, 196], L.brightness * 0.92));
      ctx.beginPath();
      ctx.arc(pomX, pomY, 6.2 * s, 0, Math.PI * 2);
      ctx.fill();

      if (scratching) {
        for (let i = 0; i < 4; i += 1) {
          const ft = ((nowMs * 0.004 + i * 0.25) % 1);
          const fx = px - colW * 0.55 - ft * 16 * s;
          const fy = topY + postH * 0.42 + i * 8 * s + ft * 14 * s;
          ctx.fillStyle = rgbaStr(sisalBase, (1 - ft) * 0.75);
          ctx.fillRect(fx, fy, 3 * s, 1.4 * s);
        }
      }
      ctx.restore();
    }

    _drawArmchair(ctx, w, h, s, L) {
      const cx = w * 0.14;
      const seatY = h * 0.655;
      const chairCol = mixRgb([44, 48, 44], [126, 134, 114], L.brightness * 0.92);
      const chairLit = scaleRgb(chairCol, 1.16);
      const chairDark = scaleRgb(chairCol, 0.72);
      const legCol = mixRgb([36, 24, 18], [108, 72, 46], L.brightness * 0.9);

      ctx.save();
      ctx.fillStyle = "rgba(18,10,6,0.32)";
      ctx.beginPath();
      ctx.ellipse(cx + 4 * s, seatY + 72 * s, 96 * s, 22 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbStr(legCol);
      ctx.lineWidth = 7.5 * s;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(cx - 62 * s, seatY + 34 * s);
      ctx.lineTo(cx - 70 * s, seatY + 68 * s);
      ctx.moveTo(cx + 62 * s, seatY + 34 * s);
      ctx.lineTo(cx + 70 * s, seatY + 68 * s);
      ctx.stroke();

      const backGrad = ctx.createLinearGradient(cx - 60 * s, seatY - 96 * s, cx + 60 * s, seatY + 10 * s);
      backGrad.addColorStop(0, rgbStr(chairLit));
      backGrad.addColorStop(0.65, rgbStr(chairCol));
      backGrad.addColorStop(1, rgbStr(chairDark));
      ctx.fillStyle = backGrad;
      ctx.beginPath();
      ctx.roundRect(cx - 78 * s, seatY - 94 * s, 152 * s, 108 * s, [38 * s, 42 * s, 18 * s, 18 * s]);
      ctx.fill();

      ctx.strokeStyle = rgbaStr(chairDark, 0.4);
      ctx.lineWidth = 1.6 * s;
      ctx.beginPath();
      ctx.arc(cx - 26 * s, seatY - 52 * s, 2.4 * s, 0, Math.PI * 2);
      ctx.arc(cx + 22 * s, seatY - 52 * s, 2.4 * s, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = rgbStr(chairDark);
      ctx.beginPath();
      ctx.roundRect(cx - 92 * s, seatY - 34 * s, 32 * s, 72 * s, 16 * s);
      ctx.roundRect(cx + 58 * s, seatY - 30 * s, 32 * s, 68 * s, 16 * s);
      ctx.fill();

      ctx.fillStyle = rgbStr(chairLit);
      ctx.beginPath();
      ctx.ellipse(cx - 76 * s, seatY - 26 * s, 17 * s, 10 * s, -0.1, 0, Math.PI * 2);
      ctx.ellipse(cx + 74 * s, seatY - 22 * s, 17 * s, 10 * s, 0.1, 0, Math.PI * 2);
      ctx.fill();

      const seatGrad = ctx.createLinearGradient(cx, seatY - 24 * s, cx, seatY + 34 * s);
      seatGrad.addColorStop(0, rgbStr(scaleRgb(chairLit, 1.04)));
      seatGrad.addColorStop(0.55, rgbStr(chairCol));
      seatGrad.addColorStop(1, rgbStr(chairDark));
      ctx.fillStyle = seatGrad;
      ctx.beginPath();
      ctx.roundRect(cx - 66 * s, seatY - 16 * s, 130 * s, 46 * s, 18 * s);
      ctx.fill();

      const throwCol = mixRgb([76, 54, 46], [218, 168, 128], L.brightness * 0.92);
      ctx.fillStyle = rgbStr(throwCol);
      ctx.beginPath();
      ctx.moveTo(cx - 92 * s, seatY - 34 * s);
      ctx.quadraticCurveTo(cx - 68 * s, seatY - 38 * s, cx - 56 * s, seatY - 14 * s);
      ctx.quadraticCurveTo(cx - 58 * s, seatY + 18 * s, cx - 72 * s, seatY + 46 * s);
      ctx.lineTo(cx - 96 * s, seatY + 42 * s);
      ctx.quadraticCurveTo(cx - 98 * s, seatY + 2 * s, cx - 92 * s, seatY - 34 * s);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = rgbaStr(mixRgb([48, 34, 28], [164, 96, 68], L.brightness * 0.9), 0.52);
      ctx.lineWidth = 2.4 * s;
      ctx.beginPath();
      ctx.moveTo(cx - 92 * s, seatY + 24 * s);
      ctx.lineTo(cx - 68 * s, seatY + 26 * s);
      ctx.moveTo(cx - 93 * s, seatY + 32 * s);
      ctx.lineTo(cx - 70 * s, seatY + 34 * s);
      ctx.stroke();
      ctx.restore();
    }

    _drawCardboardBoxBack(ctx, w, h, s, L) {
      const bx = w * 0.84;
      const by = h * 0.72;
      const bw = 114 * s;
      const bh = 54 * s;
      const kraft = mixRgb([56, 42, 30], [176, 134, 92], L.brightness * 0.92);
      const kraftIn = scaleRgb(kraft, 0.74);

      ctx.save();
      ctx.fillStyle = "rgba(18,10,6,0.28)";
      ctx.beginPath();
      ctx.ellipse(bx + 2 * s, by + bh * 0.45, bw * 0.6, 15 * s, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = rgbStr(scaleRgb(kraft, 0.94));
      ctx.beginPath();
      ctx.moveTo(bx - bw * 0.5, by - bh * 0.35);
      ctx.lineTo(bx - bw * 0.58, by - bh * 0.72);
      ctx.lineTo(bx + bw * 0.42, by - bh * 0.72);
      ctx.lineTo(bx + bw * 0.5, by - bh * 0.35);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = rgbStr(kraftIn);
      ctx.beginPath();
      ctx.roundRect(bx - bw * 0.5, by - bh * 0.38, bw, bh * 0.8, 3 * s);
      ctx.fill();

      const fleece = mixRgb([70, 62, 56], [232, 220, 200], L.brightness * 0.9);
      ctx.fillStyle = rgbStr(fleece);
      ctx.beginPath();
      ctx.ellipse(bx, by - bh * 0.08, bw * 0.44, bh * 0.28, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    _drawCardboardBoxFront(ctx, w, h, s, L, occludeLower) {
      const bx = w * 0.84;
      const by = h * 0.72;
      const bw = 114 * s;
      const bh = 54 * s;
      const kraft = mixRgb([56, 42, 30], [182, 140, 98], L.brightness * 0.92);
      const kraftSide = scaleRgb(kraft, 0.82);

      ctx.save();
      const wallTop = occludeLower ? by - bh * 0.04 : by - bh * 0.14;
      const wallH = by + bh * 0.42 - wallTop;
      ctx.fillStyle = rgbStr(kraft);
      ctx.fillRect(bx - bw * 0.5, wallTop, bw, wallH);

      ctx.fillStyle = rgbaStr(scaleRgb(kraft, 1.18), 0.55);
      ctx.fillRect(bx - bw * 0.5, wallTop, bw, 3 * s);

      ctx.fillStyle = rgbStr(kraftSide);
      ctx.beginPath();
      ctx.moveTo(bx - bw * 0.5, wallTop);
      ctx.lineTo(bx - bw * 0.62, wallTop + 14 * s);
      ctx.lineTo(bx - bw * 0.54, wallTop + 26 * s);
      ctx.lineTo(bx - bw * 0.5, wallTop + 16 * s);
      ctx.closePath();
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(bx + bw * 0.5, wallTop);
      ctx.lineTo(bx + bw * 0.64, wallTop + 13 * s);
      ctx.lineTo(bx + bw * 0.56, wallTop + 25 * s);
      ctx.lineTo(bx + bw * 0.5, wallTop + 15 * s);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = rgbaStr(scaleRgb(kraft, 0.7), 0.55);
      ctx.fillRect(bx - 18 * s, wallTop + wallH * 0.25, 36 * s, 4 * s);
      ctx.restore();
    }

    _drawFoodStation(ctx, w, h, s, room, L, nowMs) {
      const fx = w * ROOM_STATIONS.food.x;
      const fy = h * ROOM_STATIONS.food.y;
      const waterNear = !room.water_separated;
      const matCx = waterNear ? w * 0.34 : fx;
      const matRx = (waterNear ? 84 : 52) * s;
      const matRy = 22 * s;
      const matCol = mixRgb([52, 42, 36], [176, 146, 114], L.brightness * 0.88);

      ctx.save();
      ctx.fillStyle = "rgba(18,10,6,0.2)";
      ctx.beginPath();
      ctx.ellipse(matCx, fy + 6 * s, matRx * 1.02, matRy * 1.02, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbStr(matCol);
      ctx.beginPath();
      ctx.ellipse(matCx, fy + 3 * s, matRx, matRy, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = rgbaStr(scaleRgb(matCol, 0.72), 0.5);
      ctx.lineWidth = 1.4 * s;
      ctx.beginPath();
      ctx.ellipse(matCx, fy + 3 * s, matRx * 0.9, matRy * 0.85, 0, 0, Math.PI * 2);
      ctx.stroke();

      const shallow = Boolean(room.bowl_shallow);
      const rx = (shallow ? 33 : 22) * s;
      const ry = (shallow ? 12.5 : 9.5) * s;
      const depth = (shallow ? 7.5 : 17.5) * s;
      const cerLight = mixRgb([68, 64, 62], [240, 232, 218], L.brightness * 0.92);
      const cerBody = mixRgb([58, 52, 50], [220, 206, 188], L.brightness * 0.92);
      const rimStripe = mixRgb([66, 40, 32], [186, 110, 78], L.brightness * 0.9);

      ctx.fillStyle = "rgba(16,10,6,0.28)";
      ctx.beginPath();
      ctx.ellipse(fx, fy + depth * 0.65, rx * 1.05, ry * 0.98, 0, 0, Math.PI * 2);
      ctx.fill();

      const bodyGrad = ctx.createLinearGradient(fx - rx, fy, fx + rx, fy);
      bodyGrad.addColorStop(0, rgbStr(scaleRgb(cerBody, 0.78)));
      bodyGrad.addColorStop(0.38, rgbStr(cerLight));
      bodyGrad.addColorStop(1, rgbStr(scaleRgb(cerBody, 0.72)));
      ctx.fillStyle = bodyGrad;
      ctx.beginPath();
      ctx.ellipse(fx, fy - 1 * s, rx, ry, 0, 0, Math.PI);
      ctx.lineTo(fx - rx * (shallow ? 0.84 : 0.9), fy + depth * 0.65);
      ctx.ellipse(fx, fy + depth * 0.65, rx * (shallow ? 0.84 : 0.9), ry * 0.82, 0, Math.PI, 0, true);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = rgbStr(cerLight);
      ctx.beginPath();
      ctx.ellipse(fx, fy - 1 * s, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = rgbStr(scaleRgb(cerBody, shallow ? 0.9 : 0.74));
      ctx.beginPath();
      ctx.ellipse(fx, fy, rx * 0.86, ry * 0.78, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbStr(rimStripe);
      ctx.lineWidth = 2.0 * s;
      ctx.beginPath();
      ctx.ellipse(fx, fy - 1 * s, rx * 0.96, ry * 0.93, 0, 0, Math.PI * 2);
      ctx.stroke();

      const fill = clamp(Number.isFinite(room.food_fill) ? room.food_fill : 0, 0, 1);
      const fresh = clamp(Number.isFinite(room.food_freshness) ? room.food_freshness : 0, 0, 1);
      const kind = room.food_kind;

      if (fill > 0.015 && kind !== "None") {
        if (kind === "Wet") {
          const mr = rx * (0.38 + fill * 0.36);
          const mh = (4 + fill * 7.5) * s;
          const pateCol = mixRgb([56, 36, 26], [150, 92, 60], L.brightness * 0.92);
          const pateGrad = ctx.createRadialGradient(fx - mr * 0.25, fy - mh * 0.4, 1, fx, fy, mr * 1.15);
          pateGrad.addColorStop(0, rgbStr(scaleRgb(pateCol, 1.24)));
          pateGrad.addColorStop(0.65, rgbStr(pateCol));
          pateGrad.addColorStop(1, rgbStr(scaleRgb(pateCol, 0.72)));
          ctx.fillStyle = pateGrad;
          ctx.beginPath();
          ctx.ellipse(fx, fy + 1 * s, mr, ry * (0.36 + fill * 0.32), 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.beginPath();
          ctx.ellipse(fx, fy - mh * 0.22, mr * 0.82, mh * 0.56, 0, Math.PI, 0);
          ctx.fill();

          if (fresh > 0.25) {
            ctx.fillStyle = rgbaStr([255, 240, 224], fresh * 0.34);
            ctx.beginPath();
            ctx.ellipse(fx - mr * 0.25, fy - mh * 0.35, mr * 0.26, mh * 0.16, -0.25, 0, Math.PI * 2);
            ctx.fill();
          }
          if (fresh > 0.58) {
            ctx.strokeStyle = rgbaStr([255, 246, 232], (fresh - 0.55) * 0.52);
            ctx.lineWidth = 1.4 * s;
            for (let i = -1; i <= 1; i += 1) {
              const phase = (nowMs * 0.0014 + i * 0.9) % 1;
              const sx = fx + i * 8 * s + Math.sin(phase * 6 + i) * 3 * s;
              const sy = fy - mh - phase * 18 * s;
              ctx.beginPath();
              ctx.moveTo(sx, sy + 6 * s);
              ctx.quadraticCurveTo(sx + 3 * s, sy + 2 * s, sx - 1.5 * s, sy - 4 * s);
              ctx.stroke();
            }
          }
        } else if (kind === "DryKibble") {
          const count = Math.max(1, Math.round(fill * this._kibbleSeeds.length));
          const kibbleCol = mixRgb([44, 28, 18], [116, 72, 42], L.brightness * 0.92);
          for (let i = 0; i < count; i += 1) {
            const ks = this._kibbleSeeds[i];
            const kx = fx + ks.ox * rx * 0.64;
            const ky = fy + ks.oy * ry * 0.66 - (i / count) * fill * 3.8 * s;
            const kr = (2.2 + ks.size * 1.1) * s;
            ctx.fillStyle = rgbStr(scaleRgb(kibbleCol, 0.85 + ks.tone * 0.34));
            ctx.beginPath();
            ctx.ellipse(kx, ky, kr, kr * 0.72, ks.rot, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = rgbaStr([255, 224, 188], 0.22);
            ctx.beginPath();
            ctx.arc(kx - kr * 0.25, ky - kr * 0.2, kr * 0.28, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (kind === "Treat") {
          const tr = rx * (0.32 + fill * 0.28);
          const treatCol = mixRgb([76, 56, 48], [228, 178, 140], L.brightness * 0.94);
          ctx.fillStyle = rgbStr(treatCol);
          ctx.beginPath();
          ctx.ellipse(fx, fy, tr, ry * 0.44, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = rgbaStr([255, 238, 220], 0.55);
          ctx.lineWidth = 2.2 * s;
          ctx.beginPath();
          ctx.arc(fx, fy - 1 * s, tr * 0.45, 0.2, Math.PI * 1.55);
          ctx.stroke();
        }
      }
      ctx.restore();
    }

    _drawWaterStation(ctx, w, h, s, room, cat, L, nowMs) {
      const separated = Boolean(room.water_separated);
      const pos = separated ? ROOM_STATIONS.waterSeparated : ROOM_STATIONS.waterNear;
      const wx = w * pos.x;
      const wy = h * pos.y;
      const fill = clamp(Number.isFinite(room.water_fill) ? room.water_fill : 0, 0, 1);
      const fountain = Boolean(room.fountain_active);
      const rx = 28 * s;
      const ry = 11.5 * s;
      const depth = 13.5 * s;

      ctx.save();
      if (separated) {
        const slate = mixRgb([32, 36, 42], [92, 102, 112], L.brightness * 0.85);
        ctx.fillStyle = "rgba(16,10,6,0.22)";
        ctx.beginPath();
        ctx.ellipse(wx, wy + depth * 0.72, 46 * s, 18 * s, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = rgbStr(slate);
        ctx.beginPath();
        ctx.ellipse(wx, wy + depth * 0.62, 44 * s, 16.5 * s, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      const glaze = mixRgb([44, 58, 66], [156, 188, 198], L.brightness * 0.92);
      const bodyGrad = ctx.createLinearGradient(wx - rx, wy, wx + rx, wy);
      bodyGrad.addColorStop(0, rgbStr(scaleRgb(glaze, 0.72)));
      bodyGrad.addColorStop(0.35, rgbStr(scaleRgb(glaze, 1.14)));
      bodyGrad.addColorStop(1, rgbStr(scaleRgb(glaze, 0.68)));
      ctx.fillStyle = bodyGrad;
      ctx.beginPath();
      ctx.ellipse(wx, wy - 1 * s, rx, ry, 0, 0, Math.PI);
      ctx.lineTo(wx - rx * 0.88, wy + depth * 0.62);
      ctx.ellipse(wx, wy + depth * 0.62, rx * 0.88, ry * 0.84, 0, Math.PI, 0, true);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = rgbStr(scaleRgb(glaze, 1.1));
      ctx.beginPath();
      ctx.ellipse(wx, wy - 1 * s, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbStr(scaleRgb(glaze, 0.74));
      ctx.beginPath();
      ctx.ellipse(wx, wy, rx * 0.86, ry * 0.78, 0, 0, Math.PI * 2);
      ctx.fill();

      if (fill > 0.02) {
        const wrx = rx * (0.52 + fill * 0.32);
        const wry = ry * (0.48 + fill * 0.28);
        const waterY = wy + (1 - fill) * 3.2 * s;
        const waterCol = mixRgb([46, 74, 96], [174, 214, 232], L.brightness * 0.92);
        const wGrad = ctx.createRadialGradient(wx - wrx * 0.2, waterY - wry * 0.2, 1, wx, waterY, wrx);
        wGrad.addColorStop(0, rgbaStr(scaleRgb(waterCol, 1.18), 0.9));
        wGrad.addColorStop(1, rgbaStr(scaleRgb(waterCol, 0.8), 0.86));
        ctx.fillStyle = wGrad;
        ctx.beginPath();
        ctx.ellipse(wx, waterY, wrx, wry, 0, 0, Math.PI * 2);
        ctx.fill();

        const lapping = cat.action === "LapWater" || cat.action === "PawTapWater";
        if (fountain || lapping) {
          const speed = lapping ? 0.0028 : 0.0014;
          for (let i = 0; i < 3; i += 1) {
            const p = ((nowMs * speed + i / 3) % 1);
            ctx.strokeStyle = rgbaStr([244, 252, 255], (1 - p) * (lapping ? 0.72 : 0.48));
            ctx.lineWidth = 1.25 * s;
            ctx.beginPath();
            ctx.ellipse(wx, waterY, wrx * (0.18 + p * 0.74), wry * (0.18 + p * 0.74), 0, 0, Math.PI * 2);
            ctx.stroke();
          }
        }

        ctx.fillStyle = rgbaStr([255, 252, 246], 0.48);
        ctx.beginPath();
        ctx.ellipse(wx - wrx * 0.34, waterY - wry * 0.24, wrx * 0.24, wry * 0.16, -0.2, 0, Math.PI * 2);
        ctx.fill();

        if (fountain) {
          const domeCol = scaleRgb(glaze, 1.18);
          ctx.fillStyle = rgbStr(domeCol);
          ctx.beginPath();
          ctx.arc(wx + 6 * s, waterY - 2 * s, 7.5 * s, Math.PI, 0);
          ctx.closePath();
          ctx.fill();
          ctx.strokeStyle = rgbaStr([224, 244, 255], 0.82);
          ctx.lineWidth = 2.0 * s;
          ctx.beginPath();
          ctx.moveTo(wx + 3 * s, waterY - 8.5 * s);
          ctx.quadraticCurveTo(wx - 4 * s, waterY - 12 * s, wx - 7 * s, waterY);
          ctx.stroke();
        }
      }
      ctx.restore();
    }

    _drawFeatherWand(ctx, w, h, s, room, L, nowMs) {
      const tx = clamp(room.toy_x, 0.02, 0.98) * w;
      const ty = clamp(room.toy_y, 0.02, 0.98) * h;
      const vx = clamp(this._toyTrail.vx, -2.5, 2.5);
      const vy = clamp(this._toyTrail.vy, -2.5, 2.5);
      const sway = Math.sin(nowMs * 0.008) * 6 * s - vx * 16 * s;

      const anchorX = tx < w * 0.5 ? w * 0.02 : w * 0.98;
      const anchorY = h * 0.06;
      const tipX = lerp(anchorX, tx, 0.56);
      const tipY = Math.min(ty - 46 * s, lerp(anchorY, ty, 0.44));

      ctx.save();
      const shadowY = Math.max(h * 0.62, Math.min(h * 0.92, ty + 74 * s));
      const heightRatio = clamp(1 - (shadowY - ty) / (h * 0.55), 0.25, 1);
      ctx.fillStyle = rgbaStr([22, 14, 10], 0.2 * heightRatio);
      ctx.beginPath();
      ctx.ellipse(tx, shadowY, 16 * s * heightRatio, 5.5 * s * heightRatio, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbStr(mixRgb([62, 46, 34], [186, 148, 102], L.brightness * 0.9));
      ctx.lineWidth = 3.2 * s;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(anchorX, anchorY);
      ctx.quadraticCurveTo(lerp(anchorX, tipX, 0.55), lerp(anchorY, tipY, 0.42), tipX, tipY);
      ctx.stroke();

      ctx.strokeStyle = rgbaStr([244, 238, 226], 0.72);
      ctx.lineWidth = 1.2 * s;
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.quadraticCurveTo((tipX + tx) * 0.5 + sway * 0.7, (tipY + ty) * 0.5 + 16 * s, tx, ty);
      ctx.stroke();

      const featherAngle = Math.atan2(vy * 0.4 + 0.85, -vx * 0.8 + 0.1) + Math.sin(nowMs * 0.011) * 0.18;
      ctx.translate(tx, ty);
      ctx.rotate(featherAngle - Math.PI * 0.5);

      const feathers = [
        { rot: -0.44, len: 24 * s, wid: 5.8 * s, col: [212, 118, 72] },
        { rot: -0.14, len: 28 * s, wid: 6.4 * s, col: [72, 146, 142] },
        { rot: 0.18, len: 26 * s, wid: 5.8 * s, col: [236, 198, 128] },
        { rot: 0.46, len: 20 * s, wid: 5.0 * s, col: [188, 86, 68] },
      ];
      for (let i = 0; i < feathers.length; i += 1) {
        const f = feathers[i];
        ctx.save();
        ctx.rotate(f.rot);
        ctx.fillStyle = rgbStr(mixRgb([36, 32, 32], f.col, clamp(L.brightness * 0.95, 0.45, 1)));
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.quadraticCurveTo(f.wid, f.len * 0.45, 0, f.len);
        ctx.quadraticCurveTo(-f.wid, f.len * 0.45, 0, 0);
        ctx.fill();
        ctx.strokeStyle = rgbaStr([255, 248, 232], 0.5);
        ctx.lineWidth = 0.9 * s;
        ctx.beginPath();
        ctx.moveTo(0, 2 * s);
        ctx.lineTo(0, f.len * 0.88);
        ctx.stroke();
        ctx.restore();
      }

      ctx.fillStyle = "#dcb360";
      ctx.beginPath();
      ctx.arc(0, 0, 3.8 * s, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(255,250,235,0.72)";
      ctx.beginPath();
      ctx.arc(-1.1 * s, -1.1 * s, 1.3 * s, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    _drawAtmosphereOverlay(ctx, w, h, L) {
      if (L.nightFactor > 0.08 && !L.lampOn) {
        ctx.fillStyle = rgbaStr([14, 22, 46], L.nightFactor * 0.22);
        ctx.fillRect(0, 0, w, h);
      }
      if (L.lampOn) {
        const lx = w * 0.43;
        const ly = h * 0.36;
        const glow = ctx.createRadialGradient(lx, ly, 16, lx, ly, Math.max(w, h) * 0.72);
        glow.addColorStop(0, rgbaStr([255, 200, 122], 0.14 * L.lampGlow));
        glow.addColorStop(0.55, rgbaStr([255, 166, 86], 0.055 * L.lampGlow));
        glow.addColorStop(1, "rgba(20,14,10,0.08)");
        ctx.fillStyle = glow;
        ctx.fillRect(0, 0, w, h);
      }
      const vig = ctx.createRadialGradient(w * 0.5, h * 0.52, Math.min(w, h) * 0.34, w * 0.5, h * 0.52, Math.max(w, h) * 0.74);
      vig.addColorStop(0, "rgba(0,0,0,0)");
      vig.addColorStop(1, "rgba(14,10,8,0.22)");
      ctx.fillStyle = vig;
      ctx.fillRect(0, 0, w, h);
    }

    _computePoseRig(snapshot, w, h, s, nowMs) {
      const cat = snapshot.cat;
      const breed = snapshot.breed;
      const rootX = clamp(Number.isFinite(cat.x) ? cat.x : 0.48, 0.05, 0.95) * w;
      const rootY = clamp(Number.isFinite(cat.y) ? cat.y : 0.70, 0.25, 0.95) * h;

      const stockiness = lerp(0.84, 1.20, normalizeMorph01(breed.body_stockiness, 0.5));
      const roundness = normalizeMorph01(breed.head_roundness, 0.5);
      const earScale = normalizeScale(breed.ear_scale, 1.0, 0.75, 1.38);
      const plushness = normalizeMorph01(breed.fur_plushness, 0.5);

      const u = 64 * s;
      const dir = this._facingSmooth >= 0 ? 1 : -1;
      const speed = Math.hypot(cat.vx || 0, cat.vy || 0);
      const moving = speed > 0.008;

      const bp = Number.isFinite(cat.breathing_phase) ? cat.breathing_phase : 0;
      const breathWave = bp < 0.42
        ? Math.sin((bp / 0.42) * Math.PI * 0.5)
        : Math.cos(((bp - 0.42) / 0.58) * Math.PI * 0.5);
      const breathAmp = (cat.sleep_stage === "DeepRem" || cat.sleep_stage === "LightNrem") ? 0.058 : 0.032;
      const breathScale = 1 + breathWave * breathAmp;

      const posture = cat.posture || "Stand";
      const action = cat.action || "None";
      const tSec = nowMs * 0.001;
      const toW = (lx, ly) => ({ x: rootX + lx * dir * u, y: rootY + ly * u });

      let bodySpec;
      let headLocal;
      let headTilt = 0;
      let tailRootLocal;
      let legs = [];
      let tailInFront = false;
      let shadowRx = 1.15 * u * stockiness;
      let shadowRy = 0.26 * u;
      let shadowOx = 0;
      let bellyExposed = false;

      if (posture === "CurledBall") {
        tailInFront = true;
        bodySpec = {
          mode: "curled",
          cx: 0,
          cy: -0.34,
          rx: 0.92 * stockiness * breathScale,
          ry: 0.54 * stockiness * breathScale,
        };
        headLocal = { x: 0.34, y: -0.36 };
        headTilt = 0.28 * dir;
        tailRootLocal = { x: -0.78 * stockiness, y: -0.22 };
        shadowRx = 1.04 * u * stockiness;
        shadowRy = 0.30 * u;
      } else if (posture === "Loaf") {
        tailInFront = true;
        bodySpec = {
          mode: "loaf",
          cx: -0.05,
          cy: -0.44,
          rx: 0.98 * stockiness * breathScale,
          ry: 0.52 * stockiness * breathScale,
        };
        headLocal = { x: 0.78, y: -0.74 };
        headTilt = action === "HeadBunt" ? -0.14 * dir : 0.04 * dir;
        tailRootLocal = { x: -0.92 * stockiness, y: -0.26 };
        shadowRx = 1.08 * u * stockiness;
        shadowRy = 0.26 * u;
      } else if (posture === "Sit") {
        tailInFront = true;
        bodySpec = {
          mode: "sit",
          cx: -0.14,
          cy: -0.72,
          rx: 0.66 * stockiness * breathScale,
          ry: 0.76 * stockiness,
        };
        headLocal = { x: 0.38, y: -1.52 };
        headTilt = action === "HeadBunt" ? -0.18 * dir : 0;
        tailRootLocal = { x: -0.72 * stockiness, y: -0.18 };
        shadowRx = 0.86 * u * stockiness;
        shadowRy = 0.24 * u;
        legs = [
          { kind: "frontFar", top: { x: 0.14, y: -0.84 }, mid: { x: 0.22, y: -0.42 }, paw: { x: 0.32, y: -0.04 } },
          { kind: "frontNear", top: { x: 0.34, y: -0.82 }, mid: { x: 0.42, y: -0.40 }, paw: { x: 0.50, y: -0.02 } },
        ];
      } else if (posture === "SideSprawl") {
        bellyExposed = true;
        bodySpec = {
          mode: "sprawl",
          cx: -0.04,
          cy: -0.34,
          rx: 1.24 * stockiness * breathScale,
          ry: 0.44 * stockiness * breathScale,
        };
        headLocal = { x: 1.06, y: -0.46 };
        headTilt = 0.18 * dir;
        tailRootLocal = { x: -1.16 * stockiness, y: -0.22 };
        shadowRx = 1.38 * u * stockiness;
        shadowRy = 0.28 * u;
        legs = [
          { kind: "hindFar", top: { x: -0.72, y: -0.24 }, mid: { x: -0.96, y: -0.04 }, paw: { x: -1.14, y: 0.08 } },
          { kind: "frontFar", top: { x: 0.64, y: -0.22 }, mid: { x: 0.94, y: -0.06 }, paw: { x: 1.22, y: 0.04 } },
          { kind: "hindNear", top: { x: -0.52, y: -0.18 }, mid: { x: -0.68, y: 0.02 }, paw: { x: -0.84, y: 0.12 } },
          { kind: "frontNear", top: { x: 0.56, y: -0.16 }, mid: { x: 0.82, y: 0.02 }, paw: { x: 1.04, y: 0.12 } },
        ];
      } else if (posture === "BellyUp") {
        bellyExposed = true;
        bodySpec = {
          mode: "bellyup",
          cx: -0.02,
          cy: -0.38,
          rx: 1.18 * stockiness * breathScale,
          ry: 0.48 * stockiness * breathScale,
        };
        headLocal = { x: 1.02, y: -0.46 };
        headTilt = -0.22 * dir;
        tailRootLocal = { x: -1.12 * stockiness, y: -0.24 };
        shadowRx = 1.32 * u * stockiness;
        shadowRy = 0.28 * u;
        const wiggle = Math.sin(tSec * 2.2) * 0.05;
        legs = [
          { kind: "hindFar", top: { x: -0.68, y: -0.46 }, mid: { x: -0.82, y: -0.88 }, paw: { x: -0.66, y: -1.06 + wiggle }, bean: true },
          { kind: "frontFar", top: { x: 0.44, y: -0.52 }, mid: { x: 0.50, y: -0.94 }, paw: { x: 0.64, y: -1.04 - wiggle }, bean: true },
          { kind: "hindNear", top: { x: -0.42, y: -0.44 }, mid: { x: -0.38, y: -0.86 }, paw: { x: -0.22, y: -1.02 - wiggle }, bean: true },
          { kind: "frontNear", top: { x: 0.64, y: -0.48 }, mid: { x: 0.78, y: -0.84 }, paw: { x: 0.88, y: -0.98 + wiggle }, bean: true },
        ];
      } else if (posture === "CrouchEat") {
        const chewBob = action === "ChewDry" ? Math.sin(tSec * 14) * 0.035 : 0;
        const lickBob = (action === "LickWet" || action === "LapWater") ? Math.sin(tSec * 22) * 0.045 : 0;
        const sniffBob = action === "Sniff" ? Math.sin(tSec * 12) * 0.03 : 0;
        bodySpec = {
          mode: "crouch",
          cx: -0.14,
          cy: -0.48,
          rx: 0.94 * stockiness * breathScale,
          ry: 0.48 * stockiness,
        };
        headLocal = { x: 0.86, y: -0.36 + chewBob + lickBob + sniffBob };
        headTilt = 0.44 * dir;
        tailRootLocal = { x: -0.96 * stockiness, y: -0.34 };
        shadowRx = 1.06 * u * stockiness;
        shadowRy = 0.24 * u;
        legs = [
          { kind: "hindFar", top: { x: -0.64, y: -0.42 }, mid: { x: -0.84, y: -0.18 }, paw: { x: -0.66, y: -0.02 } },
          { kind: "frontFar", top: { x: 0.36, y: -0.42 }, mid: { x: 0.44, y: -0.18 }, paw: { x: 0.56, y: -0.02 } },
          { kind: "hindNear", top: { x: -0.46, y: -0.38 }, mid: { x: -0.66, y: -0.14 }, paw: { x: -0.48, y: 0.0 } },
          { kind: "frontNear", top: { x: 0.48, y: -0.38 }, mid: { x: 0.58, y: -0.14 }, paw: { x: 0.72, y: 0.0 } },
        ];
      } else if (posture === "CrouchStalk") {
        const wiggle = Math.sin(tSec * 11.5) * 0.055;
        bodySpec = {
          mode: "stalk",
          cx: -0.06,
          cy: -0.44,
          rx: 1.08 * stockiness,
          ry: 0.38 * stockiness,
          haunchY: -0.54 + wiggle * 0.4,
        };
        headLocal = { x: 1.02, y: -0.52 };
        headTilt = 0.14 * dir;
        tailRootLocal = { x: -1.04 * stockiness, y: -0.46 + wiggle * 0.5 };
        shadowRx = 1.18 * u * stockiness;
        shadowRy = 0.22 * u;
        legs = [
          { kind: "hindFar", top: { x: -0.74, y: -0.46 }, mid: { x: -0.96, y: -0.22 }, paw: { x: -0.74, y: -0.02 } },
          { kind: "frontFar", top: { x: 0.46, y: -0.38 }, mid: { x: 0.64, y: -0.20 }, paw: { x: 0.80, y: -0.02 } },
          { kind: "hindNear", top: { x: -0.58, y: -0.44 + wiggle * 0.4 }, mid: { x: -0.78, y: -0.18 }, paw: { x: -0.56, y: 0.0 } },
          { kind: "frontNear", top: { x: 0.58, y: -0.34 }, mid: { x: 0.74, y: -0.16 }, paw: { x: 0.92, y: 0.0 } },
        ];
      } else if (posture === "StretchBow") {
        bodySpec = {
          mode: "stretch",
          cx: -0.10,
          cy: -0.66,
          rx: 1.12 * stockiness,
          ry: 0.40 * stockiness,
        };
        headLocal = { x: 0.94, y: -0.46 };
        headTilt = 0.18 * dir;
        tailRootLocal = { x: -0.96 * stockiness, y: -1.04 };
        shadowRx = 1.36 * u * stockiness;
        shadowRy = 0.24 * u;
        legs = [
          { kind: "hindFar", top: { x: -0.82, y: -0.92 }, mid: { x: -0.96, y: -0.48 }, paw: { x: -0.84, y: -0.04 } },
          { kind: "frontFar", top: { x: 0.56, y: -0.34 }, mid: { x: 1.02, y: -0.14 }, paw: { x: 1.44, y: -0.04 } },
          { kind: "hindNear", top: { x: -0.64, y: -0.88 }, mid: { x: -0.76, y: -0.44 }, paw: { x: -0.62, y: 0.0 } },
          { kind: "frontNear", top: { x: 0.68, y: -0.28 }, mid: { x: 1.12, y: -0.08 }, paw: { x: 1.56, y: 0.0 } },
        ];
      } else if (posture === "ScratchUpright") {
        const alt = Math.sin(tSec * 11);
        bodySpec = {
          mode: "scratch",
          cx: -0.02,
          cy: -1.16,
          rx: 0.50 * stockiness,
          ry: 0.98 * stockiness,
        };
        headLocal = { x: 0.24, y: -2.08 };
        headTilt = -0.24 * dir;
        tailRootLocal = { x: -0.36 * stockiness, y: -0.42 };
        shadowRx = 0.72 * u * stockiness;
        shadowRy = 0.22 * u;
        legs = [
          { kind: "hindFar", top: { x: -0.26, y: -0.56 }, mid: { x: -0.40, y: -0.28 }, paw: { x: -0.22, y: -0.04 } },
          { kind: "frontFar", top: { x: 0.22, y: -1.72 }, mid: { x: 0.54, y: -1.96 + alt * 0.14 }, paw: { x: 0.74, y: -2.26 + alt * 0.2 } },
          { kind: "hindNear", top: { x: -0.06, y: -0.54 }, mid: { x: -0.18, y: -0.26 }, paw: { x: 0.02, y: 0.0 } },
          { kind: "frontNear", top: { x: 0.30, y: -1.68 }, mid: { x: 0.60, y: -1.86 - alt * 0.14 }, paw: { x: 0.80, y: -2.14 - alt * 0.2 } },
        ];
      } else {
        const stride = moving ? this._walkPhase : 0;
        const bob = moving ? Math.abs(Math.sin(stride)) * 0.06 : 0;
        const sFL = moving ? Math.sin(stride) : 0;
        const sFR = moving ? Math.sin(stride + Math.PI) : 0;
        const sHL = moving ? Math.sin(stride + Math.PI * 0.85) : 0;
        const sHR = moving ? Math.sin(stride + Math.PI * 1.85) : 0;
        const lift = (v) => (moving ? Math.max(0, -Math.cos(v)) * 0.16 : 0);

        bodySpec = {
          mode: "stand",
          cx: -0.06,
          cy: -0.96 - bob,
          rx: 1.04 * stockiness * breathScale,
          ry: 0.44 * stockiness,
        };
        headLocal = { x: 0.96, y: -1.32 - bob * 0.7 };
        headTilt = action === "HeadBunt" ? -0.18 * dir : action === "Sniff" ? 0.26 * dir : 0;
        tailRootLocal = { x: -0.98 * stockiness, y: -1.04 - bob * 0.5 };
        shadowRx = 1.12 * u * stockiness;
        shadowRy = 0.24 * u;
        legs = [
          {
            kind: "hindFar",
            top: { x: -0.78, y: -0.82 - bob },
            mid: { x: -0.94 + sHL * 0.22, y: -0.44 },
            paw: { x: -0.78 + sHL * 0.34, y: -0.04 - lift(stride + Math.PI * 0.85) },
          },
          {
            kind: "frontFar",
            top: { x: 0.54, y: -0.84 - bob },
            mid: { x: 0.52 + sFL * 0.22, y: -0.44 },
            paw: { x: 0.60 + sFL * 0.34, y: -0.04 - lift(stride) },
          },
          {
            kind: "hindNear",
            top: { x: -0.60, y: -0.80 - bob },
            mid: { x: -0.76 + sHR * 0.22, y: -0.42 },
            paw: { x: -0.60 + sHR * 0.34, y: 0.0 - lift(stride + Math.PI * 1.85) },
          },
          {
            kind: "frontNear",
            top: { x: 0.68, y: -0.82 - bob },
            mid: { x: 0.68 + sFR * 0.22, y: -0.42 },
            paw: { x: 0.76 + sFR * 0.34, y: 0.0 - lift(stride + Math.PI) },
          },
        ];
      }

      if (legs.length > 0) {
        const frontNear = legs.find((l) => l.kind === "frontNear");
        const frontFar = legs.find((l) => l.kind === "frontFar");
        if (action === "GroomFace" && frontNear) {
          const wash = Math.sin(tSec * 7.5);
          frontNear.mid = { x: headLocal.x - 0.12, y: headLocal.y + 0.32 };
          frontNear.paw = { x: headLocal.x + 0.08 + wash * 0.08, y: headLocal.y + 0.06 + wash * 0.1 };
          frontNear.bean = true;
        } else if (action === "BatToy" && frontNear) {
          const swipe = Math.sin(tSec * 12);
          frontNear.mid = { x: headLocal.x + 0.22, y: headLocal.y + 0.22 };
          frontNear.paw = { x: headLocal.x + 0.64 + swipe * 0.18, y: headLocal.y - 0.14 - swipe * 0.22 };
          frontNear.bean = true;
        } else if (action === "GentlePawPush" && frontNear) {
          const push = 0.5 + 0.5 * Math.sin(tSec * 6);
          frontNear.mid = { x: headLocal.x + 0.1, y: headLocal.y + 0.42 };
          frontNear.paw = { x: headLocal.x + 0.54 + push * 0.14, y: headLocal.y + 0.22 };
          frontNear.bean = true;
        } else if (action === "PawTapWater" && frontNear) {
          const tap = Math.sin(tSec * 7);
          frontNear.mid = { x: headLocal.x + 0.04, y: -0.26 };
          frontNear.paw = { x: headLocal.x + 0.38, y: -0.02 + Math.max(0, tap) * -0.14 };
        } else if (action === "Knead" && frontNear && frontFar) {
          const k = Math.sin(tSec * 5.2);
          frontNear.paw.y -= Math.max(0, k) * 0.1;
          frontFar.paw.y -= Math.max(0, -k) * 0.1;
        } else if (action === "PawBury" && frontNear) {
          const scrape = Math.sin(tSec * 9) * 0.22;
          frontNear.paw.x += scrape;
        }
      }

      const headW = toW(headLocal.x, headLocal.y);
      const bodyW = toW(bodySpec.cx, bodySpec.cy);
      const tailRootW = toW(tailRootLocal.x, tailRootLocal.y);

      const tailPts = this._computeTailPoints(
        tailRootW,
        bodyW,
        u,
        dir,
        posture,
        cat,
        stockiness,
        nowMs
      );

      const headR = (0.44 + roundness * 0.06) * u;
      const zones = this._buildHitZones(
        headW,
        bodyW,
        tailRootW,
        legs,
        toW,
        headR,
        bodySpec,
        u,
        dir,
        bellyExposed,
        posture
      );

      return {
        w,
        h,
        rootX,
        rootY,
        u,
        s,
        dir,
        stockiness,
        roundness,
        earScale,
        plushness,
        breathScale,
        posture,
        action,
        bodySpec,
        bodyW,
        headLocal,
        headW,
        headR,
        headTilt,
        tailRootW,
        tailPts,
        tailInFront,
        legs,
        toW,
        shadowRx,
        shadowRy,
        shadowOx,
        bellyExposed,
        zones,
      };
    }

    _computeTailPoints(root, bodyW, u, dir, posture, cat, stockiness, nowMs) {
      const elev = clamp(Number.isFinite(cat.tail_elevation) ? cat.tail_elevation : 0.35, -1, 1);
      const swayInput = clamp(Number.isFinite(cat.tail_sway) ? cat.tail_sway : 0, -1, 1);
      const curl = clamp(Number.isFinite(cat.tail_curl) ? cat.tail_curl : 0.3, 0, 1);
      const overstim = Number.isFinite(cat.overstim_stage) ? cat.overstim_stage : 0;
      const tSec = nowMs * 0.001;

      const pts = [];
      const segments = 9;

      if (posture === "CurledBall") {
        for (let i = 0; i < segments; i += 1) {
          const t = i / (segments - 1);
          const ang = lerp(Math.PI * 0.88, Math.PI * 0.08, t);
          const rx = (0.86 + Math.sin(t * Math.PI) * 0.08) * stockiness * u;
          const ry = 0.42 * stockiness * u;
          pts.push({
            x: bodyW.x + Math.cos(ang) * rx * dir,
            y: bodyW.y + 0.16 * u + Math.sin(ang) * ry * 0.68,
          });
        }
        return pts;
      }

      if (posture === "Loaf" || posture === "Sit") {
        const twitch = overstim >= 2 ? Math.sin(tSec * (5 + overstim * 1.4)) * (0.14 + overstim * 0.05) : Math.sin(tSec * 1.6) * 0.03;
        const endX = posture === "Sit" ? 0.72 * stockiness : 0.62 * stockiness;
        for (let i = 0; i < segments; i += 1) {
          const t = i / (segments - 1);
          const wrapX = lerp(-0.74 * stockiness, endX, t);
          const wrapY = Math.sin(t * Math.PI) * 0.17 + (posture === "Sit" ? 0.08 : 0.04);
          const tipFlick = t * t * (swayInput * 0.2 + twitch);
          pts.push({
            x: bodyW.x + wrapX * u * dir,
            y: root.y + wrapY * u - tipFlick * u,
          });
        }
        return pts;
      }

      const len = (1.62 - stockiness * 0.1) * u;
      const baseAngle = lerp(0.42, -1.46, clamp((elev + 1) * 0.5, 0, 1));
      const slapFreq = overstim >= 2 ? 5.2 + overstim * 1.4 : 1.7;
      const slapAmp = overstim >= 2 ? 0.18 + overstim * 0.07 : 0.09 + Math.abs(swayInput) * 0.18;
      const dynamicWave = Math.sin(tSec * slapFreq) * slapAmp + swayInput * 0.26;

      let cx = root.x;
      let cy = root.y;
      pts.push({ x: cx, y: cy });
      const step = len / (segments - 1);
      for (let i = 1; i < segments; i += 1) {
        const t = i / (segments - 1);
        const sCurve = Math.sin(t * Math.PI * 1.25) * (posture === "CrouchStalk" ? 0.34 : 0.18);
        const hook = elev > 0.35 ? -Math.pow(t, 2.3) * curl * 1.25 : Math.pow(t, 1.8) * curl * 0.38;
        const wave = Math.sin(t * Math.PI * 1.4 - tSec * slapFreq) * slapAmp * 0.55 * t;
        const localAng = baseAngle + hook + sCurve + dynamicWave * t + wave;
        cx += -Math.cos(localAng) * step * dir;
        cy += Math.sin(localAng) * step;
        pts.push({ x: cx, y: cy });
      }
      return pts;
    }

    _buildHitZones(headW, bodyW, tailRootW, legs, toW, headR, bodySpec, u, dir, bellyExposed, posture) {
      const rx = bodySpec.rx * u;
      const ry = bodySpec.ry * u;
      const pawZones = [];
      for (let i = 0; i < legs.length; i += 1) {
        const p = toW(legs[i].paw.x, legs[i].paw.y);
        pawZones.push({ x: p.x, y: p.y, rx: 0.28 * u, ry: 0.22 * u, rot: 0 });
      }
      if (posture === "Loaf" || posture === "CurledBall") {
        pawZones.push({ x: headW.x + 0.18 * u * dir, y: headW.y + 0.36 * u, rx: 0.28 * u, ry: 0.2 * u, rot: 0 });
      }

      return {
        chin: { x: headW.x + 0.16 * headR * dir, y: headW.y + 0.72 * headR, rx: 0.52 * headR, ry: 0.34 * headR, rot: 0 },
        cheek: { x: headW.x + 0.04 * headR * dir, y: headW.y + 0.22 * headR, rx: 0.88 * headR, ry: 0.42 * headR, rot: 0 },
        forehead: { x: headW.x - 0.04 * headR * dir, y: headW.y - 0.46 * headR, rx: 0.82 * headR, ry: 0.52 * headR, rot: 0 },
        tailBase: { x: tailRootW.x + 0.12 * u * dir, y: tailRootW.y, rx: 0.38 * u, ry: 0.36 * u, rot: 0 },
        belly: bellyExposed
          ? { x: bodyW.x + 0.05 * u * dir, y: bodyW.y + 0.06 * u, rx: rx * 0.78, ry: ry * 0.74, rot: 0 }
          : { x: bodyW.x + 0.06 * u * dir, y: bodyW.y + ry * 0.58, rx: rx * 0.64, ry: ry * 0.44, rot: 0 },
        back: { x: bodyW.x, y: bodyW.y - ry * 0.12, rx: rx * 1.06, ry: ry * 0.96, rot: 0 },
        paws: pawZones,
      };
    }

    _breedPalette(breed, L) {
      const prim = normalizeRgb(breed.primary_rgb, [212, 132, 66]);
      const sec = normalizeRgb(breed.secondary_rgb, [138, 68, 28]);
      const belly = normalizeRgb(breed.belly_rgb, [242, 224, 198]);
      const eye = normalizeRgb(breed.eye_rgb, [186, 146, 54]);
      const nose = normalizeRgb(breed.nose_rgb, [214, 146, 140]);
      const pattern = breed.coat_pattern || "MackerelTabby";

      return {
        pattern,
        primary: tintRgb(prim, L.catAmbient, 0.52),
        secondary: tintRgb(sec, L.catAmbient, 0.52),
        belly: tintRgb(belly, L.catAmbient, 0.46),
        white: tintRgb([244, 239, 231], L.catAmbient, 0.42),
        eye,
        nose: tintRgb(nose, L.catAmbient, 0.34),
        whiteSpot: clamp(Number.isFinite(breed.white_spotting) ? breed.white_spotting : 0, 0, 1),
        colorpoint: clamp(Number.isFinite(breed.colorpoint) ? breed.colorpoint : 0, 0, 1),
        agouti: clamp(Number.isFinite(breed.agouti_sheen) ? breed.agouti_sheen : 0.3, 0, 1),
      };
    }

    _drawCat(ctx, rig, snapshot, L, nowMs) {
      const pal = this._breedPalette(snapshot.breed, L);
      const cat = snapshot.cat;
      const gloss = clamp(Number.isFinite(cat.coat_gloss) ? cat.coat_gloss : 0.5, 0, 1);

      ctx.save();
      const shadowShift = L.warmth > 0.15 ? 8 * rig.s : L.lampOn ? (rig.rootX - this.width * 0.43) * 0.04 : 0;
      const shadowGrad = ctx.createRadialGradient(
        rig.rootX + shadowShift,
        rig.rootY + 2 * rig.s,
        rig.shadowRx * 0.15,
        rig.rootX + shadowShift,
        rig.rootY + 2 * rig.s,
        rig.shadowRx * 1.15
      );
      shadowGrad.addColorStop(0, "rgba(18,10,6,0.42)");
      shadowGrad.addColorStop(0.65, "rgba(18,10,6,0.18)");
      shadowGrad.addColorStop(1, "rgba(18,10,6,0)");
      ctx.fillStyle = shadowGrad;
      ctx.beginPath();
      ctx.ellipse(rig.rootX + shadowShift, rig.rootY + 3 * rig.s, rig.shadowRx * 1.15, rig.shadowRy * 1.12, 0, 0, Math.PI * 2);
      ctx.fill();

      if (!rig.tailInFront) {
        this._drawTail(ctx, rig, pal, cat, L);
      }

      for (let i = 0; i < rig.legs.length; i += 1) {
        const leg = rig.legs[i];
        if (leg.kind === "hindFar" || leg.kind === "frontFar") {
          this._drawLeg(ctx, rig, leg, pal, L, true);
        }
      }

      this._drawTorso(ctx, rig, pal, cat, L, gloss, nowMs);

      if (rig.posture === "Loaf" || rig.posture === "CurledBall") {
        this._drawTuckedPaws(ctx, rig, pal, L);
      }

      for (let i = 0; i < rig.legs.length; i += 1) {
        const leg = rig.legs[i];
        if (leg.kind === "hindNear" || leg.kind === "frontNear") {
          this._drawLeg(ctx, rig, leg, pal, L, false);
        }
      }

      if (rig.posture !== "CurledBall") {
        this._drawNeck(ctx, rig, pal, L);
      }

      if (rig.tailInFront) {
        this._drawTail(ctx, rig, pal, cat, L);
      }

      this._drawHead(ctx, rig, pal, snapshot, L, nowMs);

      this._drawCatSunbeamWash(ctx, rig, snapshot.time, L);

      if (Array.isArray(cat.fur_strokes) && cat.fur_strokes.length > 0) {
        this._drawFurStrokes(ctx, rig, cat.fur_strokes, L);
      }
      ctx.restore();
    }

    _drawNeck(ctx, rig, pal, L) {
      const rx = rig.bodySpec.rx * rig.u;
      const ry = rig.bodySpec.ry * rig.u;
      const shoulderX = rig.bodyW.x + rx * 0.48 * rig.dir;
      const shoulderY = rig.bodyW.y - ry * 0.24;
      const hx = rig.headW.x - rig.headR * 0.16 * rig.dir;
      const hy = rig.headW.y + rig.headR * 0.36;
      const dx = hx - shoulderX;
      const dy = hy - shoulderY;
      const len = Math.hypot(dx, dy);
      if (len < 1) return;

      const neckW = (0.34 + rig.stockiness * 0.12 + rig.plushness * 0.08) * rig.u;
      const baseCol = pal.pattern === "Calico" ? pal.white : pal.primary;
      const chestCol = pal.pattern === "Tuxedo"
        ? pal.white
        : pal.pattern === "SolidBlack"
          ? scaleRgb(pal.primary, 1.12)
          : pal.belly;

      ctx.save();
      const grad = ctx.createLinearGradient(shoulderX, shoulderY, hx, hy);
      grad.addColorStop(0, rgbStr(baseCol));
      grad.addColorStop(0.65, rgbStr(mixRgb(baseCol, chestCol, pal.pattern === "Tuxedo" ? 0.65 : 0.22)));
      grad.addColorStop(1, rgbStr(baseCol));
      ctx.strokeStyle = grad;
      ctx.lineWidth = neckW;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(shoulderX, shoulderY);
      ctx.lineTo(hx, hy);
      ctx.stroke();

      if (pal.pattern === "Tuxedo") {
        ctx.fillStyle = rgbStr(pal.white);
        ctx.beginPath();
        ctx.ellipse(
          lerp(shoulderX, hx, 0.45) + 0.12 * rig.u * rig.dir,
          lerp(shoulderY, hy, 0.45) + 0.08 * rig.u,
          neckW * 0.36,
          neckW * 0.44,
          0,
          0,
          Math.PI * 2
        );
        ctx.fill();
      } else if (pal.pattern === "RussianBlue") {
        ctx.strokeStyle = rgbaStr([224, 236, 248], 0.26);
        ctx.lineWidth = 2.0 * rig.s;
        ctx.beginPath();
        ctx.moveTo(shoulderX - 0.1 * rig.u * rig.dir, shoulderY - neckW * 0.36);
        ctx.lineTo(hx - 0.1 * rig.u * rig.dir, hy - neckW * 0.34);
        ctx.stroke();
      }
      ctx.restore();
    }

    _drawTuckedPaws(ctx, rig, pal, L) {
      const pawCol = (pal.pattern === "Tuxedo" || pal.pattern === "Calico")
        ? pal.white
        : pal.pattern === "Colorpoint"
          ? pal.secondary
          : scaleRgb(pal.primary, 0.94);

      ctx.save();
      if (rig.posture === "Loaf") {
        const px = rig.bodyW.x + rig.bodySpec.rx * 0.52 * rig.u * rig.dir;
        const py = rig.rootY - 0.07 * rig.u;
        ctx.fillStyle = rgbStr(scaleRgb(pawCol, 0.88));
        ctx.beginPath();
        ctx.ellipse(px - 0.12 * rig.u * rig.dir, py, 0.22 * rig.u, 0.10 * rig.u, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = rgbStr(pawCol);
        ctx.beginPath();
        ctx.ellipse(px + 0.08 * rig.u * rig.dir, py + 0.02 * rig.u, 0.22 * rig.u, 0.10 * rig.u, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = rgbaStr(scaleRgb(pawCol, 0.62), 0.55);
        ctx.lineWidth = 1.1 * rig.s;
        ctx.beginPath();
        ctx.moveTo(px - 0.02 * rig.u * rig.dir, py - 0.05 * rig.u);
        ctx.lineTo(px - 0.02 * rig.u * rig.dir, py + 0.09 * rig.u);
        ctx.stroke();
      } else {
        const px = rig.headW.x + 0.18 * rig.u * rig.dir;
        const py = rig.headW.y + 0.28 * rig.u;
        ctx.fillStyle = rgbStr(pawCol);
        ctx.beginPath();
        ctx.ellipse(px, py, 0.20 * rig.u, 0.11 * rig.u, 0.18 * rig.dir, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = rgbaStr(L.rimColor, 0.28 * L.rimStrength);
        ctx.lineWidth = 1.1 * rig.s;
        ctx.stroke();
      }
      ctx.restore();
    }

    _drawCatSunbeamWash(ctx, rig, time, L) {
      if (L.warmth <= 0.08) return;
      const sx = clamp(Number.isFinite(time.sunbeam_x) ? time.sunbeam_x : 0.48, 0.18, 0.84);
      const sy = clamp(Number.isFinite(time.sunbeam_y) ? time.sunbeam_y : 0.70, 0.56, 0.84);
      const sw = clamp(Number.isFinite(time.sunbeam_w) ? time.sunbeam_w : 0.24, 0.10, 0.44);
      const sh = clamp(Number.isFinite(time.sunbeam_h) ? time.sunbeam_h : 0.18, 0.08, 0.32);
      const catNx = rig.rootX / Math.max(1, rig.w);
      const catNy = rig.rootY / Math.max(1, rig.h);
      const dx = (catNx - sx) / (sw * 0.65);
      const dy = (catNy - sy) / (sh * 0.72);
      const distSq = dx * dx + dy * dy;
      const inSun = clamp(1 - distSq * 0.72, 0, 1);
      if (inSun <= 0.04) return;

      ctx.save();
      ctx.globalCompositeOperation = "screen";
      const washR = rig.u * 1.45;
      const wash = ctx.createRadialGradient(
        rig.bodyW.x - 0.15 * rig.u * rig.dir,
        rig.bodyW.y - 0.35 * rig.u,
        4,
        rig.bodyW.x,
        rig.bodyW.y - 0.2 * rig.u,
        washR
      );
      wash.addColorStop(0, rgbaStr(L.sunbeamRgb, 0.24 * L.warmth * inSun));
      wash.addColorStop(0.58, rgbaStr(L.sunbeamRgb, 0.09 * L.warmth * inSun));
      wash.addColorStop(1, "rgba(255,235,190,0)");
      ctx.fillStyle = wash;
      ctx.beginPath();
      ctx.arc(rig.bodyW.x, rig.bodyW.y - 0.2 * rig.u, washR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    _drawTail(ctx, rig, pal, cat, L) {
      const pts = rig.tailPts;
      if (!pts || pts.length < 3) return;
      const puff = clamp(Number.isFinite(cat.tail_puff) ? cat.tail_puff : 0, 0, 1);
      const baseW = (0.165 + rig.plushness * 0.065 + (rig.stockiness - 1) * 0.03) * rig.u * (1 + puff * 0.65);
      const tipW = baseW * (pal.pattern === "Colorpoint" ? 0.36 : 0.48);

      const leftPts = [];
      const rightPts = [];
      for (let i = 0; i < pts.length; i += 1) {
        const prev = pts[Math.max(0, i - 1)];
        const next = pts[Math.min(pts.length - 1, i + 1)];
        const tx = next.x - prev.x;
        const ty = next.y - prev.y;
        const d = Math.hypot(tx, ty) || 1;
        const nx = -ty / d;
        const ny = tx / d;
        const t = i / (pts.length - 1);
        const rad = lerp(baseW, tipW, Math.pow(t, 0.9)) * (1 + Math.sin(t * Math.PI) * puff * 0.28);
        leftPts.push({ x: pts[i].x + nx * rad, y: pts[i].y + ny * rad });
        rightPts.push({ x: pts[i].x - nx * rad, y: pts[i].y - ny * rad });
      }

      const traceTail = () => {
        ctx.beginPath();
        ctx.moveTo(leftPts[0].x, leftPts[0].y);
        for (let i = 1; i < leftPts.length - 1; i += 1) {
          const mx = (leftPts[i].x + leftPts[i + 1].x) * 0.5;
          const my = (leftPts[i].y + leftPts[i + 1].y) * 0.5;
          ctx.quadraticCurveTo(leftPts[i].x, leftPts[i].y, mx, my);
        }
        ctx.lineTo(leftPts[leftPts.length - 1].x, leftPts[leftPts.length - 1].y);
        const tip = pts[pts.length - 1];
        const prev = pts[pts.length - 2];
        const ang = Math.atan2(tip.y - prev.y, tip.x - prev.x);
        ctx.arc(tip.x, tip.y, tipW, ang - Math.PI * 0.5, ang + Math.PI * 0.5);
        for (let i = rightPts.length - 2; i >= 1; i -= 1) {
          const mx = (rightPts[i].x + rightPts[i - 1].x) * 0.5;
          const my = (rightPts[i].y + rightPts[i - 1].y) * 0.5;
          ctx.quadraticCurveTo(rightPts[i].x, rightPts[i].y, mx, my);
        }
        ctx.lineTo(rightPts[0].x, rightPts[0].y);
        ctx.closePath();
      };

      ctx.save();
      traceTail();
      ctx.clip();

      const p0 = pts[0];
      const pEnd = pts[pts.length - 1];
      const tGrad = ctx.createLinearGradient(p0.x, p0.y, pEnd.x, pEnd.y);
      const rootCol = pal.pattern === "Calico" ? pal.white : pal.primary;
      const tipCol = pal.pattern === "Colorpoint"
        ? pal.secondary
        : pal.pattern === "Calico"
          ? pal.secondary
          : pal.pattern === "Tuxedo" && pal.whiteSpot > 0.48
            ? pal.white
            : scaleRgb(pal.primary, 0.84);
      tGrad.addColorStop(0, rgbStr(rootCol));
      tGrad.addColorStop(0.55, rgbStr(mixRgb(rootCol, tipCol, 0.52)));
      tGrad.addColorStop(1, rgbStr(tipCol));
      ctx.fillStyle = tGrad;
      ctx.fill();

      if (pal.pattern === "MackerelTabby" || pal.pattern === "ClassicTabby") {
        ctx.strokeStyle = rgbaStr(pal.secondary, 0.72);
        ctx.lineWidth = baseW * 0.54;
        for (let i = 1; i < pts.length; i += 1) {
          const p = pts[i];
          const prev = pts[i - 1];
          const ang = Math.atan2(p.y - prev.y, p.x - prev.x) + Math.PI * 0.5;
          ctx.beginPath();
          ctx.moveTo(p.x - Math.cos(ang) * baseW * 1.4, p.y - Math.sin(ang) * baseW * 1.4);
          ctx.lineTo(p.x + Math.cos(ang) * baseW * 1.4, p.y + Math.sin(ang) * baseW * 1.4);
          ctx.stroke();
        }
      } else if (pal.pattern === "Calico") {
        const idxA = Math.min(pts.length - 1, 2);
        const idxB = Math.min(pts.length - 1, 5);
        const idxC = Math.min(pts.length - 1, 7);
        const g1 = ctx.createRadialGradient(pts[idxA].x, pts[idxA].y, 1, pts[idxA].x, pts[idxA].y, baseW * 2.1);
        g1.addColorStop(0, rgbStr(pal.primary));
        g1.addColorStop(0.75, rgbaStr(pal.primary, 0.85));
        g1.addColorStop(1, rgbaStr(pal.primary, 0));
        ctx.fillStyle = g1;
        ctx.fillRect(pts[idxA].x - baseW * 2.4, pts[idxA].y - baseW * 2.4, baseW * 4.8, baseW * 4.8);

        const g2 = ctx.createRadialGradient(pts[idxB].x, pts[idxB].y, 1, pts[idxB].x, pts[idxB].y, baseW * 1.9);
        g2.addColorStop(0, rgbStr(pal.secondary));
        g2.addColorStop(0.75, rgbaStr(pal.secondary, 0.85));
        g2.addColorStop(1, rgbaStr(pal.secondary, 0));
        ctx.fillStyle = g2;
        ctx.fillRect(pts[idxB].x - baseW * 2.2, pts[idxB].y - baseW * 2.2, baseW * 4.4, baseW * 4.4);

        const g3 = ctx.createRadialGradient(pts[idxC].x, pts[idxC].y, 1, pts[idxC].x, pts[idxC].y, baseW * 1.6);
        g3.addColorStop(0, rgbStr(pal.primary));
        g3.addColorStop(0.72, rgbaStr(pal.primary, 0.8));
        g3.addColorStop(1, rgbaStr(pal.primary, 0));
        ctx.fillStyle = g3;
        ctx.fillRect(pts[idxC].x - baseW * 2, pts[idxC].y - baseW * 2, baseW * 4, baseW * 4);
      } else if (pal.pattern === "RussianBlue") {
        ctx.strokeStyle = rgbaStr([224, 236, 248], 0.44);
        ctx.lineWidth = 2.4 * rig.s;
        ctx.beginPath();
        ctx.moveTo(leftPts[0].x, leftPts[0].y);
        for (let i = 1; i < leftPts.length; i += 1) ctx.lineTo(leftPts[i].x, leftPts[i].y);
        ctx.stroke();
      }

      ctx.strokeStyle = rgbaStr(L.rimColor, 0.3 * L.rimStrength);
      ctx.lineWidth = 1.9 * rig.s;
      ctx.beginPath();
      ctx.moveTo(leftPts[0].x, leftPts[0].y);
      for (let i = 1; i < leftPts.length; i += 1) ctx.lineTo(leftPts[i].x, leftPts[i].y);
      ctx.stroke();
      ctx.restore();

      if (puff > 0.25) {
        ctx.save();
        ctx.strokeStyle = rgbaStr(scaleRgb(pal.primary, 1.06), 0.45 * puff);
        ctx.lineWidth = 1.4 * rig.s;
        ctx.lineCap = "round";
        const tuftLen = (3.5 + puff * 6.0) * rig.s;
        for (let i = 1; i < pts.length - 1; i += 1) {
          const prev = pts[i - 1];
          const next = pts[i + 1];
          const td = Math.hypot(next.x - prev.x, next.y - prev.y) || 1;
          const tx = (next.x - prev.x) / td;
          const ty = (next.y - prev.y) / td;
          const lp = leftPts[i];
          const rp = rightPts[i];
          const p = pts[i];
          const nd = Math.hypot(lp.x - p.x, lp.y - p.y) || 1;
          const nx = (lp.x - p.x) / nd;
          const ny = (lp.y - p.y) / nd;
          ctx.beginPath();
          ctx.moveTo(lp.x, lp.y);
          ctx.lineTo(lp.x + (nx * 0.45 + tx * 0.85) * tuftLen, lp.y + (ny * 0.45 + ty * 0.85) * tuftLen);
          ctx.moveTo(rp.x, rp.y);
          ctx.lineTo(rp.x + (-nx * 0.45 + tx * 0.85) * tuftLen, rp.y + (-ny * 0.45 + ty * 0.85) * tuftLen);
          ctx.stroke();
        }
        ctx.restore();
      }
    }

    _drawLeg(ctx, rig, leg, pal, L, isFar) {
      const top = rig.toW(leg.top.x, leg.top.y);
      const mid = rig.toW(leg.mid.x, leg.mid.y);
      const paw = rig.toW(leg.paw.x, leg.paw.y);
      const isHind = leg.kind === "hindFar" || leg.kind === "hindNear";
      const shade = isFar ? 0.82 : 1.0;

      const baseCol = pal.pattern === "Calico"
        ? pal.white
        : scaleRgb(pal.primary, shade);
      const pawCol = (pal.pattern === "Tuxedo" || (pal.pattern === "Calico" && pal.whiteSpot > 0.25))
        ? scaleRgb(pal.white, isFar ? 0.88 : 1.0)
        : pal.pattern === "Colorpoint"
          ? scaleRgb(pal.secondary, shade)
          : baseCol;

      const upperW = (isHind ? 0.34 : 0.24) * rig.stockiness * rig.u;
      const lowerW = (isHind ? 0.19 : 0.17) * rig.stockiness * rig.u;

      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";

      ctx.strokeStyle = rgbStr(baseCol);
      ctx.lineWidth = upperW;
      ctx.beginPath();
      ctx.moveTo(top.x, top.y);
      ctx.quadraticCurveTo((top.x + mid.x) * 0.5 - (isHind ? 0.08 : 0.03) * rig.u * rig.dir, (top.y + mid.y) * 0.5, mid.x, mid.y);
      ctx.stroke();

      const legGrad = ctx.createLinearGradient(mid.x, mid.y, paw.x, paw.y);
      legGrad.addColorStop(0, rgbStr(baseCol));
      legGrad.addColorStop(0.55, rgbStr(mixRgb(baseCol, pawCol, pal.pattern === "Colorpoint" ? 0.82 : 0.25)));
      legGrad.addColorStop(1, rgbStr(pawCol));
      ctx.strokeStyle = legGrad;
      ctx.lineWidth = lowerW;
      ctx.beginPath();
      ctx.moveTo(mid.x, mid.y);
      ctx.lineTo(paw.x, paw.y);
      ctx.stroke();

      if ((pal.pattern === "MackerelTabby" || pal.pattern === "ClassicTabby") && !isFar) {
        ctx.strokeStyle = rgbaStr(pal.secondary, 0.52);
        ctx.lineWidth = 2.4 * rig.s;
        for (let i = 1; i <= 3; i += 1) {
          const t = i * 0.25;
          const bx = lerp(mid.x, paw.x, t);
          const by = lerp(mid.y, paw.y, t);
          ctx.beginPath();
          ctx.moveTo(bx - lowerW * 0.42, by);
          ctx.lineTo(bx + lowerW * 0.42, by);
          ctx.stroke();
        }
      }

      const pawRx = (0.16 + rig.plushness * 0.03) * rig.u;
      const pawRy = 0.105 * rig.u;
      ctx.fillStyle = rgbStr(pawCol);
      ctx.beginPath();
      ctx.ellipse(paw.x + (leg.bean ? 0 : 0.05 * rig.u * rig.dir), paw.y, pawRx, pawRy, 0, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = rgbaStr(scaleRgb(pawCol, 0.62), 0.55);
      ctx.lineWidth = 1.0 * rig.s;
      const toeDir = rig.dir;
      ctx.beginPath();
      ctx.moveTo(paw.x + 0.06 * rig.u * toeDir, paw.y + pawRy * 0.1);
      ctx.lineTo(paw.x + 0.11 * rig.u * toeDir, paw.y + pawRy * 0.78);
      ctx.moveTo(paw.x + 0.12 * rig.u * toeDir, paw.y);
      ctx.lineTo(paw.x + 0.17 * rig.u * toeDir, paw.y + pawRy * 0.65);
      ctx.stroke();

      if (leg.bean) {
        const beanCol = (pal.pattern === "Tuxedo" || pal.pattern === "Calico")
          ? pal.nose
          : scaleRgb(pal.secondary, 0.78);
        ctx.fillStyle = rgbStr(beanCol);
        ctx.beginPath();
        ctx.ellipse(paw.x, paw.y + 1 * rig.s, 4.2 * rig.s, 3.2 * rig.s, 0, 0, Math.PI * 2);
        ctx.fill();
        for (let t = -1; t <= 1; t += 1) {
          ctx.beginPath();
          ctx.arc(paw.x + t * 3.4 * rig.s, paw.y - 3.6 * rig.s, 1.8 * rig.s, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    }

    _traceTorsoPath(ctx, rig) {
      const b = rig.bodySpec;
      const cx = rig.bodyW.x;
      const cy = rig.bodyW.y;
      const rx = b.rx * rig.u;
      const ry = b.ry * rig.u;
      const d = rig.dir;

      ctx.beginPath();
      if (b.mode === "curled") {
        ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      } else if (b.mode === "loaf") {
        ctx.moveTo(cx - rx * 0.98 * d, cy + ry * 0.56);
        ctx.bezierCurveTo(
          cx - rx * 1.04 * d, cy - ry * 0.76,
          cx - rx * 0.25 * d, cy - ry * 1.12,
          cx + rx * 0.44 * d, cy - ry * 0.92
        );
        ctx.bezierCurveTo(
          cx + rx * 1.05 * d, cy - ry * 0.66,
          cx + rx * 1.06 * d, cy + ry * 0.54,
          cx + rx * 0.72 * d, cy + ry * 0.84
        );
        ctx.bezierCurveTo(
          cx + rx * 0.16 * d, cy + ry * 0.92,
          cx - rx * 0.68 * d, cy + ry * 0.9,
          cx - rx * 0.98 * d, cy + ry * 0.56
        );
        ctx.closePath();
      } else if (b.mode === "sit") {
        ctx.moveTo(cx - rx * 0.95 * d, cy + ry * 0.94);
        ctx.bezierCurveTo(
          cx - rx * 1.12 * d, cy + ry * 0.12,
          cx - rx * 0.64 * d, cy - ry * 0.98,
          cx + rx * 0.34 * d, cy - ry * 0.96
        );
        ctx.bezierCurveTo(
          cx + rx * 0.96 * d, cy - ry * 0.74,
          cx + rx * 0.92 * d, cy + ry * 0.42,
          cx + rx * 0.68 * d, cy + ry * 0.92
        );
        ctx.bezierCurveTo(
          cx + rx * 0.18 * d, cy + ry * 1.04,
          cx - rx * 0.58 * d, cy + ry * 1.04,
          cx - rx * 0.95 * d, cy + ry * 0.94
        );
        ctx.closePath();
      } else if (b.mode === "stretch") {
        ctx.moveTo(cx - rx * 0.92 * d, cy - ry * 0.78);
        ctx.bezierCurveTo(
          cx - rx * 0.42 * d, cy - ry * 1.18,
          cx + rx * 0.28 * d, cy - ry * 0.14,
          cx + rx * 0.94 * d, cy + ry * 0.44
        );
        ctx.bezierCurveTo(
          cx + rx * 0.96 * d, cy + ry * 1.02,
          cx + rx * 0.18 * d, cy + ry * 0.96,
          cx - rx * 0.54 * d, cy + ry * 0.36
        );
        ctx.bezierCurveTo(
          cx - rx * 1.06 * d, cy + ry * 0.04,
          cx - rx * 1.08 * d, cy - ry * 0.48,
          cx - rx * 0.92 * d, cy - ry * 0.78
        );
        ctx.closePath();
      } else if (b.mode === "scratch") {
        ctx.ellipse(cx, cy, rx, ry, 0.22 * d, 0, Math.PI * 2);
      } else {
        ctx.moveTo(cx - rx * 0.98 * d, cy + ry * 0.1);
        ctx.bezierCurveTo(
          cx - rx * 1.02 * d, cy - ry * 0.92,
          cx - rx * 0.22 * d, cy - ry * 1.06,
          cx + rx * 0.42 * d, cy - ry * 0.96
        );
        ctx.bezierCurveTo(
          cx + rx * 1.06 * d, cy - ry * 0.84,
          cx + rx * 1.12 * d, cy + ry * 0.38,
          cx + rx * 0.74 * d, cy + ry * 0.84
        );
        ctx.bezierCurveTo(
          cx + rx * 0.16 * d, cy + ry * 1.08,
          cx - rx * 0.58 * d, cy + ry * 1.02,
          cx - rx * 0.98 * d, cy + ry * 0.1
        );
        ctx.closePath();
      }
    }

    _drawTorso(ctx, rig, pal, cat, L, gloss, nowMs) {
      const cx = rig.bodyW.x;
      const cy = rig.bodyW.y;
      const rx = rig.bodySpec.rx * rig.u;
      const ry = rig.bodySpec.ry * rig.u;
      const d = rig.dir;

      ctx.save();
      this._traceTorsoPath(ctx, rig);
      ctx.clip();

      const baseCol = pal.pattern === "Calico" ? pal.white : pal.primary;
      const bodyGrad = ctx.createLinearGradient(cx, cy - ry * 1.1, cx, cy + ry * 1.1);
      bodyGrad.addColorStop(0, rgbStr(scaleRgb(baseCol, pal.pattern === "SolidBlack" ? 1.45 : 1.12)));
      bodyGrad.addColorStop(0.55, rgbStr(baseCol));
      bodyGrad.addColorStop(1, rgbStr(scaleRgb(baseCol, 0.74)));
      ctx.fillStyle = bodyGrad;
      ctx.fillRect(cx - rx * 1.4, cy - ry * 1.4, rx * 2.8, ry * 2.8);

      const bellyAlpha = rig.bellyExposed ? 0.92 : (pal.pattern === "SolidBlack" ? 0.18 : 0.76);
      const bellyGrad = ctx.createRadialGradient(
        cx + 0.12 * rx * d,
        rig.bellyExposed ? cy - ry * 0.08 : cy + ry * 0.62,
        ry * 0.12,
        cx + 0.12 * rx * d,
        rig.bellyExposed ? cy : cy + ry * 0.66,
        rx * (rig.bellyExposed ? 0.85 : 0.72)
      );
      bellyGrad.addColorStop(0, rgbaStr(pal.belly, bellyAlpha));
      bellyGrad.addColorStop(1, rgbaStr(pal.belly, 0));
      ctx.fillStyle = bellyGrad;
      ctx.fillRect(cx - rx * 1.4, cy - ry * 1.4, rx * 2.8, ry * 2.8);

      this._drawTorsoCoatPattern(ctx, rig, pal, L);

      if (this._grainPattern) {
        ctx.save();
        ctx.globalAlpha = 0.24 + rig.plushness * 0.22;
        ctx.fillStyle = this._grainPattern;
        ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
        ctx.restore();
      }

      const ripple = clamp(Number.isFinite(cat.back_skin_ripple) ? cat.back_skin_ripple : 0, 0, 1);
      if (ripple > 0.04) {
        const tSec = nowMs * 0.001;
        ctx.strokeStyle = rgbaStr(L.rimColor, ripple * 0.45);
        ctx.lineWidth = 2.4 * rig.s;
        for (let i = 0; i < 3; i += 1) {
          const waveX = cx + ((tSec * 2.8 + i * 0.33) % 1 - 0.5) * rx * 1.4 * d;
          ctx.beginPath();
          ctx.arc(waveX, cy - ry * 0.55, 11 * rig.s, Math.PI * 0.9, Math.PI * 1.9);
          ctx.stroke();
        }
      }

      if (pal.pattern === "RussianBlue") {
        const sheenGrad = ctx.createLinearGradient(cx, cy - ry, cx, cy + ry * 0.3);
        sheenGrad.addColorStop(0, rgbaStr([228, 240, 252], 0.44 + pal.agouti * 0.2));
        sheenGrad.addColorStop(0.28, rgbaStr([210, 224, 240], 0.12));
        sheenGrad.addColorStop(1, "rgba(210,224,240,0)");
        ctx.fillStyle = sheenGrad;
        ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
      }

      const glossStrength = (0.14 + gloss * 0.26) * (pal.pattern === "SolidBlack" ? 1.45 : 1.0);
      const glossGrad = ctx.createRadialGradient(
        cx + rx * 0.18 * d,
        cy - ry * 0.48,
        2,
        cx + rx * 0.18 * d,
        cy - ry * 0.42,
        rx * 0.72
      );
      glossGrad.addColorStop(0, rgbaStr(L.rimColor, glossStrength * L.rimStrength));
      glossGrad.addColorStop(1, "rgba(255,244,224,0)");
      ctx.fillStyle = glossGrad;
      ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
      ctx.restore();

      ctx.save();
      this._traceTorsoPath(ctx, rig);
      ctx.strokeStyle = rgbaStr(L.rimColor, 0.36 * L.rimStrength);
      ctx.lineWidth = (1.6 + rig.plushness * 1.1) * rig.s;
      ctx.stroke();

      if (rig.plushness > 0.25) {
        this._drawSilhouetteTufts(ctx, rig, pal.pattern === "Calico" ? pal.white : pal.primary);
      }
      ctx.restore();
    }

    _drawTorsoCoatPattern(ctx, rig, pal, L) {
      const cx = rig.bodyW.x;
      const cy = rig.bodyW.y;
      const rx = rig.bodySpec.rx * rig.u;
      const ry = rig.bodySpec.ry * rig.u;
      const d = rig.dir;

      if (pal.pattern === "MackerelTabby") {
        ctx.fillStyle = rgbaStr(pal.secondary, 0.62);
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.06 * d, cy - ry * 0.84, rx * 0.86, ry * 0.24, 0, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = rgbaStr(pal.secondary, 0.68);
        ctx.lineCap = "round";
        for (let i = -3; i <= 3; i += 1) {
          const sx = cx + i * rx * 0.22 * d;
          ctx.lineWidth = (3.4 + (i % 2 === 0 ? 1.4 : 0)) * rig.s;
          ctx.beginPath();
          ctx.moveTo(sx, cy - ry * 0.92);
          ctx.quadraticCurveTo(sx - 6 * rig.s * d, cy - ry * 0.1, sx + 3 * rig.s * d, cy + ry * 0.62);
          ctx.stroke();
        }
      } else if (pal.pattern === "ClassicTabby") {
        ctx.fillStyle = rgbaStr(pal.secondary, 0.66);
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.04 * d, cy - ry * 0.82, rx * 0.9, ry * 0.28, 0, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = rgbaStr(pal.secondary, 0.72);
        ctx.lineWidth = 5.2 * rig.s;
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.12 * d, cy - ry * 0.04, rx * 0.44, ry * 0.48, -0.18 * d, 0, Math.PI * 2);
        ctx.stroke();
        ctx.lineWidth = 3.8 * rig.s;
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.1 * d, cy - ry * 0.02, rx * 0.22, ry * 0.24, -0.18 * d, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = rgbaStr(pal.secondary, 0.66);
        ctx.beginPath();
        ctx.ellipse(cx + rx * 0.46 * d, cy - ry * 0.34, rx * 0.22, ry * 0.34, 0.3 * d, 0, Math.PI * 2);
        ctx.fill();
      } else if (pal.pattern === "Tuxedo") {
        const bibScale = 0.68 + pal.whiteSpot * 0.55;
        ctx.fillStyle = rgbStr(pal.white);
        ctx.beginPath();
        ctx.ellipse(cx + rx * 0.66 * d, cy + ry * 0.14, rx * 0.34 * bibScale, ry * 0.54 * bibScale, -0.22 * d, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.ellipse(cx + rx * 0.16 * d, cy + ry * 0.82, rx * 0.48 * bibScale, ry * 0.26 * bibScale, 0, 0, Math.PI * 2);
        ctx.fill();
      } else if (pal.pattern === "Calico") {
        ctx.fillStyle = rgbStr(pal.primary);
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.36 * d, cy - ry * 0.38, rx * 0.46, ry * 0.52, -0.24 * d, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.ellipse(cx + rx * 0.38 * d, cy - ry * 0.22, rx * 0.34, ry * 0.42, 0.32 * d, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = rgbStr(pal.secondary);
        ctx.beginPath();
        ctx.ellipse(cx + rx * 0.04 * d, cy - ry * 0.56, rx * 0.36, ry * 0.44, 0.16 * d, 0, Math.PI * 2);
        ctx.fill();
        ctx.beginPath();
        ctx.ellipse(cx - rx * 0.62 * d, cy - ry * 0.06, rx * 0.28, ry * 0.38, -0.3 * d, 0, Math.PI * 2);
        ctx.fill();
      } else if (pal.pattern === "SolidBlack") {
        if (L.warmth > 0.22) {
          ctx.fillStyle = rgbaStr([88, 52, 32], L.warmth * 0.32);
          ctx.beginPath();
          ctx.ellipse(cx + rx * 0.08 * d, cy - ry * 0.26, rx * 0.68, ry * 0.46, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.strokeStyle = rgbaStr([36, 22, 16], L.warmth * 0.3);
          ctx.lineWidth = 3.2 * rig.s;
          for (let i = -2; i <= 2; i += 1) {
            ctx.beginPath();
            ctx.moveTo(cx + i * rx * 0.24 * d, cy - ry * 0.8);
            ctx.lineTo(cx + i * rx * 0.24 * d, cy + ry * 0.2);
            ctx.stroke();
          }
        }
      } else if (pal.pattern === "Colorpoint") {
        const ptGrad = ctx.createRadialGradient(cx, cy - ry * 0.1, rx * 0.25, cx, cy, rx * 1.15);
        ptGrad.addColorStop(0, "rgba(0,0,0,0)");
        ptGrad.addColorStop(0.75, rgbaStr(pal.secondary, 0.14 * (0.4 + pal.colorpoint * 0.6)));
        ptGrad.addColorStop(1, rgbaStr(pal.secondary, 0.48 * (0.4 + pal.colorpoint * 0.6)));
        ctx.fillStyle = ptGrad;
        ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
      } else if (pal.pattern === "SolidPlush") {
        const plushShade = ctx.createRadialGradient(cx + rx * 0.1 * d, cy - ry * 0.35, 4, cx, cy, rx * 1.1);
        plushShade.addColorStop(0, rgbaStr(scaleRgb(pal.primary, 1.18), 0.45));
        plushShade.addColorStop(1, rgbaStr(scaleRgb(pal.primary, 0.78), 0.38));
        ctx.fillStyle = plushShade;
        ctx.fillRect(cx - rx * 1.3, cy - ry * 1.3, rx * 2.6, ry * 2.6);
      }
    }

    _drawSilhouetteTufts(ctx, rig, col) {
      const plush = rig.plushness;
      const s = rig.s;
      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      this._traceTorsoPath(ctx, rig);
      ctx.strokeStyle = rgbaStr(scaleRgb(col, 1.04), 0.24 + plush * 0.2);
      ctx.lineWidth = (2.6 + plush * 3.0) * s;
      ctx.setLineDash([4.2 * s, 3.6 * s]);
      ctx.stroke();

      ctx.strokeStyle = rgbaStr(scaleRgb(col, 0.94), 0.22 + plush * 0.16);
      ctx.lineWidth = (1.6 + plush * 1.8) * s;
      ctx.setLineDash([2.4 * s, 5.2 * s]);
      ctx.lineDashOffset = 3.0 * s;
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    _drawHead(ctx, rig, pal, snapshot, L, nowMs) {
      const cat = snapshot.cat;
      const d = rig.dir;
      const r = rig.headR;
      const round = rig.roundness;
      const cheekW = r * (0.94 + round * 0.24);
      const cheekH = r * (0.86 + round * 0.1);
      const muzzleShift = (0.14 - round * 0.08) * r;

      const remTwitch = clamp(Number.isFinite(cat.rem_twitch) ? cat.rem_twitch : 0, 0, 1);
      const remEarFlick = remTwitch > 0.05 ? Math.sin(nowMs * 0.045) * remTwitch * 0.26 : 0;

      const rawGazeX = Number.isFinite(cat.gaze_x) ? cat.gaze_x : 0.5;
      const rawGazeY = Number.isFinite(cat.gaze_y) ? cat.gaze_y : 0.5;
      let gazeDx;
      let gazeDy;
      if (rawGazeX < 0 || rawGazeY < 0 || rawGazeX > 1 || rawGazeY > 1) {
        gazeDx = clamp(rawGazeX, -1, 1);
        gazeDy = clamp(rawGazeY, -1, 1);
      } else {
        const headNormX = rig.headW.x / Math.max(1, this.width);
        const headNormY = rig.headW.y / Math.max(1, this.height);
        gazeDx = clamp((rawGazeX - headNormX) * 3.2, -1, 1);
        gazeDy = clamp((rawGazeY - headNormY) * 3.2, -1, 1);
      }
      const faceShiftX = (0.18 * d + gazeDx * 0.14) * r;
      const faceShiftY = (0.04 + gazeDy * 0.09) * r;

      ctx.save();
      ctx.translate(rig.headW.x, rig.headW.y);
      ctx.rotate(rig.headTilt + gazeDy * 0.08 * d);

      const flatten = clamp(Number.isFinite(cat.ear_flatten) ? cat.ear_flatten : 0, 0, 1);
      const leftEarAngle = parseEarAngleRad(cat.ear_left_angle) + remEarFlick;
      const rightEarAngle = parseEarAngleRad(cat.ear_right_angle) - remEarFlick * 0.6;

      const backSide = -d;
      const frontSide = d;
      this._drawEar(ctx, backSide, r, rig.earScale, flatten, backSide < 0 ? leftEarAngle : rightEarAngle, pal, L, true, rig.s);
      this._drawEar(ctx, frontSide, r, rig.earScale, flatten, frontSide < 0 ? leftEarAngle : rightEarAngle, pal, L, false, rig.s);

      const traceSkull = () => {
        ctx.beginPath();
        ctx.moveTo(0, -cheekH * 0.96);
        ctx.bezierCurveTo(
          cheekW * 0.88, -cheekH * 0.92,
          cheekW * 1.14, -cheekH * 0.12,
          cheekW * (0.94 + round * 0.14), cheekH * 0.42
        );
        ctx.bezierCurveTo(
          cheekW * 0.72, cheekH * 0.94,
          cheekW * 0.28, cheekH * (0.96 + (1 - round) * 0.12),
          0, cheekH * (0.94 + (1 - round) * 0.14)
        );
        ctx.bezierCurveTo(
          -cheekW * 0.28, cheekH * (0.96 + (1 - round) * 0.12),
          -cheekW * 0.72, cheekH * 0.94,
          -cheekW * (0.94 + round * 0.14), cheekH * 0.42
        );
        ctx.bezierCurveTo(
          -cheekW * 1.14, -cheekH * 0.12,
          -cheekW * 0.88, -cheekH * 0.92,
          0, -cheekH * 0.96
        );
        ctx.closePath();
      };

      ctx.save();
      traceSkull();
      ctx.clip();

      const headBase = pal.pattern === "Calico" ? pal.white : pal.primary;
      const hGrad = ctx.createRadialGradient(-cheekW * 0.2 * d, -cheekH * 0.35, r * 0.12, 0, 0, r * 1.25);
      hGrad.addColorStop(0, rgbStr(scaleRgb(headBase, pal.pattern === "SolidBlack" ? 1.48 : 1.12)));
      hGrad.addColorStop(0.62, rgbStr(headBase));
      hGrad.addColorStop(1, rgbStr(scaleRgb(headBase, 0.76)));
      ctx.fillStyle = hGrad;
      ctx.fillRect(-cheekW * 1.4, -cheekH * 1.4, cheekW * 2.8, cheekH * 2.8);

      this._drawHeadCoatPattern(ctx, pal, cheekW, cheekH, faceShiftX, faceShiftY, r, d, rig.s);

      if (this._grainPattern) {
        ctx.globalAlpha = 0.22 + rig.plushness * 0.2;
        ctx.fillStyle = this._grainPattern;
        ctx.fillRect(-cheekW * 1.3, -cheekH * 1.3, cheekW * 2.6, cheekH * 2.6);
        ctx.globalAlpha = 1;
      }

      if (pal.pattern === "RussianBlue") {
        ctx.strokeStyle = rgbaStr([226, 238, 250], 0.48);
        ctx.lineWidth = 3.2 * rig.s;
        traceSkull();
        ctx.stroke();
      }
      ctx.restore();

      ctx.save();
      traceSkull();
      ctx.strokeStyle = rgbaStr(L.rimColor, 0.34 * L.rimStrength);
      ctx.lineWidth = 1.6 * rig.s;
      ctx.stroke();

      if (rig.plushness > 0.3) {
        const ruffCol = pal.pattern === "Calico" ? pal.white : pal.primary;
        ctx.strokeStyle = rgbaStr(scaleRgb(ruffCol, 1.05), 0.42);
        ctx.lineWidth = (1.5 + rig.plushness * 0.8) * rig.s;
        ctx.lineCap = "round";
        const tuft = (2.4 + rig.plushness * 3.4) * rig.s;
        for (let side = -1; side <= 1; side += 2) {
          for (let i = 0; i < 4; i += 1) {
            const ty = (0.12 + i * 0.14) * cheekH;
            const tx = side * cheekW * (0.95 - i * 0.05);
            ctx.beginPath();
            ctx.moveTo(tx, ty - 1.5 * rig.s);
            ctx.quadraticCurveTo(tx + side * tuft * 0.7, ty + tuft * 0.5, tx + side * tuft * 0.4, ty + tuft * 1.15);
            ctx.stroke();
          }
        }
      }
      ctx.restore();

      const eyeY = -cheekH * 0.08 + faceShiftY;
      const eyeSpread = cheekW * (0.37 - (1 - round) * 0.02);
      const leftEyeX = -eyeSpread + faceShiftX * 0.85;
      const rightEyeX = eyeSpread + faceShiftX * 0.85;

      this._drawOpticalEye(ctx, leftEyeX, eyeY, r, -1, gazeDx, gazeDy, cat, pal, L, round, nowMs, rig.s);
      this._drawOpticalEye(ctx, rightEyeX, eyeY, r, 1, gazeDx, gazeDy, cat, pal, L, round, nowMs, rig.s);

      const mx = faceShiftX * 1.18;
      const my = cheekH * 0.34 + faceShiftY + muzzleShift * 0.28;
      this._drawMuzzleAndWhiskers(ctx, mx, my, r, cat, pal, L, nowMs, rig.s, remTwitch);
      ctx.restore();
    }

    _drawEar(ctx, side, r, earScale, flatten, earAngle, pal, L, isBack, s) {
      const baseAngle = side * (0.36 + flatten * 0.88) + earAngle * 0.55;
      const earH = r * (0.86 * earScale) * (1 - flatten * 0.22);
      const earW = r * (0.48 * Math.sqrt(earScale));
      const bx = side * r * (0.54 + flatten * 0.18);
      const by = -r * (0.64 - flatten * 0.22);

      ctx.save();
      ctx.translate(bx, by);
      ctx.rotate(baseAngle);

      let outerCol = pal.primary;
      if (pal.pattern === "Colorpoint") {
        outerCol = pal.secondary;
      } else if (pal.pattern === "Calico") {
        outerCol = side < 0 ? pal.secondary : pal.primary;
      }
      if (isBack) outerCol = scaleRgb(outerCol, 0.86);

      ctx.fillStyle = rgbStr(outerCol);
      ctx.beginPath();
      ctx.moveTo(-earW * 0.82, earH * 0.18);
      ctx.quadraticCurveTo(-earW * 0.68, -earH * 0.56, 0, -earH);
      ctx.quadraticCurveTo(earW * 0.72, -earH * 0.52, earW * 0.84, earH * 0.18);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = rgbaStr(L.rimColor, 0.4 * L.rimStrength);
      ctx.lineWidth = 1.3 * s;
      ctx.stroke();

      const innerBase = mixRgb([134, 88, 92], [234, 174, 166], L.brightness * 0.9);
      const sssGlow = clamp(L.warmth * 0.85 + L.lampGlow * 0.55, 0, 1);
      const innerLit = mixRgb(innerBase, [255, 164, 146], sssGlow * 0.62);
      const inGrad = ctx.createLinearGradient(0, -earH * 0.76, 0, earH * 0.1);
      inGrad.addColorStop(0, rgbStr(innerLit));
      inGrad.addColorStop(1, rgbStr(scaleRgb(innerBase, 0.72)));
      ctx.fillStyle = inGrad;
      ctx.beginPath();
      ctx.moveTo(-earW * 0.48, earH * 0.08);
      ctx.quadraticCurveTo(-earW * 0.34, -earH * 0.44, 0, -earH * 0.74);
      ctx.quadraticCurveTo(earW * 0.36, -earH * 0.42, earW * 0.5, earH * 0.08);
      ctx.closePath();
      ctx.fill();

      const furnishCol = pal.pattern === "SolidBlack" ? scaleRgb(pal.primary, 1.4) : pal.belly;
      ctx.strokeStyle = rgbaStr(furnishCol, 0.68);
      ctx.lineWidth = 1.05 * s;
      for (let i = 0; i < 3; i += 1) {
        ctx.beginPath();
        ctx.moveTo(-side * earW * 0.42, -earH * (0.1 + i * 0.14));
        ctx.lineTo(side * earW * 0.06, -earH * (0.2 + i * 0.15));
        ctx.stroke();
      }
      ctx.restore();
    }

    _drawHeadCoatPattern(ctx, pal, cw, ch, fx, fy, r, d, s) {
      if (pal.pattern === "MackerelTabby" || pal.pattern === "ClassicTabby") {
        ctx.fillStyle = rgbaStr(pal.belly, 0.62);
        ctx.beginPath();
        ctx.ellipse(fx, ch * 0.44 + fy, cw * 0.52, ch * 0.36, 0, 0, Math.PI * 2);
        ctx.fill();

        const mx = fx * 0.78;
        const my = -ch * 0.46 + fy * 0.6;
        ctx.strokeStyle = rgbaStr(pal.secondary, 0.8);
        ctx.lineWidth = 2.4 * s;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(mx - r * 0.30, my + r * 0.18);
        ctx.lineTo(mx - r * 0.22, my - r * 0.16);
        ctx.lineTo(mx - r * 0.06, my + r * 0.06);
        ctx.lineTo(mx, my - r * 0.18);
        ctx.lineTo(mx + r * 0.06, my + r * 0.06);
        ctx.lineTo(mx + r * 0.22, my - r * 0.16);
        ctx.lineTo(mx + r * 0.30, my + r * 0.18);
        ctx.stroke();

        ctx.lineWidth = 1.9 * s;
        for (let side = -1; side <= 1; side += 2) {
          ctx.beginPath();
          ctx.moveTo(fx + side * cw * 0.56, ch * 0.04 + fy);
          ctx.quadraticCurveTo(fx + side * cw * 0.78, ch * 0.16 + fy, fx + side * cw * 0.94, ch * 0.14 + fy);
          ctx.moveTo(fx + side * cw * 0.52, ch * 0.22 + fy);
          ctx.quadraticCurveTo(fx + side * cw * 0.74, ch * 0.32 + fy, fx + side * cw * 0.92, ch * 0.34 + fy);
          ctx.stroke();
        }
      } else if (pal.pattern === "Tuxedo") {
        const spot = 0.72 + pal.whiteSpot * 0.45;
        ctx.fillStyle = rgbStr(pal.white);
        ctx.beginPath();
        ctx.moveTo(fx, fy - ch * 0.18 * spot);
        ctx.quadraticCurveTo(fx + cw * 0.42 * spot, ch * 0.34 + fy, fx + cw * 0.36 * spot, ch * 0.95);
        ctx.lineTo(fx - cw * 0.36 * spot, ch * 0.95);
        ctx.quadraticCurveTo(fx - cw * 0.42 * spot, ch * 0.34 + fy, fx, fy - ch * 0.18 * spot);
        ctx.closePath();
        ctx.fill();
      } else if (pal.pattern === "Calico") {
        ctx.fillStyle = rgbStr(pal.secondary);
        ctx.beginPath();
        ctx.ellipse(-cw * 0.52, -ch * 0.42, cw * 0.62, ch * 0.58, -0.25, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = rgbStr(pal.primary);
        ctx.beginPath();
        ctx.ellipse(cw * 0.56, -ch * 0.36, cw * 0.58, ch * 0.54, 0.28, 0, Math.PI * 2);
        ctx.fill();
      } else if (pal.pattern === "Colorpoint") {
        const maskGrad = ctx.createRadialGradient(fx, fy + ch * 0.14, r * 0.14, fx, fy + ch * 0.06, r * (0.78 + pal.colorpoint * 0.18));
        maskGrad.addColorStop(0, rgbaStr(pal.secondary, 0.94));
        maskGrad.addColorStop(0.58, rgbaStr(pal.secondary, 0.76));
        maskGrad.addColorStop(1, rgbaStr(pal.secondary, 0));
        ctx.fillStyle = maskGrad;
        ctx.fillRect(-cw * 1.3, -ch * 1.3, cw * 2.6, ch * 2.6);
      }
    }

    _drawOpticalEye(ctx, ex, ey, r, side, gazeDx, gazeDy, cat, pal, L, round, nowMs, s) {
      const open = clamp(Number.isFinite(cat.eyelid_open) ? cat.eyelid_open : 1, 0, 1);
      const dilation = clamp(Number.isFinite(cat.pupil_dilation) ? cat.pupil_dilation : 0.35, 0.06, 0.92);
      const blinkMode = cat.blink_mode || "Normal";
      const flutter = blinkMode === "RemFlutter" ? Math.sin(nowMs * 0.032) * 0.06 : 0;
      const effOpen = clamp(open + flutter, 0, 1);

      const eyeRx = r * (0.215 + round * 0.025);
      const eyeRy = r * (0.175 + round * 0.045);
      const tilt = side * (-0.16 + round * 0.06);

      ctx.save();
      ctx.translate(ex, ey);
      ctx.rotate(tilt);

      if (pal.pattern === "MackerelTabby" || pal.pattern === "ClassicTabby") {
        ctx.strokeStyle = rgbaStr(pal.belly, 0.64);
        ctx.lineWidth = 2.4 * s;
        ctx.beginPath();
        ctx.ellipse(0, 0, eyeRx * 1.15, eyeRy * 1.16, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      if (effOpen < 0.14 || (blinkMode === "SlowBlink" && effOpen < 0.32)) {
        const lidCol = pal.pattern === "SolidBlack" ? [48, 42, 44] : scaleRgb(pal.secondary, 0.52);
        ctx.strokeStyle = rgbStr(lidCol);
        ctx.lineWidth = 2.1 * s;
        ctx.lineCap = "round";
        ctx.beginPath();
        const smileCurve = blinkMode === "SlowBlink" || cat.sleep_stage !== "Awake" ? -eyeRy * 0.36 : eyeRy * 0.14;
        ctx.moveTo(-eyeRx * 0.92, 0.08 * eyeRy);
        ctx.quadraticCurveTo(0, smileCurve, eyeRx * 0.92, 0.08 * eyeRy);
        ctx.stroke();
        ctx.restore();
        return;
      }

      const traceAlmond = () => {
        ctx.beginPath();
        ctx.moveTo(-eyeRx, 0);
        ctx.bezierCurveTo(-eyeRx * 0.52, -eyeRy * 1.16, eyeRx * 0.52, -eyeRy * 1.16, eyeRx, 0);
        ctx.bezierCurveTo(eyeRx * 0.52, eyeRy * 1.12, -eyeRx * 0.52, eyeRy * 1.12, -eyeRx, 0);
        ctx.closePath();
      };

      ctx.save();
      traceAlmond();
      ctx.clip();

      const gx = clamp(gazeDx * eyeRx * 0.24, -eyeRx * 0.28, eyeRx * 0.28);
      const gy = clamp(gazeDy * eyeRy * 0.22, -eyeRy * 0.24, eyeRy * 0.24);
      const irisR = Math.max(eyeRx, eyeRy) * 0.96;

      const irisGrad = ctx.createRadialGradient(gx, gy, irisR * 0.14, gx, gy, irisR);
      irisGrad.addColorStop(0, rgbStr(scaleRgb(pal.eye, 1.24)));
      irisGrad.addColorStop(0.62, rgbStr(pal.eye));
      irisGrad.addColorStop(0.88, rgbStr(scaleRgb(pal.eye, 0.68)));
      irisGrad.addColorStop(1, rgbStr(scaleRgb(pal.eye, 0.36)));
      ctx.fillStyle = irisGrad;
      ctx.fillRect(-eyeRx * 1.2, -eyeRy * 1.2, eyeRx * 2.4, eyeRy * 2.4);

      ctx.strokeStyle = rgbaStr(scaleRgb(pal.eye, 1.38), 0.28);
      ctx.lineWidth = 0.85 * s;
      for (let i = 0; i < 12; i += 1) {
        const a = (i / 12) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(gx + Math.cos(a) * irisR * 0.24, gy + Math.sin(a) * irisR * 0.24);
        ctx.lineTo(gx + Math.cos(a) * irisR * 0.84, gy + Math.sin(a) * irisR * 0.84);
        ctx.stroke();
      }

      const pupilRx = irisR * lerp(0.095, 0.74, Math.pow(dilation, 1.15));
      const pupilRy = irisR * lerp(0.76, 0.80, dilation);
      ctx.fillStyle = "#0b090b";
      ctx.beginPath();
      if (dilation < 0.42) {
        ctx.moveTo(gx, gy - pupilRy);
        ctx.quadraticCurveTo(gx + pupilRx * 1.45, gy, gx, gy + pupilRy);
        ctx.quadraticCurveTo(gx - pupilRx * 1.45, gy, gx, gy - pupilRy);
      } else {
        ctx.ellipse(gx, gy, pupilRx, pupilRy, 0, 0, Math.PI * 2);
      }
      ctx.fill();

      if (L.lux < 0.32 && dilation > 0.5) {
        const tapAlpha = clamp((0.35 - L.lux) * 0.9 * dilation, 0, 0.36);
        const tapGrad = ctx.createRadialGradient(gx, gy, 0.5, gx, gy, pupilRx * 0.92);
        tapGrad.addColorStop(0, rgbaStr([146, 232, 162], tapAlpha));
        tapGrad.addColorStop(1, "rgba(120,210,140,0)");
        ctx.fillStyle = tapGrad;
        ctx.beginPath();
        ctx.arc(gx, gy, pupilRx * 0.92, 0, Math.PI * 2);
        ctx.fill();
      }

      const upperShadow = ctx.createLinearGradient(0, -eyeRy, 0, eyeRy * 0.2);
      upperShadow.addColorStop(0, "rgba(12,8,8,0.46)");
      upperShadow.addColorStop(0.55, "rgba(12,8,8,0.08)");
      upperShadow.addColorStop(1, "rgba(12,8,8,0)");
      ctx.fillStyle = upperShadow;
      ctx.fillRect(-eyeRx * 1.2, -eyeRy * 1.2, eyeRx * 2.4, eyeRy * 1.6);

      ctx.fillStyle = "rgba(255,252,245,0.92)";
      ctx.beginPath();
      ctx.ellipse(-eyeRx * 0.32, -eyeRy * 0.34, eyeRx * 0.22, eyeRy * 0.16, -0.35, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = rgbaStr(L.rimColor, 0.56);
      ctx.beginPath();
      ctx.arc(eyeRx * 0.28, eyeRy * 0.3, eyeRx * 0.08, 0, Math.PI * 2);
      ctx.fill();

      if (effOpen < 0.98) {
        const lidDrop = (1 - effOpen) * eyeRy * 2.05;
        const lidCol = pal.pattern === "Colorpoint"
          ? pal.secondary
          : pal.pattern === "Calico"
            ? pal.white
            : pal.primary;
        ctx.fillStyle = rgbStr(lidCol);
        ctx.fillRect(-eyeRx * 1.2, -eyeRy * 1.25, eyeRx * 2.4, lidDrop * 0.72);
        ctx.fillRect(-eyeRx * 1.2, eyeRy * 1.25 - lidDrop * 0.34, eyeRx * 2.4, lidDrop * 0.42);
      }
      ctx.restore();

      traceAlmond();
      ctx.strokeStyle = "rgba(18,14,16,0.74)";
      ctx.lineWidth = 1.45 * s;
      ctx.stroke();
      ctx.restore();
    }

    _drawMuzzleAndWhiskers(ctx, mx, my, r, cat, pal, L, nowMs, s, remTwitch) {
      const padCol = (pal.pattern === "Tuxedo" || pal.pattern === "Calico")
        ? pal.white
        : pal.pattern === "Colorpoint"
          ? scaleRgb(pal.secondary, 1.08)
          : pal.pattern === "SolidBlack"
            ? scaleRgb(pal.primary, 1.15)
            : pal.belly;

      ctx.save();
      ctx.translate(mx, my);

      ctx.fillStyle = rgbaStr(padCol, 0.88);
      ctx.beginPath();
      ctx.ellipse(-r * 0.14, r * 0.14, r * 0.19, r * 0.145, 0, 0, Math.PI * 2);
      ctx.ellipse(r * 0.14, r * 0.14, r * 0.19, r * 0.145, 0, 0, Math.PI * 2);
      ctx.fill();

      const noseW = r * 0.145;
      const noseH = r * 0.105;
      ctx.fillStyle = rgbStr(pal.nose);
      ctx.beginPath();
      ctx.moveTo(-noseW, -noseH * 0.45);
      ctx.quadraticCurveTo(0, -noseH * 0.95, noseW, -noseH * 0.45);
      ctx.quadraticCurveTo(noseW * 0.45, noseH * 0.72, 0, noseH * 0.95);
      ctx.quadraticCurveTo(-noseW * 0.45, noseH * 0.72, -noseW, -noseH * 0.45);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "rgba(255,246,242,0.44)";
      ctx.beginPath();
      ctx.ellipse(-noseW * 0.24, -noseH * 0.34, noseW * 0.28, noseH * 0.2, -0.2, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = "rgba(38,24,22,0.68)";
      ctx.lineWidth = 1.25 * s;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(0, noseH * 0.85);
      ctx.lineTo(0, noseH * 1.48);
      ctx.moveTo(0, noseH * 1.48);
      ctx.quadraticCurveTo(-r * 0.09, noseH * 2.0, -r * 0.17, noseH * 1.56);
      ctx.moveTo(0, noseH * 1.48);
      ctx.quadraticCurveTo(r * 0.09, noseH * 2.0, r * 0.17, noseH * 1.56);
      ctx.stroke();

      const action = cat.action || "None";
      if (action === "LapWater" || action === "LickWet") {
        const lapWave = 0.5 + 0.5 * Math.sin(nowMs * 0.022);
        const tongueLen = r * (0.14 + lapWave * 0.22);
        ctx.fillStyle = "#e68e96";
        ctx.beginPath();
        ctx.moveTo(-r * 0.075, noseH * 1.6);
        ctx.quadraticCurveTo(-r * 0.09, noseH * 1.6 + tongueLen, 0, noseH * 1.6 + tongueLen * 1.08);
        ctx.quadraticCurveTo(r * 0.09, noseH * 1.6 + tongueLen, r * 0.075, noseH * 1.6);
        ctx.closePath();
        ctx.fill();
        if (action === "LapWater" && lapWave > 0.65) {
          ctx.fillStyle = "rgba(220,244,255,0.8)";
          ctx.beginPath();
          ctx.arc(r * 0.08, noseH * 1.6 + tongueLen * 1.2, 1.8 * s, 0, Math.PI * 2);
          ctx.fill();
        }
      } else if (action === "StretchWake") {
        ctx.fillStyle = "#8a3c48";
        ctx.beginPath();
        ctx.ellipse(0, noseH * 2.05, r * 0.11, r * 0.13, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#e68e96";
        ctx.beginPath();
        ctx.ellipse(0, noseH * 2.55, r * 0.08, r * 0.06, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      const spread = clamp(Number.isFinite(cat.whisker_spread) ? cat.whisker_spread : 0, -1, 1);
      const wTwitch = remTwitch > 0.05 ? Math.sin(nowMs * 0.038) * remTwitch * 0.16 : 0;
      const whiskerCol = pal.pattern === "SolidBlack"
        ? rgbaStr([188, 184, 192], 0.56)
        : rgbaStr([252, 248, 240], 0.72);
      ctx.strokeStyle = whiskerCol;
      ctx.lineWidth = 0.95 * s;

      for (let side = -1; side <= 1; side += 2) {
        for (let row = 0; row < 4; row += 1) {
          const rx0 = side * r * (0.18 + (row % 2) * 0.04);
          const ry0 = r * (0.08 + row * 0.055);
          const wLen = r * (0.76 + (row === 1 || row === 2 ? 0.22 : 0));
          const sweepY = (row - 1.4) * 0.16 - spread * 0.18 + wTwitch;
          const sweepX = side * wLen * (0.94 + spread * 0.14);
          ctx.beginPath();
          ctx.moveTo(rx0, ry0);
          ctx.quadraticCurveTo(
            rx0 + sweepX * 0.52,
            ry0 + (sweepY - 0.06) * wLen,
            rx0 + sweepX,
            ry0 + sweepY * wLen + r * 0.1
          );
          ctx.stroke();
        }

        ctx.beginPath();
        ctx.moveTo(side * r * 0.22, -r * 0.54);
        ctx.quadraticCurveTo(side * r * 0.36, -r * 0.82, side * r * 0.56, -r * 0.88);
        ctx.stroke();
      }
      ctx.restore();
    }

    _drawFurStrokes(ctx, rig, strokes, L) {
      const zoneCenters = {
        1: rig.zones.chin,
        2: rig.zones.cheek,
        3: rig.zones.forehead,
        4: rig.zones.back,
        5: rig.zones.tailBase,
        6: rig.zones.belly,
        7: rig.zones.paws[0] || rig.zones.back,
      };
      ctx.save();
      for (let i = 0; i < strokes.length; i += 1) {
        const st = strokes[i];
        const strength = clamp(Number.isFinite(st.strength) ? st.strength : 0, 0, 1);
        if (strength <= 0.02) continue;
        const target = zoneCenters[st.zone] || rig.zones.back;
        if (!target) continue;
        const ang = Math.atan2(st.dy || 0, st.dx || 1);
        ctx.save();
        ctx.translate(target.x, target.y);
        ctx.rotate(ang);
        ctx.strokeStyle = rgbaStr(L.rimColor, strength * 0.52);
        ctx.lineWidth = 1.8 * rig.s;
        ctx.lineCap = "round";
        for (let k = -1; k <= 1; k += 1) {
          const rad = (10 + (1 - strength) * 14) * rig.s;
          ctx.beginPath();
          ctx.arc(0, k * 5 * rig.s, rad, -0.55, 0.55);
          ctx.stroke();
        }
        ctx.restore();
      }
      ctx.restore();
    }

    hitTestZone(clientX, clientY, snapshot) {
      const rect = this.canvas.getBoundingClientRect();
      const rw = rect.width || this.width || 1;
      const rh = rect.height || this.height || 1;
      const px = clientX - rect.left;
      const py = clientY - rect.top;
      const xNorm = clamp(px / rw, 0, 1);
      const yNorm = clamp(py / rh, 0, 1);

      const snap = snapshot || this._lastSnapshot;
      if (!snap || !snap.cat || !snap.breed) {
        return { xNorm, yNorm, zoneId: ZONE_IDS.None };
      }

      const rig =
        this._hitRig && Math.abs(this._hitRig.w - rw) < 2 && Math.abs(this._hitRig.h - rh) < 2
          ? this._hitRig
          : this._computePoseRig(snap, rw, rh, clamp(Math.min(rw / 1120, rh / 640), 0.38, 1.55), performance.now());
      const z = rig.zones;

      if (pointInEllipse(px, py, z.chin)) return { xNorm, yNorm, zoneId: ZONE_IDS.Chin };
      if (pointInEllipse(px, py, z.cheek)) return { xNorm, yNorm, zoneId: ZONE_IDS.Cheek };
      if (pointInEllipse(px, py, z.forehead)) return { xNorm, yNorm, zoneId: ZONE_IDS.Forehead };
      for (let i = 0; i < z.paws.length; i += 1) {
        if (pointInEllipse(px, py, z.paws[i])) return { xNorm, yNorm, zoneId: ZONE_IDS.Paws };
      }
      if (pointInEllipse(px, py, z.tailBase)) return { xNorm, yNorm, zoneId: ZONE_IDS.TailBase };
      if (pointInEllipse(px, py, z.belly)) return { xNorm, yNorm, zoneId: ZONE_IDS.Belly };
      if (pointInEllipse(px, py, z.back)) return { xNorm, yNorm, zoneId: ZONE_IDS.Back };

      return { xNorm, yNorm, zoneId: ZONE_IDS.None };
    }

    hitTestRoomAction(clientX, clientY, snapshot) {
      const rect = this.canvas.getBoundingClientRect();
      const rw = rect.width || this.width || 1;
      const rh = rect.height || this.height || 1;
      const xNorm = clamp((clientX - rect.left) / rw, 0, 1);
      const yNorm = clamp((clientY - rect.top) / rh, 0, 1);

      const snap = snapshot || this._lastSnapshot;
      const waterSeparated = snap && snap.room ? Boolean(snap.room.water_separated) : true;
      const waterBox = waterSeparated ? ROOM_STATIONS.waterSeparated : ROOM_STATIONS.waterNear;

      const hitBox = (box) => {
        const dx = (xNorm - box.x) / box.rx;
        const dy = (yNorm - box.y) / box.ry;
        return dx * dx + dy * dy <= 1;
      };

      if (hitBox(ROOM_STATIONS.food)) return "food";
      if (hitBox(waterBox)) return "water";
      if (hitBox(ROOM_STATIONS.lamp)) return "lamp";
      if (hitBox(ROOM_STATIONS.tray)) return "tray";
      return null;
    }
  }

  window.CatRenderer = CatRenderer;
})();
