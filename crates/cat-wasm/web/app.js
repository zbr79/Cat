(() => {
  "use strict";

  const STORAGE_KEY = "cat_companion_save_v1";
  const AUTO_SAVE_INTERVAL_MS = 15000;
  const ACTIVE_FPS_HOLD_MS = 4000;
  const HUD_UPDATE_INTERVAL_MS = 120;
  const NOTICE_DURATION_MS = 5000;
  const POINTER_IDLE_MS = 120;
  const EIGHT_HOURS_SECS = 8 * 3600;
  const THREE_DAYS_SECS = 3 * 86400;

  const REQUIRED_EXPORTS = [
    "memory",
    "cat_alloc",
    "cat_dealloc",
    "cat_init",
    "cat_tick",
    "cat_set_breed",
    "cat_advance_offline_secs",
    "cat_set_clock_hour",
    "cat_serve_food",
    "cat_refresh_water",
    "cat_toggle_water_placement",
    "cat_toggle_bowl_style",
    "cat_toggle_lamp",
    "cat_slow_blink",
    "cat_brush_stroke",
    "cat_tidy_tray",
    "cat_set_toy",
    "cat_set_pointer",
    "cat_snapshot_ptr",
    "cat_snapshot_len",
    "cat_export_save",
    "cat_save_ptr",
    "cat_save_len",
    "cat_import_save",
  ];

  const OVERSTIM_LABELS = [
    "Stage 0 / 6 (Calm)",
    "Stage 1 / 6 (Purr Pauses)",
    "Stage 2 / 6 (Ears Angle)",
    "Stage 3 / 6 (Skin Ripples)",
    "Stage 4 / 6 (Tail Thumps)",
    "Stage 5 / 6 (Turns to Hand)",
    "Stage 6 / 6 (Gentle Disengage)",
  ];

  const LAMP_MODE_LABELS = ["Auto", "On", "Off"];

  const textDecoder = new TextDecoder("utf-8");

  function byId(id) {
    return document.getElementById(id);
  }

  const dom = {
    appShell: byId("app-shell"),
    breedSelect: byId("breed-select"),
    daysBadge: byId("days-badge"),
    clockDisplay: byId("clock-display"),
    btnClockLive: byId("btn-clock-live"),
    clockScrubber: byId("clock-scrubber"),
    btnSkip8h: byId("btn-skip-8h"),
    btnSkip3d: byId("btn-skip-3d"),
    btnMute: byId("btn-mute"),
    muteLabel: byId("mute-label"),
    btnCompact: byId("btn-compact"),
    btnExitCompact: byId("btn-exit-compact"),
    btnSaveExport: byId("btn-save-export"),
    btnSaveImport: byId("btn-save-import"),
    saveFileInput: byId("save-file-input"),
    btnInspector: byId("btn-inspector"),
    btnInspectorClose: byId("btn-inspector-close"),
    inspectorDrawer: byId("inspector-drawer"),
    canvasWrap: byId("canvas-wrap"),
    canvas: byId("cat-canvas"),
    errorBanner: byId("error-banner"),
    errorTitle: byId("error-title"),
    errorDetail: byId("error-detail"),
    fpsBadge: byId("fps-badge"),
    fpsText: byId("fps-text"),
    toastStatus: byId("toast-status"),
    toastWarning: byId("toast-warning"),
    toastOffline: byId("toast-offline"),
    toastNotice: byId("toast-notice"),
    btnFoodWet: byId("btn-food-wet"),
    btnFoodDry: byId("btn-food-dry"),
    btnFoodTreat: byId("btn-food-treat"),
    btnWaterRefresh: byId("btn-water-refresh"),
    btnWaterMove: byId("btn-water-move"),
    stateWaterPlace: byId("state-water-place"),
    btnBowlStyle: byId("btn-bowl-style"),
    stateBowlStyle: byId("state-bowl-style"),
    btnToyToggle: byId("btn-toy-toggle"),
    stateToy: byId("state-toy"),
    btnBrush: byId("btn-brush"),
    btnSlowBlink: byId("btn-slow-blink"),
    btnLamp: byId("btn-lamp"),
    stateLamp: byId("state-lamp"),
    btnTidyTray: byId("btn-tidy-tray"),
    inspBreedName: byId("insp-breed-name"),
    inspBreedTagline: byId("insp-breed-tagline"),
    inspPosture: byId("insp-posture"),
    inspSleepStage: byId("insp-sleep-stage"),
    inspIntention: byId("insp-intention"),
    inspAnchor: byId("insp-anchor"),
    inspAction: byId("insp-action"),
    inspBreathing: byId("insp-breathing"),
    inspOverstimStage: byId("insp-overstim-stage"),
    valHunger: byId("val-hunger"),
    barHunger: byId("bar-hunger"),
    valThirst: byId("val-thirst"),
    barThirst: byId("bar-thirst"),
    valSleep: byId("val-sleep"),
    barSleep: byId("bar-sleep"),
    valPlay: byId("val-play"),
    barPlay: byId("bar-play"),
    valSocial: byId("val-social"),
    barSocial: byId("bar-social"),
    valGroom: byId("val-groom"),
    barGroom: byId("bar-groom"),
    valStim: byId("val-stim"),
    barStim: byId("bar-stim"),
    valTrust: byId("val-trust"),
    barTrust: byId("bar-trust"),
    valAffection: byId("val-affection"),
    barAffection: byId("bar-affection"),
    valValence: byId("val-valence"),
    barValence: byId("bar-valence"),
    valArousal: byId("val-arousal"),
    barArousal: byId("bar-arousal"),
    inspSunbeam: byId("insp-sunbeam"),
    inspLux: byId("insp-lux"),
    inspFood: byId("insp-food"),
    inspWater: byId("insp-water"),
    inspTray: byId("insp-tray"),
  };

  const state = {
    wasmReady: false,
    wasmExports: null,
    renderer: null,
    audio: null,
    snapshot: null,
    rafId: 0,
    autoSaveTimerId: 0,
    noticeTimerId: 0,
    lastTickPerf: 0,
    lastRenderPerf: 0,
    lastHudPerf: 0,
    lastInteractionPerf: 0,
    hiddenSinceMs: 0,
    isClockLive: true,
    isScrubbingClock: false,
    isInspectorOpen: false,
    isCompactMode: false,
    lampModeIndex: 0,
    toyActive: false,
    toyX: 0.52,
    toyY: 0.46,
    toySpeed: 0,
    isPointerDown: false,
    startedOnCat: false,
    pointerDownClientX: 0,
    pointerDownClientY: 0,
    pointerDragDist: 0,
    pointerX: 0.5,
    pointerY: 0.5,
    pointerSpeed: 0,
    activePetZone: 0,
    lastPointerMovePerf: 0,
    dismissedOfflineText: "",
    lastFpsModeKey: "",
  };

  function splitU64Ms(ms) {
    const safe = Number.isFinite(ms) && ms > 0 ? Math.floor(ms) : 0;
    const lo = safe >>> 0;
    const hi = Math.floor(safe / 4294967296) >>> 0;
    return [lo, hi];
  }

  function localTzOffsetMin() {
    const offset = -new Date().getTimezoneOffset();
    return offset === 0 ? 0 : offset;
  }

  function generateSeed() {
    if (window.crypto && typeof window.crypto.getRandomValues === "function") {
      const buf = new Uint32Array(1);
      window.crypto.getRandomValues(buf);
      return buf[0] === 0 ? 1 : buf[0];
    }
    return (Date.now() >>> 0) || 1;
  }

  function clamp01(value) {
    if (!Number.isFinite(value)) {
      return 0;
    }
    if (value < 0) {
      return 0;
    }
    if (value > 1) {
      return 1;
    }
    return value;
  }

  function formatPercent(value) {
    return `${Math.round(clamp01(value) * 100)}%`;
  }

  function formatClockHour(hourFloat) {
    if (!Number.isFinite(hourFloat)) {
      return "12:00";
    }
    const wrapped = ((hourFloat % 24) + 24) % 24;
    const totalMinutes = Math.floor(wrapped * 60) % (24 * 60);
    const hours = String(Math.floor(totalMinutes / 60)).padStart(2, "0");
    const minutes = String(totalMinutes % 60).padStart(2, "0");
    return `${hours}:${minutes}`;
  }

  function bytesToBase64(bytes) {
    const chunkSize = 0x8000;
    let binary = "";
    for (let i = 0; i < bytes.length; i += chunkSize) {
      const slice = bytes.subarray(i, Math.min(i + chunkSize, bytes.length));
      binary += String.fromCharCode.apply(null, slice);
    }
    return btoa(binary);
  }

  function base64ToBytes(b64) {
    if (typeof b64 !== "string" || b64.length === 0) {
      throw new Error("Base64 payload is empty.");
    }
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
  }

  function showFatalError(title, detail) {
    state.wasmReady = false;
    stopLoop();
    if (dom.errorTitle) {
      dom.errorTitle.textContent = title;
    }
    if (dom.errorDetail) {
      dom.errorDetail.textContent = detail;
    }
    if (dom.errorBanner) {
      dom.errorBanner.hidden = false;
    }
    updateFpsBadge(0, "paused");
  }

  function showNotice(message) {
    if (!dom.toastNotice) {
      return;
    }
    if (state.noticeTimerId) {
      window.clearTimeout(state.noticeTimerId);
      state.noticeTimerId = 0;
    }
    if (!message) {
      dom.toastNotice.hidden = true;
      dom.toastNotice.textContent = "";
      return;
    }
    dom.toastNotice.textContent = message;
    dom.toastNotice.hidden = false;
    state.noticeTimerId = window.setTimeout(() => {
      dom.toastNotice.hidden = true;
      state.noticeTimerId = 0;
    }, NOTICE_DURATION_MS);
  }

  function validateExports(exportsObj) {
    if (!exportsObj || typeof exportsObj !== "object") {
      throw new Error("WASM module returned no exports.");
    }
    const missing = [];
    for (const name of REQUIRED_EXPORTS) {
      if (name === "memory") {
        if (!(exportsObj.memory instanceof WebAssembly.Memory)) {
          missing.push(name);
        }
      } else if (typeof exportsObj[name] !== "function") {
        missing.push(name);
      }
    }
    if (missing.length > 0) {
      throw new Error(`Missing required WASM exports: ${missing.join(", ")}`);
    }
  }

  async function instantiateWasm() {
    if (
      typeof window.__CAT_WASM_BASE64__ === "string" &&
      window.__CAT_WASM_BASE64__.length > 0
    ) {
      const wasmBytes = base64ToBytes(window.__CAT_WASM_BASE64__);
      const result = await WebAssembly.instantiate(wasmBytes, {});
      return result.instance.exports;
    }

    const response = await fetch("./cat_wasm.wasm");
    if (!response.ok) {
      throw new Error(
        `Failed to fetch ./cat_wasm.wasm (HTTP ${response.status} ${response.statusText}).`
      );
    }
    const buffer = await response.arrayBuffer();
    const result = await WebAssembly.instantiate(buffer, {});
    return result.instance.exports;
  }

  function assertStatus(code, fnName) {
    if (code !== 0) {
      throw new Error(`${fnName} returned non-zero status ${code}.`);
    }
  }

  function readSnapshotFromWasm() {
    const ex = state.wasmExports;
    const ptr = ex.cat_snapshot_ptr() >>> 0;
    const len = ex.cat_snapshot_len() >>> 0;
    if (ptr === 0 || len === 0) {
      throw new Error("WASM snapshot buffer is empty.");
    }
    const view = new Uint8Array(ex.memory.buffer, ptr, len);
    const jsonText = textDecoder.decode(view);
    return JSON.parse(jsonText);
  }

  function exportSaveBytes() {
    if (!state.wasmReady || !state.wasmExports) {
      throw new Error("WASM simulation is not initialized.");
    }
    const ex = state.wasmExports;
    assertStatus(ex.cat_export_save(), "cat_export_save");
    const ptr = ex.cat_save_ptr() >>> 0;
    const len = ex.cat_save_len() >>> 0;
    if (ptr === 0 || len === 0) {
      throw new Error("WASM save buffer is empty.");
    }
    return new Uint8Array(ex.memory.buffer, ptr, len).slice();
  }

  function importSaveBytes(bytes, nowMs) {
    if (!state.wasmReady || !state.wasmExports) {
      return { ok: false, code: -1 };
    }
    if (!(bytes instanceof Uint8Array) || bytes.length === 0) {
      return { ok: false, code: -2 };
    }
    const ex = state.wasmExports;
    const ptr = ex.cat_alloc(bytes.length) >>> 0;
    if (ptr === 0) {
      return { ok: false, code: -3 };
    }
    let code = -4;
    try {
      new Uint8Array(ex.memory.buffer, ptr, bytes.length).set(bytes);
      const [lo, hi] = splitU64Ms(nowMs);
      code = ex.cat_import_save(ptr, bytes.length, lo, hi);
    } finally {
      ex.cat_dealloc(ptr, bytes.length);
    }
    if (code !== 0) {
      return { ok: false, code };
    }
    state.snapshot = readSnapshotFromWasm();
    state.toyActive = Boolean(state.snapshot.room && state.snapshot.room.toy_active);
    state.lampModeIndex = 0;
    state.dismissedOfflineText = "";
    return { ok: true, code: 0 };
  }

  function persistToLocalStorage(silentFailure) {
    if (!state.wasmReady) {
      return false;
    }
    try {
      const bytes = exportSaveBytes();
      const b64 = bytesToBase64(bytes);
      window.localStorage.setItem(STORAGE_KEY, b64);
      return true;
    } catch (err) {
      if (!silentFailure) {
        showNotice(`Auto-save unavailable: ${err.message}`);
      }
      return false;
    }
  }

  function restoreFromLocalStorage(nowMs) {
    let savedB64 = null;
    try {
      savedB64 = window.localStorage.getItem(STORAGE_KEY);
    } catch (err) {
      showNotice(`Local storage unavailable: ${err.message}`);
      return;
    }
    if (savedB64 === null || savedB64 === "") {
      return;
    }
    let bytes;
    try {
      bytes = base64ToBytes(savedB64);
    } catch (_err) {
      try {
        window.localStorage.removeItem(STORAGE_KEY);
      } catch (_storageErr) {
        showNotice("Saved companion data was unreadable; started a fresh companion.");
        return;
      }
      showNotice("Saved companion data was unreadable; started a fresh companion.");
      return;
    }

    const result = importSaveBytes(bytes, nowMs);
    if (!result.ok) {
      try {
        window.localStorage.removeItem(STORAGE_KEY);
      } catch (_storageErr) {
        showNotice(
          `Saved companion data was incompatible (code ${result.code}); started fresh.`
        );
        return;
      }
      showNotice(
        `Saved companion data was incompatible (code ${result.code}); started fresh.`
      );
    }
  }

  function noteInteraction() {
    state.lastInteractionPerf = performance.now();
    if (state.audio && typeof state.audio.unlock === "function") {
      state.audio.unlock();
    }
  }

  function resolveEffectiveFps(nowPerf) {
    if (document.hidden || !state.wasmReady) {
      return { fps: 0, mode: "paused" };
    }
    if (nowPerf - state.lastInteractionPerf < ACTIVE_FPS_HOLD_MS) {
      return { fps: 60, mode: "active" };
    }
    const requested =
      state.snapshot && state.snapshot.time && Number.isFinite(state.snapshot.time.target_fps)
        ? state.snapshot.time.target_fps
        : 60;
    if (requested >= 50) {
      return { fps: 60, mode: "active" };
    }
    if (requested >= 22) {
      return { fps: 30, mode: "ambient" };
    }
    return { fps: 15, mode: "sleep" };
  }

  function updateFpsBadge(fps, mode) {
    const key = `${fps}:${mode}`;
    if (key === state.lastFpsModeKey) {
      return;
    }
    state.lastFpsModeKey = key;
    if (dom.fpsBadge) {
      dom.fpsBadge.dataset.power = mode;
    }
    if (dom.fpsText) {
      if (mode === "paused") {
        dom.fpsText.textContent = "0 FPS Paused";
      } else if (mode === "sleep") {
        dom.fpsText.textContent = "15 FPS Sleep";
      } else if (mode === "ambient") {
        dom.fpsText.textContent = "30 FPS Ambient";
      } else {
        dom.fpsText.textContent = "60 FPS Active";
      }
    }
  }

  function setMeter(valueEl, barEl, value01) {
    const pct = clamp01(value01) * 100;
    if (valueEl) {
      valueEl.textContent = `${Math.round(pct)}%`;
    }
    if (barEl) {
      barEl.style.width = `${pct.toFixed(1)}%`;
    }
  }

  function updateHud(snap) {
    if (!snap) {
      return;
    }

    const { time, breed, cat, drives, room, recap } = snap;

    if (dom.clockDisplay && time) {
      dom.clockDisplay.textContent = formatClockHour(time.local_hour);
    }
    if (dom.daysBadge && time) {
      const dayNumber = Math.max(1, Math.floor(time.days_together));
      dom.daysBadge.textContent = `Day ${dayNumber}`;
    }
    if (dom.clockScrubber && time && state.isClockLive && !state.isScrubbingClock) {
      const wrapped = ((time.local_hour % 24) + 24) % 24;
      dom.clockScrubber.value = (Math.round(wrapped * 4) / 4).toFixed(2);
    }

    if (dom.breedSelect && breed && dom.breedSelect.value !== String(breed.id)) {
      dom.breedSelect.value = String(breed.id);
    }

    if (room) {
      if (dom.stateWaterPlace) {
        dom.stateWaterPlace.textContent = room.water_separated ? "Separated" : "Near Food";
      }
      if (dom.btnWaterMove) {
        dom.btnWaterMove.classList.toggle("is-active", Boolean(room.water_separated));
      }
      if (dom.stateBowlStyle) {
        dom.stateBowlStyle.textContent = room.bowl_shallow ? "Shallow" : "Deep";
      }
      if (dom.btnBowlStyle) {
        dom.btnBowlStyle.classList.toggle("is-active", Boolean(room.bowl_shallow));
      }
      const toyOn = Boolean(room.toy_active || state.toyActive);
      if (dom.stateToy) {
        dom.stateToy.textContent = toyOn ? "Active" : "Off";
      }
      if (dom.btnToyToggle) {
        dom.btnToyToggle.classList.toggle("is-active", toyOn);
        dom.btnToyToggle.setAttribute("aria-pressed", String(toyOn));
      }
      if (dom.canvas) {
        dom.canvas.classList.toggle("is-toy-active", toyOn);
      }
    }

    if (time) {
      const lampOn = Boolean(time.lamp_on);
      if (dom.btnLamp) {
        dom.btnLamp.classList.toggle("is-active", lampOn);
      }
      if (dom.stateLamp) {
        const modeLabel = LAMP_MODE_LABELS[state.lampModeIndex] || "Auto";
        dom.stateLamp.textContent =
          state.lampModeIndex === 0 && lampOn ? "Auto · On" : modeLabel;
      }
    }

    if (recap) {
      if (dom.toastStatus) {
        const text = recap.status_line || "";
        dom.toastStatus.textContent = text;
        dom.toastStatus.hidden = text.length === 0;
      }
      if (dom.toastWarning) {
        const text = recap.warning_cue || "";
        dom.toastWarning.textContent = text;
        dom.toastWarning.hidden = text.length === 0;
      }
      if (dom.toastOffline) {
        const text = recap.offline_summary || "";
        const hidden = text.length === 0 || text === state.dismissedOfflineText;
        dom.toastOffline.textContent = text;
        dom.toastOffline.hidden = hidden;
      }
    }

    if (!state.isInspectorOpen) {
      return;
    }

    if (breed) {
      if (dom.inspBreedName) {
        dom.inspBreedName.textContent = breed.name || "";
      }
      if (dom.inspBreedTagline) {
        dom.inspBreedTagline.textContent = breed.short_tagline || "";
      }
    }

    if (cat) {
      if (dom.inspPosture) {
        dom.inspPosture.textContent = cat.posture || "";
      }
      if (dom.inspSleepStage) {
        dom.inspSleepStage.textContent = cat.sleep_stage || "";
      }
      if (dom.inspIntention) {
        dom.inspIntention.textContent = cat.intention || "";
      }
      if (dom.inspAnchor) {
        dom.inspAnchor.textContent = cat.anchor || "";
      }
      if (dom.inspAction) {
        dom.inspAction.textContent = cat.action || "None";
      }
      if (dom.inspBreathing) {
        dom.inspBreathing.textContent = `${Math.round(cat.breathing_bpm || 0)} bpm`;
      }
      if (dom.inspOverstimStage) {
        const stageIdx = Math.max(0, Math.min(6, Math.round(cat.overstim_stage || 0)));
        dom.inspOverstimStage.textContent = OVERSTIM_LABELS[stageIdx];
        dom.inspOverstimStage.dataset.stage = String(stageIdx);
      }
    }

    if (drives) {
      setMeter(dom.valHunger, dom.barHunger, drives.hunger);
      setMeter(dom.valThirst, dom.barThirst, drives.thirst);
      setMeter(dom.valSleep, dom.barSleep, drives.sleep_pressure);
      setMeter(dom.valPlay, dom.barPlay, drives.predatory_energy);
      setMeter(dom.valSocial, dom.barSocial, drives.social_need);
      setMeter(dom.valGroom, dom.barGroom, drives.grooming_need);
      setMeter(dom.valStim, dom.barStim, drives.stimulation_load);
      setMeter(dom.valTrust, dom.barTrust, drives.trust);
      setMeter(dom.valAffection, dom.barAffection, drives.affection);
      setMeter(dom.valArousal, dom.barArousal, drives.arousal);

      const valence = Number.isFinite(drives.valence) ? drives.valence : 0;
      const valenceSign = valence > 0 ? "+" : "";
      if (dom.valValence) {
        dom.valValence.textContent = `${valenceSign}${valence.toFixed(2)}`;
      }
      if (dom.barValence) {
        dom.barValence.style.width = `${(clamp01((valence + 1) * 0.5) * 100).toFixed(1)}%`;
      }
    }

    if (time && room) {
      if (dom.inspSunbeam) {
        dom.inspSunbeam.textContent = formatPercent(time.sunbeam_warmth);
      }
      if (dom.inspLux) {
        dom.inspLux.textContent = Number.isFinite(time.ambient_lux)
          ? time.ambient_lux.toFixed(2)
          : "0.00";
      }
      if (dom.inspFood) {
        dom.inspFood.textContent =
          room.food_kind && room.food_kind !== "None"
            ? `${room.food_kind} (${formatPercent(room.food_fill)})`
            : "Empty";
      }
      if (dom.inspWater) {
        dom.inspWater.textContent = `${formatPercent(room.water_fill)} (${
          room.water_separated ? "Separated" : "Near"
        })`;
      }
      if (dom.inspTray) {
        dom.inspTray.textContent = formatPercent(room.tray_tidy);
      }
    }
  }

  function refreshAndRenderNow(nowPerf) {
    if (!state.wasmReady) {
      return;
    }
    state.snapshot = readSnapshotFromWasm();
    if (state.renderer) {
      state.renderer.render(state.snapshot, nowPerf);
    }
    if (state.audio) {
      state.audio.update(state.snapshot);
    }
    updateHud(state.snapshot);
    state.lastHudPerf = nowPerf;
  }

  function runWasmAction(fnName, callback, shouldPersist) {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    noteInteraction();
    try {
      const code = callback(state.wasmExports);
      assertStatus(code, fnName);
      refreshAndRenderNow(performance.now());
      if (shouldPersist) {
        persistToLocalStorage(true);
      }
    } catch (err) {
      showNotice(`${fnName} failed: ${err.message}`);
    }
  }

  function decayPointerVelocityIfIdle(nowPerf) {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    if (
      state.lastPointerMovePerf > 0 &&
      nowPerf - state.lastPointerMovePerf > POINTER_IDLE_MS
    ) {
      if (state.pointerSpeed > 0) {
        state.pointerSpeed = 0;
        const pettingFlag =
          !state.toyActive && state.isPointerDown && state.activePetZone > 0 ? 1 : 0;
        state.wasmExports.cat_set_pointer(
          state.pointerX,
          state.pointerY,
          0,
          pettingFlag,
          pettingFlag ? state.activePetZone : 0
        );
      }
      if (state.toyActive && state.toySpeed > 0) {
        state.toySpeed = 0;
        state.wasmExports.cat_set_toy(1, state.toyX, state.toyY, 0);
      }
    }
  }

  function animationLoop(nowPerf) {
    state.rafId = 0;
    if (!state.wasmReady || document.hidden) {
      updateFpsBadge(0, "paused");
      return;
    }

    const { fps, mode } = resolveEffectiveFps(nowPerf);
    updateFpsBadge(fps, mode);

    const minFrameMs = 1000 / fps;
    if (state.lastRenderPerf > 0 && nowPerf - state.lastRenderPerf < minFrameMs - 1.5) {
      state.rafId = window.requestAnimationFrame(animationLoop);
      return;
    }

    const rawDt =
      state.lastTickPerf > 0 ? (nowPerf - state.lastTickPerf) / 1000 : 1 / 60;
    const dtSecs = Math.min(Math.max(rawDt, 0.001), 0.1);
    state.lastTickPerf = nowPerf;
    state.lastRenderPerf = nowPerf;

    decayPointerVelocityIfIdle(nowPerf);

    try {
      const [lo, hi] = splitU64Ms(Date.now());
      assertStatus(state.wasmExports.cat_tick(dtSecs, lo, hi), "cat_tick");
      state.snapshot = readSnapshotFromWasm();
      if (state.renderer) {
        state.renderer.render(state.snapshot, nowPerf);
      }
      if (state.audio) {
        state.audio.update(state.snapshot);
      }
      if (nowPerf - state.lastHudPerf >= HUD_UPDATE_INTERVAL_MS) {
        updateHud(state.snapshot);
        state.lastHudPerf = nowPerf;
      }
    } catch (err) {
      showFatalError("Simulation Tick Failed", err.message);
      return;
    }

    state.rafId = window.requestAnimationFrame(animationLoop);
  }

  function startLoop() {
    if (state.rafId || !state.wasmReady || document.hidden) {
      return;
    }
    state.lastTickPerf = performance.now();
    state.lastRenderPerf = 0;
    state.rafId = window.requestAnimationFrame(animationLoop);
  }

  function stopLoop() {
    if (state.rafId) {
      window.cancelAnimationFrame(state.rafId);
      state.rafId = 0;
    }
  }

  function setInspectorOpen(open) {
    state.isInspectorOpen = Boolean(open);
    if (dom.inspectorDrawer) {
      dom.inspectorDrawer.classList.toggle("is-open", state.isInspectorOpen);
      dom.inspectorDrawer.setAttribute("aria-hidden", String(!state.isInspectorOpen));
    }
    if (dom.appShell) {
      dom.appShell.classList.toggle("is-drawer-open", state.isInspectorOpen);
    }
    if (dom.btnInspector) {
      dom.btnInspector.classList.toggle("is-active", state.isInspectorOpen);
      dom.btnInspector.setAttribute("aria-expanded", String(state.isInspectorOpen));
    }
    if (state.isInspectorOpen && state.snapshot) {
      updateHud(state.snapshot);
    }
    scheduleCanvasResize();
  }

  function setCompactMode(compact) {
    state.isCompactMode = Boolean(compact);
    if (state.isCompactMode && state.isInspectorOpen) {
      setInspectorOpen(false);
    }
    if (dom.appShell) {
      dom.appShell.classList.toggle("is-compact", state.isCompactMode);
    }
    if (dom.btnCompact) {
      dom.btnCompact.classList.toggle("is-active", state.isCompactMode);
      dom.btnCompact.setAttribute("aria-pressed", String(state.isCompactMode));
    }
    scheduleCanvasResize();
  }

  function setToyActive(active) {
    state.toyActive = Boolean(active);
    if (state.toyActive) {
      state.isPointerDown = false;
      state.startedOnCat = false;
      state.activePetZone = 0;
      if (dom.canvas) {
        dom.canvas.classList.remove("is-petting");
      }
    }
    runWasmAction(
      "cat_set_toy",
      (ex) => ex.cat_set_toy(state.toyActive ? 1 : 0, state.toyX, state.toyY, 0),
      false
    );
  }

  function cycleLampMode() {
    state.lampModeIndex = (state.lampModeIndex + 1) % LAMP_MODE_LABELS.length;
    runWasmAction("cat_toggle_lamp", (ex) => ex.cat_toggle_lamp(), true);
  }

  function scheduleCanvasResize() {
    window.requestAnimationFrame(() => {
      if (state.renderer) {
        state.renderer.resize();
        if (state.snapshot) {
          state.renderer.render(state.snapshot, performance.now());
        }
      }
    });
  }

  function computeNormalizedPointer(clientX, clientY) {
    if (state.renderer && state.snapshot && typeof state.renderer.hitTestZone === "function") {
      const hit = state.renderer.hitTestZone(clientX, clientY, state.snapshot);
      if (hit && Number.isFinite(hit.xNorm) && Number.isFinite(hit.yNorm)) {
        return {
          xNorm: clamp01(hit.xNorm),
          yNorm: clamp01(hit.yNorm),
          zoneId: Number.isInteger(hit.zoneId) ? hit.zoneId : 0,
        };
      }
    }
    const rect = dom.canvas.getBoundingClientRect();
    const xNorm = rect.width > 0 ? clamp01((clientX - rect.left) / rect.width) : 0.5;
    const yNorm = rect.height > 0 ? clamp01((clientY - rect.top) / rect.height) : 0.5;
    return { xNorm, yNorm, zoneId: 0 };
  }

  function computePointerSpeed(xNorm, yNorm, nowPerf) {
    if (state.lastPointerMovePerf <= 0) {
      return 0;
    }
    const dt = (nowPerf - state.lastPointerMovePerf) / 1000;
    if (dt <= 0.0005) {
      return state.pointerSpeed;
    }
    const dist = Math.hypot(xNorm - state.pointerX, yNorm - state.pointerY);
    return Math.min(dist / dt, 12);
  }

  function handleCanvasPointerDown(event) {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    noteInteraction();
    const nowPerf = performance.now();
    const hit = computeNormalizedPointer(event.clientX, event.clientY);

    state.pointerDownClientX = event.clientX;
    state.pointerDownClientY = event.clientY;
    state.pointerDragDist = 0;
    state.pointerX = hit.xNorm;
    state.pointerY = hit.yNorm;
    state.lastPointerMovePerf = nowPerf;

    if (dom.canvas && typeof dom.canvas.setPointerCapture === "function") {
      try {
        dom.canvas.setPointerCapture(event.pointerId);
      } catch (_err) {
        state.pointerDragDist = 0;
      }
    }

    if (state.toyActive) {
      state.toyX = hit.xNorm;
      state.toyY = hit.yNorm;
      state.toySpeed = 0.6;
      state.wasmExports.cat_set_toy(1, state.toyX, state.toyY, state.toySpeed);
      state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, state.toySpeed, 0, 0);
      return;
    }

    state.isPointerDown = true;
    state.startedOnCat = hit.zoneId > 0;
    state.activePetZone = hit.zoneId;

    if (state.startedOnCat) {
      state.pointerSpeed = 0.35;
      if (dom.canvas) {
        dom.canvas.classList.add("is-petting");
      }
      state.wasmExports.cat_set_pointer(
        hit.xNorm,
        hit.yNorm,
        state.pointerSpeed,
        1,
        hit.zoneId
      );
    } else {
      state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, 0, 0, 0);
    }
  }

  function handleCanvasPointerMove(event) {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    noteInteraction();
    const nowPerf = performance.now();
    const hit = computeNormalizedPointer(event.clientX, event.clientY);
    const speed = computePointerSpeed(hit.xNorm, hit.yNorm, nowPerf);

    if (state.isPointerDown) {
      state.pointerDragDist = Math.max(
        state.pointerDragDist,
        Math.hypot(
          event.clientX - state.pointerDownClientX,
          event.clientY - state.pointerDownClientY
        )
      );
    }

    state.pointerX = hit.xNorm;
    state.pointerY = hit.yNorm;
    state.pointerSpeed = speed;
    state.lastPointerMovePerf = nowPerf;

    if (state.toyActive) {
      state.toyX = hit.xNorm;
      state.toyY = hit.yNorm;
      state.toySpeed = speed;
      state.wasmExports.cat_set_toy(1, state.toyX, state.toyY, speed);
      state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, speed, 0, 0);
      return;
    }

    if (state.isPointerDown && hit.zoneId > 0) {
      state.activePetZone = hit.zoneId;
      if (dom.canvas) {
        dom.canvas.classList.add("is-petting");
      }
      state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, speed, 1, hit.zoneId);
      return;
    }

    if (state.isPointerDown) {
      state.activePetZone = 0;
      if (dom.canvas) {
        dom.canvas.classList.remove("is-petting");
      }
      state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, speed, 0, 0);
      return;
    }

    state.wasmExports.cat_set_pointer(hit.xNorm, hit.yNorm, speed, 0, hit.zoneId);

    if (dom.canvas && state.renderer && state.snapshot) {
      const roomAction =
        typeof state.renderer.hitTestRoomAction === "function"
          ? state.renderer.hitTestRoomAction(event.clientX, event.clientY, state.snapshot)
          : null;
      dom.canvas.classList.toggle("is-clickable", hit.zoneId > 0 || roomAction !== null);
    }
  }

  function handleCanvasPointerUp(event) {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    const wasOnCat = state.startedOnCat;
    const dragDist = state.pointerDragDist;

    state.isPointerDown = false;
    state.startedOnCat = false;
    state.activePetZone = 0;
    state.pointerSpeed = 0;
    if (dom.canvas) {
      dom.canvas.classList.remove("is-petting");
    }

    state.wasmExports.cat_set_pointer(state.pointerX, state.pointerY, 0, 0, 0);

    if (!state.toyActive && !wasOnCat && dragDist < 10 && state.renderer && state.snapshot) {
      if (typeof state.renderer.hitTestRoomAction === "function") {
        const roomAction = state.renderer.hitTestRoomAction(
          event.clientX,
          event.clientY,
          state.snapshot
        );
        if (roomAction === "food") {
          runWasmAction("cat_serve_food", (ex) => ex.cat_serve_food(0), true);
        } else if (roomAction === "water") {
          runWasmAction("cat_refresh_water", (ex) => ex.cat_refresh_water(), true);
        } else if (roomAction === "lamp") {
          cycleLampMode();
        } else if (roomAction === "tray") {
          runWasmAction("cat_tidy_tray", (ex) => ex.cat_tidy_tray(), true);
        }
      }
    }
  }

  function handleCanvasPointerLeave() {
    if (!state.wasmReady || !state.wasmExports) {
      return;
    }
    if (dom.canvas) {
      dom.canvas.classList.remove("is-clickable");
    }
    if (!state.isPointerDown) {
      state.pointerSpeed = 0;
      state.wasmExports.cat_set_pointer(state.pointerX, state.pointerY, 0, 0, 0);
    }
  }

  function handleExportFile() {
    if (!state.wasmReady) {
      return;
    }
    noteInteraction();
    try {
      const bytes = exportSaveBytes();
      const blob = new Blob([bytes], { type: "application/octet-stream" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "cat-companion.cat";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showNotice(`Saved cat-companion.cat (${bytes.length} bytes).`);
    } catch (err) {
      showNotice(`Export failed: ${err.message}`);
    }
  }

  async function handleImportFile(file) {
    if (!state.wasmReady || !file) {
      return;
    }
    noteInteraction();
    try {
      const buffer = await file.arrayBuffer();
      const bytes = new Uint8Array(buffer);
      const result = importSaveBytes(bytes, Date.now());
      if (!result.ok) {
        showNotice(`Could not load ${file.name}: invalid .cat file (code ${result.code}).`);
        return;
      }
      if (state.renderer && state.snapshot) {
        state.renderer.render(state.snapshot, performance.now());
      }
      if (state.audio && state.snapshot) {
        state.audio.update(state.snapshot);
      }
      updateHud(state.snapshot);
      persistToLocalStorage(true);
      showNotice(`Loaded ${file.name} (${bytes.length} bytes).`);
    } catch (err) {
      showNotice(`Import failed: ${err.message}`);
    }
  }

  function handleVisibilityChange() {
    if (!state.wasmReady) {
      return;
    }
    if (document.hidden) {
      state.hiddenSinceMs = Date.now();
      stopLoop();
      updateFpsBadge(0, "paused");
      persistToLocalStorage(true);
      return;
    }

    const hiddenSince = state.hiddenSinceMs;
    state.hiddenSinceMs = 0;
    if (hiddenSince > 0) {
      const elapsedSecs = Math.max(0, Math.floor((Date.now() - hiddenSince) / 1000));
      if (elapsedSecs > 0) {
        try {
          assertStatus(
            state.wasmExports.cat_advance_offline_secs(elapsedSecs),
            "cat_advance_offline_secs"
          );
          state.dismissedOfflineText = "";
        } catch (err) {
          showNotice(`Catch-up failed: ${err.message}`);
        }
      }
    }

    noteInteraction();
    try {
      refreshAndRenderNow(performance.now());
    } catch (err) {
      showFatalError("Resume Failed", err.message);
      return;
    }
    startLoop();
  }

  function bindUiEvents() {
    if (dom.breedSelect) {
      dom.breedSelect.addEventListener("change", () => {
        const breedId = Number.parseInt(dom.breedSelect.value, 10);
        if (Number.isInteger(breedId) && breedId >= 0 && breedId <= 7) {
          runWasmAction("cat_set_breed", (ex) => ex.cat_set_breed(breedId), true);
        }
      });
    }

    if (dom.clockScrubber) {
      dom.clockScrubber.addEventListener("pointerdown", () => {
        state.isScrubbingClock = true;
      });
      dom.clockScrubber.addEventListener("pointerup", () => {
        state.isScrubbingClock = false;
      });
      dom.clockScrubber.addEventListener("input", () => {
        const hour = Number.parseFloat(dom.clockScrubber.value);
        if (!Number.isFinite(hour)) {
          return;
        }
        state.isClockLive = false;
        if (dom.btnClockLive) {
          dom.btnClockLive.classList.remove("is-active");
          dom.btnClockLive.setAttribute("aria-pressed", "false");
        }
        runWasmAction("cat_set_clock_hour", (ex) => ex.cat_set_clock_hour(hour), false);
      });
    }

    if (dom.btnClockLive) {
      dom.btnClockLive.addEventListener("click", () => {
        state.isClockLive = true;
        dom.btnClockLive.classList.add("is-active");
        dom.btnClockLive.setAttribute("aria-pressed", "true");
        runWasmAction("cat_set_clock_hour", (ex) => ex.cat_set_clock_hour(-1.0), false);
      });
    }

    if (dom.btnSkip8h) {
      dom.btnSkip8h.addEventListener("click", () => {
        state.dismissedOfflineText = "";
        runWasmAction(
          "cat_advance_offline_secs",
          (ex) => ex.cat_advance_offline_secs(EIGHT_HOURS_SECS),
          true
        );
      });
    }

    if (dom.btnSkip3d) {
      dom.btnSkip3d.addEventListener("click", () => {
        state.dismissedOfflineText = "";
        runWasmAction(
          "cat_advance_offline_secs",
          (ex) => ex.cat_advance_offline_secs(THREE_DAYS_SECS),
          true
        );
      });
    }

    if (dom.btnMute) {
      dom.btnMute.addEventListener("click", () => {
        noteInteraction();
        if (!state.audio) {
          return;
        }
        const nextMuted = !state.audio.isMuted();
        state.audio.setMuted(nextMuted);
        dom.btnMute.classList.toggle("is-muted", nextMuted);
        dom.btnMute.setAttribute("aria-pressed", String(nextMuted));
        if (dom.muteLabel) {
          dom.muteLabel.textContent = nextMuted ? "Muted" : "Sound";
        }
      });
    }

    if (dom.btnCompact) {
      dom.btnCompact.addEventListener("click", () => {
        noteInteraction();
        setCompactMode(!state.isCompactMode);
      });
    }

    if (dom.btnExitCompact) {
      dom.btnExitCompact.addEventListener("click", () => {
        noteInteraction();
        setCompactMode(false);
      });
    }

    if (dom.btnSaveExport) {
      dom.btnSaveExport.addEventListener("click", handleExportFile);
    }

    if (dom.btnSaveImport && dom.saveFileInput) {
      dom.btnSaveImport.addEventListener("click", () => {
        noteInteraction();
        dom.saveFileInput.click();
      });
      dom.saveFileInput.addEventListener("change", () => {
        const file = dom.saveFileInput.files && dom.saveFileInput.files[0];
        dom.saveFileInput.value = "";
        if (file) {
          void handleImportFile(file);
        }
      });
    }

    if (dom.btnInspector) {
      dom.btnInspector.addEventListener("click", () => {
        noteInteraction();
        setInspectorOpen(!state.isInspectorOpen);
      });
    }

    if (dom.btnInspectorClose) {
      dom.btnInspectorClose.addEventListener("click", () => {
        noteInteraction();
        setInspectorOpen(false);
      });
    }

    if (dom.inspectorDrawer) {
      dom.inspectorDrawer.addEventListener("transitionend", () => {
        scheduleCanvasResize();
      });
    }

    if (dom.toastOffline) {
      dom.toastOffline.addEventListener("click", () => {
        state.dismissedOfflineText = dom.toastOffline.textContent || "";
        dom.toastOffline.hidden = true;
      });
    }

    if (dom.btnFoodWet) {
      dom.btnFoodWet.addEventListener("click", () => {
        runWasmAction("cat_serve_food", (ex) => ex.cat_serve_food(0), true);
      });
    }

    if (dom.btnFoodDry) {
      dom.btnFoodDry.addEventListener("click", () => {
        runWasmAction("cat_serve_food", (ex) => ex.cat_serve_food(1), true);
      });
    }

    if (dom.btnFoodTreat) {
      dom.btnFoodTreat.addEventListener("click", () => {
        runWasmAction("cat_serve_food", (ex) => ex.cat_serve_food(2), true);
      });
    }

    if (dom.btnWaterRefresh) {
      dom.btnWaterRefresh.addEventListener("click", () => {
        runWasmAction("cat_refresh_water", (ex) => ex.cat_refresh_water(), true);
      });
    }

    if (dom.btnWaterMove) {
      dom.btnWaterMove.addEventListener("click", () => {
        runWasmAction(
          "cat_toggle_water_placement",
          (ex) => ex.cat_toggle_water_placement(),
          true
        );
      });
    }

    if (dom.btnBowlStyle) {
      dom.btnBowlStyle.addEventListener("click", () => {
        runWasmAction("cat_toggle_bowl_style", (ex) => ex.cat_toggle_bowl_style(), true);
      });
    }

    if (dom.btnToyToggle) {
      dom.btnToyToggle.addEventListener("click", () => {
        setToyActive(!state.toyActive);
      });
    }

    if (dom.btnBrush) {
      dom.btnBrush.addEventListener("click", () => {
        runWasmAction("cat_brush_stroke", (ex) => ex.cat_brush_stroke(), false);
      });
    }

    if (dom.btnSlowBlink) {
      dom.btnSlowBlink.addEventListener("click", () => {
        runWasmAction("cat_slow_blink", (ex) => ex.cat_slow_blink(), false);
      });
    }

    if (dom.btnLamp) {
      dom.btnLamp.addEventListener("click", cycleLampMode);
    }

    if (dom.btnTidyTray) {
      dom.btnTidyTray.addEventListener("click", () => {
        runWasmAction("cat_tidy_tray", (ex) => ex.cat_tidy_tray(), true);
      });
    }

    if (dom.canvas) {
      dom.canvas.addEventListener("pointerdown", handleCanvasPointerDown);
      dom.canvas.addEventListener("pointermove", handleCanvasPointerMove);
      dom.canvas.addEventListener("pointerup", handleCanvasPointerUp);
      dom.canvas.addEventListener("pointercancel", handleCanvasPointerUp);
      dom.canvas.addEventListener("pointerleave", handleCanvasPointerLeave);
    }

    window.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && state.toyActive) {
        setToyActive(false);
      }
    });

    window.addEventListener("resize", scheduleCanvasResize);
    if (typeof window.ResizeObserver === "function" && dom.canvasWrap) {
      const observer = new window.ResizeObserver(() => {
        scheduleCanvasResize();
      });
      observer.observe(dom.canvasWrap);
    }

    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("beforeunload", () => {
      persistToLocalStorage(true);
      if (state.audio && typeof state.audio.dispose === "function") {
        state.audio.dispose();
      }
    });
  }

  window.__CAT_APP__ = {
    getSnapshot() {
      return state.snapshot;
    },
    isWasmReady() {
      return state.wasmReady;
    },
    exportSaveBase64() {
      return bytesToBase64(exportSaveBytes());
    },
    importSaveBase64(b64) {
      if (!state.wasmReady) {
        return false;
      }
      let bytes;
      try {
        bytes = base64ToBytes(b64);
      } catch (_err) {
        return false;
      }
      const result = importSaveBytes(bytes, Date.now());
      if (!result.ok) {
        return false;
      }
      if (state.renderer && state.snapshot) {
        state.renderer.render(state.snapshot, performance.now());
      }
      if (state.audio && state.snapshot) {
        state.audio.update(state.snapshot);
      }
      updateHud(state.snapshot);
      persistToLocalStorage(true);
      return true;
    },
  };

  async function bootstrap() {
    bindUiEvents();

    if (!dom.canvas) {
      showFatalError("Canvas Missing", "Expected #cat-canvas element in DOM.");
      return;
    }
    if (typeof window.CatRenderer !== "function") {
      showFatalError(
        "Renderer Unavailable",
        "window.CatRenderer failed to load from renderer.js."
      );
      return;
    }

    state.renderer = new window.CatRenderer(dom.canvas);
    state.renderer.resize();

    if (typeof window.CatAudio === "function") {
      state.audio = new window.CatAudio();
    }

    let exportsObj;
    try {
      exportsObj = await instantiateWasm();
      validateExports(exportsObj);
    } catch (err) {
      showFatalError("WASM Load Failed", err.message);
      return;
    }

    state.wasmExports = exportsObj;
    const nowMs = Date.now();
    const [lo, hi] = splitU64Ms(nowMs);
    const tzOffset = localTzOffsetMin();
    const seed = generateSeed();

    try {
      assertStatus(exportsObj.cat_init(0, lo, hi, tzOffset, seed), "cat_init");
      state.wasmReady = true;
      restoreFromLocalStorage(nowMs);
      state.lastInteractionPerf = performance.now();
      refreshAndRenderNow(state.lastInteractionPerf);
    } catch (err) {
      showFatalError("WASM Initialization Failed", err.message);
      return;
    }

    state.autoSaveTimerId = window.setInterval(() => {
      if (!document.hidden) {
        persistToLocalStorage(true);
      }
    }, AUTO_SAVE_INTERVAL_MS);

    if (document.hidden) {
      state.hiddenSinceMs = Date.now();
      updateFpsBadge(0, "paused");
    } else {
      startLoop();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      void bootstrap();
    });
  } else {
    void bootstrap();
  }
})();
