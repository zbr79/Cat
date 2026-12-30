(() => {
  "use strict";

  const GAIN_FLOOR = 0.00001;
  const FOUNTAIN_TARGET_GAIN = 0.28;
  const INHALE_SPLIT = 0.42;
  const EXHALE_SPAN = 1.0 - INHALE_SPLIT;
  const PENDING_TTL_MS = 250;
  const MAX_RING_DRAIN = 16;

  // 9 canonical v4 breeds (index 0..8 + string ID aliases)
  const BREED_VOICES = [
    { id: "01_ragdoll",          f0Scale: 0.96, formantScale: 0.98, nasality: 0.35, breathiness: 0.65, purrF0: 25.4, purrRough: 0.28 },
    { id: "02_bsh_blue_white",   f0Scale: 0.89, formantScale: 0.92, nasality: 0.25, breathiness: 0.44, purrF0: 25.0, purrRough: 0.34 },
    { id: "03_blh_cream_white",  f0Scale: 0.92, formantScale: 0.95, nasality: 0.30, breathiness: 0.58, purrF0: 25.2, purrRough: 0.30 },
    { id: "04_ginger_tabby",     f0Scale: 1.00, formantScale: 1.02, nasality: 0.45, breathiness: 0.38, purrF0: 26.2, purrRough: 0.38 },
    { id: "05_persian_oddeye",   f0Scale: 1.04, formantScale: 1.06, nasality: 0.32, breathiness: 0.68, purrF0: 26.4, purrRough: 0.26 },
    { id: "06_golden_tabby",     f0Scale: 1.01, formantScale: 1.03, nasality: 0.42, breathiness: 0.45, purrF0: 26.0, purrRough: 0.35 },
    { id: "07_tuxedo_longhair",  f0Scale: 1.03, formantScale: 1.04, nasality: 0.52, breathiness: 0.36, purrF0: 26.3, purrRough: 0.36 },
    { id: "08_silver_chinchilla",f0Scale: 1.08, formantScale: 1.09, nasality: 0.40, breathiness: 0.56, purrF0: 26.8, purrRough: 0.28 },
    { id: "09_seal_himalayan",   f0Scale: 1.06, formantScale: 1.05, nasality: 0.78, breathiness: 0.32, purrF0: 25.8, purrRough: 0.40 },
  ];

  const PAW_PITCH_MAP = {
    0: 1.00, 1: 1.00, 2: 1.03, 3: 0.94, 4: 0.96,
    None: 1.00, FL: 1.00, FrontLeft: 1.00,
    FR: 1.03, FrontRight: 1.03,
    BL: 0.94, HindLeft: 0.94, HL: 0.94,
    BR: 0.96, HindRight: 0.96, HR: 0.96,
  };

  function clamp(v, lo, hi) {
    if (!Number.isFinite(v)) return lo;
    return v < lo ? lo : v > hi ? hi : v;
  }

  function wrapUnit(v) {
    if (!Number.isFinite(v)) return 0;
    const w = v % 1;
    return w < 0 ? w + 1 : w;
  }

  function wrapSignedUnit(delta) {
    let d = delta % 1;
    if (d > 0.5) d -= 1;
    if (d < -0.5) d += 1;
    return d;
  }

  function jitter(scale) {
    return 1 + (Math.random() * 2 - 1) * scale;
  }

  function nowMs() {
    if (typeof performance !== "undefined" && typeof performance.now === "function") {
      return performance.now();
    }
    return Date.now();
  }

  function resolveBreedVoice(breed) {
    if (breed && typeof breed === "object" && Number.isFinite(breed.f0_scale || breed.f0Scale)) {
      return {
        id: String(breed.id || "custom"),
        f0Scale: clamp(Number(breed.f0_scale ?? breed.f0Scale), 0.75, 1.3),
        formantScale: clamp(Number(breed.formant_scale ?? breed.formantScale ?? 1.0), 0.8, 1.25),
        nasality: clamp(Number(breed.nasality ?? 0.4), 0.0, 1.0),
        breathiness: clamp(Number(breed.breathiness ?? 0.45), 0.0, 1.0),
        purrF0: clamp(Number(breed.purr_f0_hz ?? breed.purrF0 ?? 25.8), 23.0, 29.0),
        purrRough: clamp(Number(breed.purr_roughness ?? breed.purrRough ?? 0.32), 0.1, 0.8),
      };
    }
    if (typeof breed === "number" && Number.isFinite(breed)) {
      const idx = ((Math.trunc(breed) % BREED_VOICES.length) + BREED_VOICES.length) % BREED_VOICES.length;
      return BREED_VOICES[idx];
    }
    if (typeof breed === "string") {
      const low = breed.toLowerCase();
      for (let i = 0; i < BREED_VOICES.length; i += 1) {
        if (BREED_VOICES[i].id === low || low.includes(BREED_VOICES[i].id.slice(3))) {
          return BREED_VOICES[i];
        }
      }
      if (low.includes("siamese") || low.includes("himalayan")) return BREED_VOICES[8];
      if (low.includes("bsh") || low.includes("britishshorthair")) return BREED_VOICES[1];
      if (low.includes("blh") || low.includes("britishlonghair")) return BREED_VOICES[2];
      if (low.includes("orange") || low.includes("ginger")) return BREED_VOICES[3];
      if (low.includes("persian")) return BREED_VOICES[4];
      if (low.includes("golden")) return BREED_VOICES[5];
      if (low.includes("tuxedo")) return BREED_VOICES[6];
      if (low.includes("chinchilla") || low.includes("russian")) return BREED_VOICES[7];
    }
    return BREED_VOICES[0];
  }

  function normalizeSurface(surface) {
    if (surface === 1 || surface === "WovenRug" || surface === "rug" || surface === "Rug") return "WovenRug";
    if (surface === 2 || surface === "Ceramic") return "Ceramic";
    if (surface === 3 || surface === "Sisal") return "Sisal";
    if (surface === 4 || surface === "Cardboard") return "Cardboard";
    if (surface === 5 || surface === "Cloth") return "Cloth";
    return "Wood";
  }

  function normalizeVocalKind(kind) {
    if (!kind || kind === "None") return null;
    switch (kind) {
      case "Trill":
      case "TrillGreet":
      case "PurrTrillCombo":
        return "TrillGreet";
      case "ChirpQuestion":
        return "ChirpQuestion";
      case "MeowSoft":
        return "MeowSoft";
      case "MeowDemand":
        return "MeowDemand";
      case "Chatter":
      case "BirdChatter":
        return "Chatter";
      case "HissSoft":
        return "HissSoft";
      case "LowGrowlSoft":
        return "LowGrowlSoft";
      case "YawnSqueak":
        return "YawnSqueak";
      case "SighSleep":
        return "SighSleep";
      default:
        return null;
    }
  }

  function normalizeFoleyKind(kind) {
    if (!kind || kind === "None") return null;
    switch (kind) {
      case "KibbleCrunch":
      case "WetLick":
      case "WaterLap":
      case "GroomLick":
      case "ScratchSisal":
      case "PawStep":
      case "SniffPuff":
      case "WaterDip":
      case "PawScrape":
      case "ClothKnead":
      case "SoftThump":
      case "ToyBat":
      case "TailThump":
      case "SkinRipple":
      case "BowlPlace":
      case "WaterPour":
        return kind;
      default:
        return null;
    }
  }

  function rampExp(param, target, now, duration, floor) {
    if (!param) return;
    const safeNow = Number.isFinite(now) ? now : 0;
    const safeDur = Math.max(0.008, duration);
    const safeTarget = Math.max(floor, Number.isFinite(target) ? target : floor);
    if (typeof param.cancelAndHoldAtTime === "function") {
      param.cancelAndHoldAtTime(safeNow);
      if (param.value < floor) {
        param.setValueAtTime(floor, safeNow);
      }
    } else if (typeof param.cancelScheduledValues === "function") {
      param.cancelScheduledValues(safeNow);
      param.setValueAtTime(Math.max(floor, Number.isFinite(param.value) ? param.value : floor), safeNow);
    }
    if (typeof param.exponentialRampToValueAtTime === "function") {
      param.exponentialRampToValueAtTime(safeTarget, safeNow + safeDur);
    } else if (typeof param.setValueAtTime === "function") {
      param.setValueAtTime(safeTarget, safeNow + safeDur);
    }
  }

  function buildPinkNoiseBuffer(ctx, seconds) {
    const length = Math.max(1024, Math.floor(ctx.sampleRate * seconds));
    const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < length; i += 1) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + white * 0.0555179;
      b1 = 0.99332 * b1 + white * 0.0750759;
      b2 = 0.96900 * b2 + white * 0.1538520;
      b3 = 0.86650 * b3 + white * 0.3104856;
      b4 = 0.55000 * b4 + white * 0.5329522;
      b5 = -0.7616 * b5 - white * 0.0168980;
      data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11;
      b6 = white * 0.115926;
    }
    const fadeSamples = Math.min(2048, Math.floor(length * 0.05));
    for (let i = 0; i < fadeSamples; i += 1) {
      const t = i / fadeSamples;
      const tailIdx = length - fadeSamples + i;
      data[tailIdx] = data[tailIdx] * (1 - t) + data[i] * t;
    }
    return buffer;
  }

  function buildWhiteNoiseBuffer(ctx, seconds) {
    const length = Math.max(1024, Math.floor(ctx.sampleRate * seconds));
    const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < length; i += 1) {
      data[i] = Math.random() * 2 - 1;
    }
    return buffer;
  }

  // Asymmetric Rosenberg-like glottal waveform via Fourier harmonics (zero raw pure-sine dialtone!)
  function buildGlottalWave(ctx, harmonicRollOff) {
    if (typeof ctx.createPeriodicWave !== "function") return null;
    const count = 14;
    const real = new Float32Array(count);
    const imag = new Float32Array(count);
    for (let k = 1; k < count; k += 1) {
      const amp = 1.0 / Math.pow(k, harmonicRollOff);
      // Slight phase skew emulates rounded laryngeal glottal opening/closing asymmetry
      const phase = 0.22 * k;
      real[k] = amp * Math.sin(phase) * 0.45;
      imag[k] = -amp * Math.cos(phase);
    }
    try {
      return ctx.createPeriodicWave(real, imag, { disableNormalization: false });
    } catch (_err) {
      return null;
    }
  }

  function randomBufferOffset(buffer, clipDuration) {
    const maxOffset = Math.max(0, buffer.duration - clipDuration - 0.05);
    return maxOffset > 0 ? Math.random() * maxOffset : 0;
  }

  class CatAudioV4 {
    constructor(opts) {
      const o = opts && typeof opts === "object" ? opts : {};
      this._ctx = o.audioContext || null;
      this._supported = true;
      this._disposed = false;
      this._muted = Boolean(o.muted);
      this._volume = clamp(o.volume !== undefined ? Number(o.volume) : 0.85, 0, 1);
      this._lastError = null;

      // Monotonic sequence cursors for zero-drop ring buffer + legacy fallback
      this._lastEventSeq = 0;
      this._lastVocalSeq = 0;
      this._lastFoleySeq = 0;
      this._drainedCount = 0;
      this._playedLog = [];
      this._recordLog = Boolean(o.recordLog);

      // 250 ms TTL pending FIFO so first-click sounds are never swallowed by async resume()
      this._pendingEvents = [];

      // Breed acoustic profile
      this._breedVoice = resolveBreedVoice(o.breed !== undefined ? o.breed : 0);

      // Continuous purr / breath PLL state (eliminates 5 Hz staircase stutter!)
      this._localBreathPhase = 0;
      this._breathBpm = 24;
      this._purrIntensity = 0;
      this._solicitationWeight = 0;
      this._fountainOn = false;
      this._lastUpdateMs = nowMs();

      // Spatialization
      this._pan = 0;
      this._distanceM = 0.85;

      // Audio-to-visual sync telemetry (read by pose_graph_v4 Stage 7!)
      this._visSync = {
        jawOpen: 0,
        throatPulse: 0,
        tongueOut: 0,
        purrEnv: 0,
        breathInhale: 0,
        breathExhale: 0,
        activeVocal: null,
        vocalTimeLeft: 0,
        vocalPeakJaw: 0,
        vocalDuration: 0,
      };

      this._pinkBuffer = null;
      this._whiteBuffer = null;
      this._glottalVoiceWave = null;
      this._glottalPurrWave = null;
      this._graph = null;
      this._persistentSources = [];

      if (this._ctx) {
        this._buildGraph();
      }
    }

    setBreed(breed) {
      this._breedVoice = resolveBreedVoice(breed);
      return this._breedVoice;
    }

    getBreedVoice() {
      return this._breedVoice;
    }

    setSpatial(pan, distanceM) {
      this._pan = clamp(Number(pan), -0.85, 0.85);
      this._distanceM = clamp(Number(distanceM), 0.15, 6.0);
      if (!this._ctx || !this._graph) return;
      const now = this._ctx.currentTime;
      if (this._graph.sfxPanner && this._graph.sfxPanner.pan) {
        this._graph.sfxPanner.pan.setTargetAtTime(this._pan, now, 0.04);
      }
      if (this._graph.purrPanner && this._graph.purrPanner.pan) {
        this._graph.purrPanner.pan.setTargetAtTime(this._pan * 0.35, now, 0.06);
      }
      const distGain = clamp(1.0 / (1.0 + 0.32 * Math.max(0, this._distanceM - 0.35)), 0.32, 1.0);
      rampExp(this._graph.sfxDistGain.gain, distGain, now, 0.05, GAIN_FLOOR);
    }

    unlock() {
      if (this._disposed || !this._supported) return false;
      if (!this._ctx) {
        const AudioCtx = globalThis.AudioContext || globalThis.webkitAudioContext;
        if (!AudioCtx) {
          this._supported = false;
          return false;
        }
        try {
          this._ctx = new AudioCtx();
        } catch (err) {
          this._lastError = err;
          this._supported = false;
          return false;
        }
        this._buildGraph();
      }
      if (this._ctx.state === "suspended" && typeof this._ctx.resume === "function") {
        const resumeResult = this._ctx.resume();
        if (resumeResult && typeof resumeResult.then === "function") {
          resumeResult.then(
            () => {
              this._applyMasterGain(0.015);
              this._flushPendingEvents();
            },
            (err) => {
              this._lastError = err;
            }
          );
        }
      } else {
        this._applyMasterGain(0.015);
        this._flushPendingEvents();
      }
      return true;
    }

    setMuted(muted) {
      this._muted = Boolean(muted);
      this._applyMasterGain(0.045);
    }

    isMuted() {
      return this._muted;
    }

    setVolume(volume) {
      this._volume = clamp(Number(volume), 0, 1);
      this._applyMasterGain(0.045);
    }

    getVolume() {
      return this._volume;
    }

    getVisualSync() {
      return {
        jawOpen: this._visSync.jawOpen,
        throatPulse: this._visSync.throatPulse,
        tongueOut: this._visSync.tongueOut,
        purrEnv: this._visSync.purrEnv,
        breathInhale: this._visSync.breathInhale,
        breathExhale: this._visSync.breathExhale,
        activeVocal: this._visSync.activeVocal,
        breathPhase: this._localBreathPhase,
      };
    }

    getStats() {
      return {
        lastEventSeq: this._lastEventSeq,
        lastVocalSeq: this._lastVocalSeq,
        lastFoleySeq: this._lastFoleySeq,
        drainedCount: this._drainedCount,
        pendingCount: this._pendingEvents.length,
        purrIntensity: this._purrIntensity,
        breathPhase: this._localBreathPhase,
        breedId: this._breedVoice.id,
        hpfHz: 18,
        playedLog: this._playedLog,
      };
    }

    // Direct trigger API for 1:1 IK paw touchdowns from pose_graph_v4
    triggerPawStep(surface, paw, intensity, pitchBias) {
      const ev = {
        type: "foley",
        kind: "PawStep",
        surface: normalizeSurface(surface),
        paw: paw !== undefined ? paw : "FL",
        intensity: clamp(intensity !== undefined ? Number(intensity) : 0.65, 0.12, 1.0),
        pitchBias: clamp(pitchBias !== undefined ? Number(pitchBias) : 1.0, 0.82, 1.22),
        tickOffsetS: 0,
      };
      this._dispatchOrQueueEvent(ev);
    }

    playVocal(kind, opts) {
      const norm = normalizeVocalKind(kind);
      if (!norm) return false;
      const o = opts && typeof opts === "object" ? opts : {};
      this._dispatchOrQueueEvent({
        type: "vocal",
        kind: norm,
        intensity: clamp(o.intensity !== undefined ? Number(o.intensity) : 0.85, 0.1, 1.0),
        pitchBias: clamp(o.pitchBias !== undefined ? Number(o.pitchBias) : 1.0, 0.82, 1.22),
        tickOffsetS: clamp(Number(o.tickOffsetS || 0), 0, 0.05),
      });
      return true;
    }

    playFoley(kind, opts) {
      const norm = normalizeFoleyKind(kind);
      if (!norm) return false;
      const o = opts && typeof opts === "object" ? opts : {};
      this._dispatchOrQueueEvent({
        type: "foley",
        kind: norm,
        surface: normalizeSurface(o.surface),
        paw: o.paw !== undefined ? o.paw : "None",
        intensity: clamp(o.intensity !== undefined ? Number(o.intensity) : 0.8, 0.1, 1.0),
        pitchBias: clamp(o.pitchBias !== undefined ? Number(o.pitchBias) : 1.0, 0.82, 1.22),
        tickOffsetS: clamp(Number(o.tickOffsetS || 0), 0, 0.05),
      });
      return true;
    }

    // Main 60 Hz drainer: drains ALL 8-slot ring buffer events monotonically + updates PLL purr/breath
    update(snapshot, dtOverride) {
      if (this._disposed || !snapshot || typeof snapshot !== "object") return 0;

      const tNowMs = nowMs();
      const dt = Number.isFinite(dtOverride)
        ? clamp(dtOverride, 0.001, 0.1)
        : clamp((tNowMs - this._lastUpdateMs) / 1000, 0.001, 0.1);
      this._lastUpdateMs = tNowMs;

      const audio = snapshot.audio && typeof snapshot.audio === "object" ? snapshot.audio : null;
      const room = snapshot.room && typeof snapshot.room === "object" ? snapshot.room : null;
      const cat = snapshot.cat && typeof snapshot.cat === "object" ? snapshot.cat : null;

      if (audio && audio.breed_voice) {
        this._breedVoice = resolveBreedVoice(audio.breed_voice);
      } else if (snapshot.breed !== undefined) {
        this._breedVoice = resolveBreedVoice(snapshot.breed);
      }

      // Advance internal PLL breathing clock cleanly even under low-Hz snapshots
      if (cat && Number.isFinite(cat.breathing_bpm)) {
        this._breathBpm = clamp(cat.breathing_bpm, 10, 48);
      }
      this._localBreathPhase = wrapUnit(this._localBreathPhase + (this._breathBpm / 60.0) * dt);
      if (audio && Number.isFinite(audio.breathing_phase)) {
        const targetPhase = wrapUnit(audio.breathing_phase);
        const err = wrapSignedUnit(targetPhase - this._localBreathPhase);
        this._localBreathPhase = wrapUnit(this._localBreathPhase + err * clamp(dt * 4.5, 0, 1));
      }

      // Decay audio-visual sync envelope
      if (this._visSync.vocalTimeLeft > 0) {
        this._visSync.vocalTimeLeft = Math.max(0, this._visSync.vocalTimeLeft - dt);
        const dur = Math.max(0.05, this._visSync.vocalDuration);
        const u = 1.0 - this._visSync.vocalTimeLeft / dur;
        const env = Math.sin(Math.PI * clamp(u, 0, 1));
        this._visSync.jawOpen = this._visSync.vocalPeakJaw * env;
        if (this._visSync.vocalTimeLeft <= 0) {
          this._visSync.activeVocal = null;
          this._visSync.jawOpen = 0;
          this._visSync.tongueOut = 0;
        }
      } else {
        this._visSync.jawOpen *= Math.exp(-dt * 12.0);
        this._visSync.tongueOut *= Math.exp(-dt * 10.0);
      }

      // Drain 8-slot AudioEvent ring buffer (zero event loss!)
      const drained = [];
      if (audio) {
        const ring = Array.isArray(audio.audio_events)
          ? audio.audio_events
          : Array.isArray(audio.events)
          ? audio.events
          : null;

        if (ring && ring.length > 0) {
          // Sort copy by seq ascending so out-of-order ring wrap still drains strictly monotonically
          const sorted = [];
          let maxSeqInRing = 0;
          for (let i = 0; i < Math.min(ring.length, MAX_RING_DRAIN); i += 1) {
            const raw = ring[i];
            if (!raw || typeof raw !== "object") continue;
            const seq = Math.trunc(Number(raw.seq));
            if (!Number.isFinite(seq) || seq <= 0) continue;
            if (seq > maxSeqInRing) maxSeqInRing = seq;
            sorted.push({ raw, seq });
          }
          // Handle simulation reset (ring seq dropped well below cursor)
          if (maxSeqInRing > 0 && maxSeqInRing < this._lastEventSeq) {
            this._lastEventSeq = 0;
          }
          sorted.sort((a, b) => a.seq - b.seq);
          for (let i = 0; i < sorted.length; i += 1) {
            const item = sorted[i];
            if (item.seq <= this._lastEventSeq) continue;
            this._lastEventSeq = item.seq;
            const parsed = this._parseRingEvent(item.raw);
            if (parsed) {
              drained.push(parsed);
            }
          }
          // Sync legacy seqs so fallback never double-fires
          if (Number.isFinite(audio.vocal_seq)) this._lastVocalSeq = Math.trunc(audio.vocal_seq);
          if (Number.isFinite(audio.foley_seq)) this._lastFoleySeq = Math.trunc(audio.foley_seq);
        } else {
          // Legacy scalar fallback when ring buffer is absent
          if (typeof audio.vocal_seq === "number" && Number.isFinite(audio.vocal_seq)) {
            const seq = Math.trunc(audio.vocal_seq);
            if (seq > this._lastVocalSeq) {
              this._lastVocalSeq = seq;
              const vk = normalizeVocalKind(audio.vocal_event);
              if (vk) drained.push({ type: "vocal", kind: vk, intensity: 0.85, pitchBias: 1.0, tickOffsetS: 0 });
            } else if (seq < this._lastVocalSeq) {
              this._lastVocalSeq = seq;
            }
          }
          if (typeof audio.foley_seq === "number" && Number.isFinite(audio.foley_seq)) {
            const seq = Math.trunc(audio.foley_seq);
            if (seq > this._lastFoleySeq) {
              this._lastFoleySeq = seq;
              const fk = normalizeFoleyKind(audio.foley_event);
              if (fk) {
                drained.push({
                  type: "foley",
                  kind: fk,
                  surface: normalizeSurface(audio.surface),
                  paw: audio.paw || "None",
                  intensity: 0.8,
                  pitchBias: 1.0,
                  tickOffsetS: 0,
                });
              }
            } else if (seq < this._lastFoleySeq) {
              this._lastFoleySeq = seq;
            }
          }
        }
      }

      // Compute continuous dual-phase purr & breath state (also updates visual sync)
      if (audio) {
        this._computePurrBreathState(audio, dt);
      }

      for (let i = 0; i < drained.length; i += 1) {
        this._drainedCount += 1;
        this._dispatchOrQueueEvent(drained[i]);
      }

      if (this._ctx && this._graph) {
        const now = this._ctx.currentTime;
        if (audio) {
          this._applyPurrGraph(now);
        }
        if (room && room.fountain_active !== undefined) {
          this._updateFountain(Boolean(room.fountain_active), now);
        }
        if (this._ctx.state === "running") {
          this._flushPendingEvents();
        }
      }

      return drained.length;
    }

    _parseRingEvent(raw) {
      let kindStr = "";
      let explicitType = null;
      if (typeof raw.kind === "string") {
        kindStr = raw.kind;
      } else if (raw.kind && typeof raw.kind === "object") {
        if (typeof raw.kind.Vocal === "string") {
          kindStr = raw.kind.Vocal;
          explicitType = "vocal";
        } else if (typeof raw.kind.Foley === "string") {
          kindStr = raw.kind.Foley;
          explicitType = "foley";
        }
      }
      const vk = explicitType !== "foley" ? normalizeVocalKind(kindStr) : null;
      if (vk) {
        return {
          seq: raw.seq,
          type: "vocal",
          kind: vk,
          intensity: clamp(Number(raw.intensity !== undefined ? raw.intensity : 0.85), 0.1, 1.0),
          pitchBias: clamp(Number(raw.pitch_mul ?? raw.pitch_bias ?? raw.pitchBias ?? 1.0), 0.8, 1.25),
          tickOffsetS: clamp(Number(raw.tick_offset_s ?? raw.tickOffsetS ?? 0), 0, 0.05),
        };
      }
      const fk = explicitType !== "vocal" ? normalizeFoleyKind(kindStr) : null;
      if (fk) {
        return {
          seq: raw.seq,
          type: "foley",
          kind: fk,
          surface: normalizeSurface(raw.surface),
          paw: raw.paw !== undefined ? raw.paw : "None",
          intensity: clamp(Number(raw.intensity !== undefined ? raw.intensity : 0.8), 0.1, 1.0),
          pitchBias: clamp(Number(raw.pitch_mul ?? raw.pitch_bias ?? raw.pitchBias ?? 1.0), 0.8, 1.25),
          tickOffsetS: clamp(Number(raw.tick_offset_s ?? raw.tickOffsetS ?? 0), 0, 0.05),
        };
      }
      return null;
    }

    _dispatchOrQueueEvent(ev) {
      this._updateVisualSyncForEvent(ev);
      if (this._recordLog) {
        this._playedLog.push(ev);
        if (this._playedLog.length > 128) this._playedLog.shift();
      }
      if (this._muted || this._volume <= GAIN_FLOOR) return;
      if (!this._ctx || !this._graph || this._ctx.state !== "running") {
        // Buffer inside 250 ms TTL FIFO so first-click resume plays cleanly!
        this._pendingEvents.push({ ev, stampMs: nowMs() });
        if (this._pendingEvents.length > 16) this._pendingEvents.shift();
        return;
      }
      this._executeEvent(ev, this._ctx.currentTime + (ev.tickOffsetS || 0));
    }

    _flushPendingEvents() {
      if (!this._ctx || !this._graph || this._ctx.state !== "running") return;
      if (this._muted || this._volume <= GAIN_FLOOR) {
        this._pendingEvents.length = 0;
        return;
      }
      const cutoff = nowMs() - PENDING_TTL_MS;
      const baseNow = this._ctx.currentTime;
      let offset = 0;
      while (this._pendingEvents.length > 0) {
        const item = this._pendingEvents.shift();
        if (item.stampMs < cutoff) continue;
        this._executeEvent(item.ev, baseNow + offset);
        offset += 0.006;
      }
    }

    _updateVisualSyncForEvent(ev) {
      if (ev.type === "vocal") {
        this._visSync.activeVocal = ev.kind;
        switch (ev.kind) {
          case "MeowSoft":
            this._visSync.vocalDuration = 0.36; this._visSync.vocalTimeLeft = 0.36; this._visSync.vocalPeakJaw = 0.48; break;
          case "MeowDemand":
            this._visSync.vocalDuration = 0.58; this._visSync.vocalTimeLeft = 0.58; this._visSync.vocalPeakJaw = 0.78; break;
          case "TrillGreet":
          case "ChirpQuestion":
            this._visSync.vocalDuration = 0.34; this._visSync.vocalTimeLeft = 0.34; this._visSync.vocalPeakJaw = 0.14; break;
          case "Chatter":
            this._visSync.vocalDuration = 0.48; this._visSync.vocalTimeLeft = 0.48; this._visSync.vocalPeakJaw = 0.52; break;
          case "HissSoft":
            this._visSync.vocalDuration = 0.42; this._visSync.vocalTimeLeft = 0.42; this._visSync.vocalPeakJaw = 0.85; break;
          case "YawnSqueak":
            this._visSync.vocalDuration = 1.55; this._visSync.vocalTimeLeft = 1.55; this._visSync.vocalPeakJaw = 0.96; this._visSync.tongueOut = 0.42; break;
          default:
            this._visSync.vocalDuration = 0.30; this._visSync.vocalTimeLeft = 0.30; this._visSync.vocalPeakJaw = 0.28; break;
        }
      } else if (ev.type === "foley") {
        if (ev.kind === "KibbleCrunch") {
          this._visSync.jawOpen = Math.max(this._visSync.jawOpen, 0.32);
        } else if (ev.kind === "WaterLap" || ev.kind === "WetLick") {
          this._visSync.jawOpen = Math.max(this._visSync.jawOpen, 0.26);
          this._visSync.tongueOut = 0.92;
        } else if (ev.kind === "GroomLick") {
          this._visSync.jawOpen = Math.max(this._visSync.jawOpen, 0.30);
          this._visSync.tongueOut = 0.84;
        }
      }
    }

    _executeEvent(ev, now) {
      if (ev.type === "vocal") {
        this._playVocalNow(ev.kind, now, ev.intensity, ev.pitchBias);
      } else if (ev.type === "foley") {
        this._playFoleyNow(ev.kind, now, ev.surface, ev.paw, ev.intensity, ev.pitchBias);
      }
    }

    dispose() {
      if (this._disposed) return;
      this._disposed = true;
      for (let i = 0; i < this._persistentSources.length; i += 1) {
        const src = this._persistentSources[i];
        try { src.stop(); } catch (err) { this._lastError = err; }
        try { src.disconnect(); } catch (err) { this._lastError = err; }
      }
      this._persistentSources = [];
      if (this._graph) {
        try {
          this._graph.masterGain.disconnect();
          this._graph.limiter.disconnect();
        } catch (err) {
          this._lastError = err;
        }
        this._graph = null;
      }
      const ctx = this._ctx;
      this._ctx = null;
      this._pinkBuffer = null;
      this._whiteBuffer = null;
      this._glottalVoiceWave = null;
      this._glottalPurrWave = null;
      if (ctx && ctx.state !== "closed" && typeof ctx.close === "function") {
        try {
          const r = ctx.close();
          if (r && typeof r.catch === "function") r.catch((err) => { this._lastError = err; });
        } catch (err) {
          this._lastError = err;
        }
      }
    }

    _applyMasterGain(duration) {
      if (!this._ctx || !this._graph) return;
      const now = this._ctx.currentTime;
      const target = this._muted ? GAIN_FLOOR : Math.max(GAIN_FLOOR, this._volume);
      rampExp(this._graph.masterGain.gain, target, now, duration, GAIN_FLOOR);
    }

    _buildGraph() {
      const ctx = this._ctx;
      const now = ctx.currentTime;

      this._pinkBuffer = buildPinkNoiseBuffer(ctx, 3.6);
      this._whiteBuffer = buildWhiteNoiseBuffer(ctx, 1.8);
      this._glottalVoiceWave = buildGlottalWave(ctx, 1.35);
      this._glottalPurrWave = buildGlottalWave(ctx, 1.65);

      // Soft look-ahead master limiter (-2 dB threshold, gentle knee)
      const limiter = ctx.createDynamicsCompressor();
      limiter.threshold.setValueAtTime(-3.5, now);
      limiter.knee.setValueAtTime(10, now);
      limiter.ratio.setValueAtTime(6, now);
      limiter.attack.setValueAtTime(0.003, now);
      limiter.release.setValueAtTime(0.11, now);

      const masterGain = ctx.createGain();
      masterGain.gain.setValueAtTime(this._muted ? GAIN_FLOOR : Math.max(GAIN_FLOOR, this._volume), now);
      limiter.connect(masterGain);
      masterGain.connect(ctx.destination);

      // Separate SFX spatial bus + warm 4-tap early-reflection micro-room send
      const sfxBus = ctx.createGain();
      sfxBus.gain.setValueAtTime(1.0, now);

      const sfxDistGain = ctx.createGain();
      sfxDistGain.gain.setValueAtTime(0.88, now);

      const sfxPanner = typeof ctx.createStereoPanner === "function" ? ctx.createStereoPanner() : null;
      sfxBus.connect(sfxDistGain);
      if (sfxPanner) {
        sfxDistGain.connect(sfxPanner);
        sfxPanner.connect(limiter);
      } else {
        sfxDistGain.connect(limiter);
      }

      // 4-tap warm studio early reflections (7.3, 13.1, 19.7, 29.3 ms, LPF 2.5 kHz, wet ~-21 dB)
      const roomSend = ctx.createGain();
      roomSend.gain.setValueAtTime(0.085, now);
      const roomLpf = ctx.createBiquadFilter();
      roomLpf.type = "lowpass";
      roomLpf.frequency.setValueAtTime(2500, now);
      sfxDistGain.connect(roomSend);
      roomSend.connect(roomLpf);

      if (typeof ctx.createDelay === "function") {
        const tapTimes = [0.0073, 0.0131, 0.0197, 0.0293];
        const tapGains = [0.42, 0.30, 0.21, 0.14];
        for (let i = 0; i < tapTimes.length; i += 1) {
          const dly = ctx.createDelay(0.05);
          dly.delayTime.setValueAtTime(tapTimes[i], now);
          const tg = ctx.createGain();
          tg.gain.setValueAtTime(tapGains[i], now);
          roomLpf.connect(dly);
          dly.connect(tg);
          tg.connect(limiter);
        }
      }

      // Dedicated Purr bus (bypasses aggressive SFX pumping, gentle stereo width ±0.35)
      const purrBus = ctx.createGain();
      purrBus.gain.setValueAtTime(1.0, now);
      const purrPanner = typeof ctx.createStereoPanner === "function" ? ctx.createStereoPanner() : null;
      if (purrPanner) {
        purrBus.connect(purrPanner);
        purrPanner.connect(limiter);
      } else {
        purrBus.connect(limiter);
      }

      // ── Purr Glottal Engine (25-27 Hz, 18 Hz DC blocker fixing -6.6 dB HPF kill!) ──
      const purrOsc1 = ctx.createOscillator();
      if (this._glottalPurrWave && typeof purrOsc1.setPeriodicWave === "function") {
        purrOsc1.setPeriodicWave(this._glottalPurrWave);
      } else {
        purrOsc1.type = "triangle";
      }
      purrOsc1.frequency.setValueAtTime(this._breedVoice.purrF0, now);

      const purrOsc2 = ctx.createOscillator();
      purrOsc2.type = "triangle";
      purrOsc2.frequency.setValueAtTime(this._breedVoice.purrF0 * 2.0, now);

      // Slow organic laryngeal jitter LFOs (breaks synthetic machine-hum regularity!)
      const jitterLfo1 = ctx.createOscillator();
      jitterLfo1.type = "sine";
      jitterLfo1.frequency.setValueAtTime(0.67, now);
      const jitterDepth1 = ctx.createGain();
      jitterDepth1.gain.setValueAtTime(0.55, now);

      const jitterLfo2 = ctx.createOscillator();
      jitterLfo2.type = "sine";
      jitterLfo2.frequency.setValueAtTime(1.73, now);
      const jitterDepth2 = ctx.createGain();
      jitterDepth2.gain.setValueAtTime(0.32, now);

      jitterLfo1.connect(jitterDepth1);
      jitterLfo2.connect(jitterDepth2);
      jitterDepth1.connect(purrOsc1.frequency);
      jitterDepth2.connect(purrOsc1.frequency);

      const purrGain1 = ctx.createGain();
      purrGain1.gain.setValueAtTime(0.46, now);
      const purrGain2 = ctx.createGain();
      purrGain2.gain.setValueAtTime(0.22, now);

      // Pink-noise rumble AM-modulated by glottal purr rate
      const rumbleNoise = ctx.createBufferSource();
      rumbleNoise.buffer = this._pinkBuffer;
      rumbleNoise.loop = true;

      const rumbleLpf = ctx.createBiquadFilter();
      rumbleLpf.type = "lowpass";
      rumbleLpf.frequency.setValueAtTime(420, now);
      rumbleLpf.Q.setValueAtTime(0.75, now);

      const rumbleModGain = ctx.createGain();
      rumbleModGain.gain.setValueAtTime(0.52, now);
      const rumbleModDepth = ctx.createGain();
      rumbleModDepth.gain.setValueAtTime(0.44, now);
      const rumbleLevel = ctx.createGain();
      rumbleLevel.gain.setValueAtTime(0.56, now);

      const purrSum = ctx.createGain();
      purrSum.gain.setValueAtTime(1.0, now);

      // Parallel chest body LPF (115 Hz) + tracheal formant BP (165-245 Hz)
      const purrWarmLpf = ctx.createBiquadFilter();
      purrWarmLpf.type = "lowpass";
      purrWarmLpf.frequency.setValueAtTime(118, now);
      purrWarmLpf.Q.setValueAtTime(0.7, now);
      const purrWarmGain = ctx.createGain();
      purrWarmGain.gain.setValueAtTime(0.84, now);

      const purrFormant = ctx.createBiquadFilter();
      purrFormant.type = "bandpass";
      purrFormant.frequency.setValueAtTime(185, now);
      purrFormant.Q.setValueAtTime(2.1, now);
      const purrFormantGain = ctx.createGain();
      purrFormantGain.gain.setValueAtTime(1.18, now);

      // CRITICAL FIX: 18 Hz gentle DC blocker (was 35 Hz Q=0.707 killing 26 Hz by -6.6 dB!)
      const purrDcBlocker = ctx.createBiquadFilter();
      purrDcBlocker.type = "highpass";
      purrDcBlocker.frequency.setValueAtTime(18, now);
      purrDcBlocker.Q.setValueAtTime(0.52, now);

      const purrOutGain = ctx.createGain();
      purrOutGain.gain.setValueAtTime(GAIN_FLOOR, now);

      purrOsc1.connect(purrGain1);
      purrOsc2.connect(purrGain2);
      purrGain1.connect(purrSum);
      purrGain2.connect(purrSum);

      rumbleNoise.connect(rumbleLpf);
      rumbleLpf.connect(rumbleModGain);
      purrOsc1.connect(rumbleModDepth);
      rumbleModDepth.connect(rumbleModGain.gain);
      rumbleModGain.connect(rumbleLevel);
      rumbleLevel.connect(purrSum);

      purrSum.connect(purrWarmLpf);
      purrWarmLpf.connect(purrWarmGain);
      purrWarmGain.connect(purrDcBlocker);

      purrSum.connect(purrFormant);
      purrFormant.connect(purrFormantGain);
      purrFormantGain.connect(purrDcBlocker);

      purrDcBlocker.connect(purrOutGain);
      purrOutGain.connect(purrBus);

      // ── Dual-Phase Nasal Breath Texture (BOTH Inhale & Exhale!) ──
      const breathNoise = ctx.createBufferSource();
      breathNoise.buffer = this._pinkBuffer;
      breathNoise.loop = true;

      // Inhale: cooler soft nasal draw (980-1260 Hz)
      const inhaleFilter = ctx.createBiquadFilter();
      inhaleFilter.type = "bandpass";
      inhaleFilter.frequency.setValueAtTime(1080, now);
      inhaleFilter.Q.setValueAtTime(1.35, now);
      const inhaleGain = ctx.createGain();
      inhaleGain.gain.setValueAtTime(GAIN_FLOOR, now);

      // Exhale: warmer soft sigh (580-840 Hz)
      const exhaleFilter = ctx.createBiquadFilter();
      exhaleFilter.type = "bandpass";
      exhaleFilter.frequency.setValueAtTime(690, now);
      exhaleFilter.Q.setValueAtTime(1.20, now);
      const exhaleGain = ctx.createGain();
      exhaleGain.gain.setValueAtTime(GAIN_FLOOR, now);

      breathNoise.connect(inhaleFilter);
      inhaleFilter.connect(inhaleGain);
      inhaleGain.connect(purrBus);

      breathNoise.connect(exhaleFilter);
      exhaleFilter.connect(exhaleGain);
      exhaleGain.connect(purrBus);

      // ── Organic Solicitation Cry embedded in hungry purr (formant-filtered glottal, NOT pure sine!) ──
      const solOsc = ctx.createOscillator();
      if (this._glottalVoiceWave && typeof solOsc.setPeriodicWave === "function") {
        solOsc.setPeriodicWave(this._glottalVoiceWave);
      } else {
        solOsc.type = "sawtooth";
      }
      solOsc.frequency.setValueAtTime(355, now);

      const solModGain = ctx.createGain();
      solModGain.gain.setValueAtTime(0.60, now);
      const solModDepth = ctx.createGain();
      solModDepth.gain.setValueAtTime(0.32, now);

      const solF1 = ctx.createBiquadFilter();
      solF1.type = "bandpass";
      solF1.frequency.setValueAtTime(480, now);
      solF1.Q.setValueAtTime(3.0, now);

      const solF2 = ctx.createBiquadFilter();
      solF2.type = "bandpass";
      solF2.frequency.setValueAtTime(1180, now);
      solF2.Q.setValueAtTime(2.6, now);
      const solF2Gain = ctx.createGain();
      solF2Gain.gain.setValueAtTime(0.24, now);

      const solGain = ctx.createGain();
      solGain.gain.setValueAtTime(GAIN_FLOOR, now);

      solOsc.connect(solModGain);
      purrOsc1.connect(solModDepth);
      solModDepth.connect(solModGain.gain);
      solModGain.connect(solF1);
      solModGain.connect(solF2);
      solF1.connect(solGain);
      solF2.connect(solF2Gain);
      solF2Gain.connect(solGain);
      solGain.connect(purrBus);

      // ── Ambient Water Fountain (soft natural stream) ──
      const fountainNoise = ctx.createBufferSource();
      fountainNoise.buffer = this._pinkBuffer;
      fountainNoise.loop = true;

      const fountainBody = ctx.createBiquadFilter();
      fountainBody.type = "bandpass";
      fountainBody.frequency.setValueAtTime(1120, now);
      fountainBody.Q.setValueAtTime(1.1, now);
      const fountainBodyGain = ctx.createGain();
      fountainBodyGain.gain.setValueAtTime(0.65, now);

      const fountainShimmer = ctx.createBiquadFilter();
      fountainShimmer.type = "bandpass";
      fountainShimmer.frequency.setValueAtTime(2700, now);
      fountainShimmer.Q.setValueAtTime(2.4, now);
      const fountainShimmerGain = ctx.createGain();
      fountainShimmerGain.gain.setValueAtTime(0.32, now);

      const fountainLfo = ctx.createOscillator();
      fountainLfo.type = "sine";
      fountainLfo.frequency.setValueAtTime(0.41, now);
      const fountainLfoDepth = ctx.createGain();
      fountainLfoDepth.gain.setValueAtTime(340, now);

      const fountainOutGain = ctx.createGain();
      fountainOutGain.gain.setValueAtTime(GAIN_FLOOR, now);

      fountainNoise.connect(fountainBody);
      fountainBody.connect(fountainBodyGain);
      fountainBodyGain.connect(fountainOutGain);
      fountainNoise.connect(fountainShimmer);
      fountainShimmer.connect(fountainShimmerGain);
      fountainShimmerGain.connect(fountainOutGain);
      fountainLfo.connect(fountainLfoDepth);
      fountainLfoDepth.connect(fountainShimmer.frequency);
      fountainOutGain.connect(limiter);

      purrOsc1.start(now);
      purrOsc2.start(now);
      jitterLfo1.start(now);
      jitterLfo2.start(now);
      rumbleNoise.start(now, 0);
      breathNoise.start(now, 1.15);
      solOsc.start(now);
      fountainNoise.start(now, 2.25);
      fountainLfo.start(now);

      this._persistentSources = [
        purrOsc1, purrOsc2, jitterLfo1, jitterLfo2,
        rumbleNoise, breathNoise, solOsc, fountainNoise, fountainLfo,
      ];

      this._graph = {
        limiter,
        masterGain,
        sfxBus,
        sfxDistGain,
        sfxPanner,
        purrBus,
        purrPanner,
        purrOsc1,
        purrOsc2,
        purrGain2,
        purrFormant,
        purrDcBlocker,
        purrOutGain,
        inhaleFilter,
        inhaleGain,
        exhaleFilter,
        exhaleGain,
        solOsc,
        solF1,
        solF2,
        solGain,
        fountainOutGain,
      };
    }

    _computePurrBreathState(audio, dt) {
      const targetPurr = clamp(Number(audio.purr_intensity || 0), 0, 1);
      // Smooth 180 ms taper on purr exit (zero abrupt cutoff pop!)
      const rate = targetPurr > this._purrIntensity ? 6.5 : 8.5;
      this._purrIntensity += (targetPurr - this._purrIntensity) * (1.0 - Math.exp(-rate * dt));
      if (this._purrIntensity < 0.001) this._purrIntensity = 0;

      this._solicitationWeight = clamp(Number(audio.solicitation_weight || 0), 0, 1);

      const phase = this._localBreathPhase;
      // Soft phase-boundary overlap eliminates harsh V-notch between inhale and exhale
      const isInhale = phase < INHALE_SPLIT;
      const uIn = isInhale ? phase / INHALE_SPLIT : 0;
      const uEx = isInhale ? 0 : (phase - INHALE_SPLIT) / EXHALE_SPAN;

      const inhaleArc = isInhale ? Math.sin(Math.PI * uIn) : 0;
      const exhaleArc = isInhale ? 0 : Math.sin(Math.PI * uEx);
      // Smooth continuous bridge floor (0.42 minimum instead of harsh 0.24 trough!)
      const breathBody = 0.42 + 0.58 * Math.pow(inhaleArc, 0.72) + 0.50 * Math.pow(exhaleArc, 0.82);

      this._visSync.breathInhale = inhaleArc;
      this._visSync.breathExhale = exhaleArc;
      this._visSync.purrEnv = this._purrIntensity * breathBody;
      this._visSync.throatPulse = this._purrIntensity * (0.55 + 0.45 * Math.sin(nowMs() * 0.001 * Math.PI * 2 * this._breedVoice.purrF0));
    }

    _applyPurrGraph(now) {
      const g = this._graph;
      const bv = this._breedVoice;
      const intensity = this._purrIntensity;
      const solicitation = this._solicitationWeight;
      const inhaleArc = this._visSync.breathInhale;
      const exhaleArc = this._visSync.breathExhale;
      const breathBody = 0.42 + 0.58 * Math.pow(inhaleArc, 0.72) + 0.50 * Math.pow(exhaleArc, 0.82);
      const rampDur = 0.045;

      // Authentic 25-27 Hz purr pitch rises gently on inhale, relaxes on exhale
      const f0 = clamp(bv.purrF0 + 1.15 * inhaleArc - 0.75 * exhaleArc, 24.0, 28.2);
      const formantFreq = (178 + 56 * inhaleArc - 28 * exhaleArc) * bv.formantScale;

      rampExp(g.purrOsc1.frequency, f0, now, rampDur, 20);
      rampExp(g.purrOsc2.frequency, f0 * 2.0, now, rampDur, 40);
      rampExp(g.purrFormant.frequency, formantFreq, now, rampDur, 120);

      const harmonicLift = 1.0 + 0.24 * inhaleArc;
      rampExp(g.purrGain2.gain, (0.18 + bv.purrRough * 0.14) * harmonicLift, now, rampDur, GAIN_FLOOR);

      const purrTarget = intensity > 0.004 ? intensity * breathBody * 0.36 : GAIN_FLOOR;
      rampExp(g.purrOutGain.gain, purrTarget, now, rampDur, GAIN_FLOOR);

      // Dual-phase nasal breath texture: BOTH inhale (cooler) and exhale (warmer) are softly audible!
      const breathAmt = 0.55 + bv.breathiness * 0.65;
      const inhaleTarget = intensity > 0.004
        ? intensity * Math.pow(inhaleArc, 0.85) * 0.082 * breathAmt
        : GAIN_FLOOR;
      const exhaleTarget = intensity > 0.004
        ? intensity * Math.pow(exhaleArc, 1.05) * 0.102 * breathAmt
        : GAIN_FLOOR;

      rampExp(g.inhaleFilter.frequency, (980 + 260 * inhaleArc) * bv.formantScale, now, rampDur, 450);
      rampExp(g.inhaleGain.gain, inhaleTarget, now, rampDur, GAIN_FLOOR);

      rampExp(g.exhaleFilter.frequency, (610 + 200 * exhaleArc) * bv.formantScale, now, rampDur, 320);
      rampExp(g.exhaleGain.gain, exhaleTarget, now, rampDur, GAIN_FLOOR);

      // Organic formant-filtered solicitation cry
      if (intensity > 0.005 && solicitation > 0.05) {
        const solMix = clamp((solicitation - 0.05) / 0.95, 0, 1);
        const solFreq = (340 + 75 * inhaleArc - 35 * exhaleArc) * bv.f0Scale;
        const solEnv = 0.32 + 0.68 * Math.max(inhaleArc, exhaleArc);
        rampExp(g.solOsc.frequency, solFreq, now, rampDur, 220);
        rampExp(g.solF1.frequency, (460 + 140 * inhaleArc) * bv.formantScale, now, rampDur, 260);
        rampExp(g.solF2.frequency, (1120 + 220 * inhaleArc) * bv.formantScale, now, rampDur, 600);
        rampExp(g.solGain.gain, solMix * intensity * solEnv * 0.072, now, rampDur, GAIN_FLOOR);
      } else {
        rampExp(g.solGain.gain, GAIN_FLOOR, now, rampDur, GAIN_FLOOR);
      }
    }

    _updateFountain(active, now) {
      if (active === this._fountainOn) return;
      this._fountainOn = active;
      const target = active ? FOUNTAIN_TARGET_GAIN : GAIN_FLOOR;
      rampExp(this._graph.fountainOutGain.gain, target, now, 0.35, GAIN_FLOOR);
    }

    _playVocalNow(kind, now, intensity, pitchBias) {
      const t0 = now + 0.003;
      const bv = this._breedVoice;
      const pMul = bv.f0Scale * clamp(pitchBias || 1.0, 0.82, 1.22);
      const gainMul = clamp(intensity || 0.85, 0.15, 1.0);
      switch (kind) {
        case "TrillGreet":
          this._synthTrillGreet(t0, pMul, gainMul, false);
          break;
        case "ChirpQuestion":
          this._synthTrillGreet(t0, pMul * 1.12, gainMul * 0.92, true);
          break;
        case "MeowSoft":
          this._synthMeow(t0, 440 * pMul, 635 * pMul, 405 * pMul, 0.35, 0.30 * gainMul, false);
          break;
        case "MeowDemand":
          this._synthMeow(t0, 420 * pMul, 745 * pMul, 395 * pMul, 0.56, 0.40 * gainMul, true);
          break;
        case "Chatter":
          this._synthChatter(t0, pMul, gainMul);
          break;
        case "HissSoft":
          this._synthHissSoft(t0, gainMul);
          break;
        case "LowGrowlSoft":
          this._synthLowGrowl(t0, pMul, gainMul);
          break;
        case "YawnSqueak":
          this._synthYawnSqueak(t0, pMul, gainMul);
          break;
        case "SighSleep":
          this._synthSighSleep(t0, gainMul);
          break;
        default:
          break;
      }
    }

    _playFoleyNow(kind, now, surface, paw, intensity, pitchBias) {
      const t0 = now + 0.002;
      const gainMul = clamp(intensity || 0.8, 0.12, 1.0);
      const pMul = clamp(pitchBias || 1.0, 0.82, 1.22);
      switch (kind) {
        case "KibbleCrunch":
          this._synthKibbleCrunch(t0, gainMul);
          break;
        case "WetLick":
          this._synthWetLick(t0, gainMul);
          break;
        case "WaterLap":
          this._synthWaterLap(t0, gainMul);
          break;
        case "GroomLick":
          this._synthGroomLick(t0, gainMul);
          break;
        case "ScratchSisal":
          this._synthScratchSisal(t0, gainMul);
          break;
        case "PawStep":
          this._synthPawStep(t0, surface, paw, gainMul, pMul);
          break;
        case "SniffPuff":
          this._synthSniffPuff(t0, gainMul);
          break;
        case "WaterDip":
          this._synthWaterDip(t0, gainMul);
          break;
        case "PawScrape":
          this._synthPawScrape(t0, surface, gainMul);
          break;
        case "ClothKnead":
          this._synthClothKnead(t0, gainMul);
          break;
        case "SoftThump":
        case "TailThump":
          this._synthSoftThump(t0, kind === "TailThump" ? 0.95 * gainMul : 0.65 * gainMul);
          break;
        case "ToyBat":
          this._synthToyBat(t0, gainMul);
          break;
        case "SkinRipple":
          this._synthSkinRipple(t0, gainMul);
          break;
        case "BowlPlace":
          this._synthBowlPing(t0, 0.24 * gainMul);
          break;
        case "WaterPour":
          this._synthWaterPour(t0, gainMul);
          break;
        default:
          break;
      }
    }

    _createGlottalOsc(freq, t0) {
      const osc = this._ctx.createOscillator();
      if (this._glottalVoiceWave && typeof osc.setPeriodicWave === "function") {
        osc.setPeriodicWave(this._glottalVoiceWave);
      } else {
        osc.type = "triangle";
      }
      osc.frequency.setValueAtTime(Math.max(40, freq), t0);
      return osc;
    }

    // 3-formant vocal tract + aspiration noise + delayed vibrato (zero dialtone pure sine!)
    _synthMeow(t0, fStart, fPeak, fEnd, dur, peakGain, demanding) {
      const ctx = this._ctx;
      const bv = this._breedVoice;
      const pScale = jitter(0.035);
      const fs = bv.formantScale;
      const tOpen = t0 + dur * 0.14;
      const tPeak = t0 + dur * 0.42;
      const tEnd = t0 + dur;

      // Glottal source with /m/->/i/->/a/->/o/->/u/ pitch contour
      const osc = this._createGlottalOsc(fStart * 0.92 * pScale, t0);
      osc.frequency.exponentialRampToValueAtTime(fStart * pScale, tOpen);
      osc.frequency.exponentialRampToValueAtTime(fPeak * pScale, tPeak);
      osc.frequency.exponentialRampToValueAtTime(fEnd * pScale, tEnd);

      const sourceSum = ctx.createGain();
      sourceSum.gain.setValueAtTime(1.0, t0);
      osc.connect(sourceSum);

      // Delayed vibrato (swells in after 75 ms instead of robotic constant sine from t=0)
      const vib = ctx.createOscillator();
      vib.type = "sine";
      vib.frequency.setValueAtTime(demanding ? 6.4 * jitter(0.05) : 5.4 * jitter(0.05), t0);
      const vibEnv = ctx.createGain();
      vibEnv.gain.setValueAtTime(0.01, t0);
      vibEnv.gain.linearRampToValueAtTime(demanding ? 11.5 : 6.5, t0 + Math.min(0.14, dur * 0.45));
      vib.connect(vibEnv);
      vibEnv.connect(osc.frequency);

      // Subtle f0/2 subharmonic grit on urgent MeowDemand
      let subOsc = null;
      if (demanding) {
        subOsc = this._createGlottalOsc(fStart * 0.5 * pScale, t0);
        subOsc.frequency.exponentialRampToValueAtTime(fPeak * 0.5 * pScale, tPeak);
        subOsc.frequency.exponentialRampToValueAtTime(fEnd * 0.5 * pScale, tEnd);
        const subGain = ctx.createGain();
        subGain.gain.setValueAtTime(0.14, t0);
        subOsc.connect(subGain);
        subGain.connect(sourceSum);
      }

      // 3-formant parallel vocal tract (F1, F2, F3 nasal resonance)
      const f1 = ctx.createBiquadFilter();
      f1.type = "bandpass";
      f1.frequency.setValueAtTime(360 * fs, t0);
      f1.frequency.exponentialRampToValueAtTime((demanding ? 960 : 820) * fs, tPeak);
      f1.frequency.exponentialRampToValueAtTime(450 * fs, tEnd);
      f1.Q.setValueAtTime(2.8, t0);

      const f2 = ctx.createBiquadFilter();
      f2.type = "bandpass";
      f2.frequency.setValueAtTime(1220 * fs, t0);
      f2.frequency.exponentialRampToValueAtTime((demanding ? 2250 : 1920) * fs, tPeak);
      f2.frequency.exponentialRampToValueAtTime(1080 * fs, tEnd);
      f2.Q.setValueAtTime(3.4, t0);
      const f2Gain = ctx.createGain();
      f2Gain.gain.setValueAtTime(0.46 + bv.nasality * 0.25, t0);

      const f3 = ctx.createBiquadFilter();
      f3.type = "bandpass";
      f3.frequency.setValueAtTime(2750 * fs, t0);
      f3.frequency.exponentialRampToValueAtTime(3250 * fs, tPeak);
      f3.frequency.exponentialRampToValueAtTime(2450 * fs, tEnd);
      f3.Q.setValueAtTime(4.0, t0);
      const f3Gain = ctx.createGain();
      f3Gain.gain.setValueAtTime(0.18 + bv.nasality * 0.22, t0);

      // Breath aspiration noise (onset & trailing sigh!)
      const asp = ctx.createBufferSource();
      asp.buffer = this._pinkBuffer;
      const aspBp = ctx.createBiquadFilter();
      aspBp.type = "bandpass";
      aspBp.frequency.setValueAtTime(1650 * fs, t0);
      aspBp.Q.setValueAtTime(1.1, t0);
      const aspGain = ctx.createGain();
      aspGain.gain.setValueAtTime(0.12 + bv.breathiness * 0.24, t0);
      asp.connect(aspBp);
      aspBp.connect(aspGain);
      aspGain.connect(sourceSum);

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(3900, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(peakGain * 0.55, tOpen);
      env.gain.exponentialRampToValueAtTime(peakGain, tPeak);
      env.gain.exponentialRampToValueAtTime(peakGain * 0.65, t0 + dur * 0.72);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, tEnd);

      sourceSum.connect(f1);
      sourceSum.connect(f2);
      sourceSum.connect(f3);
      f1.connect(lpf);
      f2.connect(f2Gain);
      f2Gain.connect(lpf);
      f3.connect(f3Gain);
      f3Gain.connect(lpf);
      lpf.connect(env);
      env.connect(this._graph.sfxBus);

      const stopAt = tEnd + 0.03;
      osc.onended = () => { env.disconnect(); };
      osc.start(t0);
      vib.start(t0);
      asp.start(t0, randomBufferOffset(this._pinkBuffer, dur + 0.04), dur + 0.03);
      osc.stop(stopAt);
      vib.stop(stopAt);
      if (subOsc) {
        subOsc.start(t0);
        subOsc.stop(stopAt);
      }
    }

    _synthTrillGreet(t0, pMul, gainMul, questionLift) {
      const ctx = this._ctx;
      const bv = this._breedVoice;
      const pScale = pMul * jitter(0.035);
      const fs = bv.formantScale;
      const dur = questionLift ? 0.30 : 0.36;

      const carrier = this._createGlottalOsc(265 * pScale, t0);
      carrier.frequency.exponentialRampToValueAtTime(435 * pScale, t0 + dur * 0.55);
      carrier.frequency.exponentialRampToValueAtTime((questionLift ? 650 : 570) * pScale, t0 + dur);

      // 26 Hz laryngeal trill flutter (AM + FM)
      const flutter = ctx.createOscillator();
      flutter.type = "sine";
      flutter.frequency.setValueAtTime(26.5 * jitter(0.06), t0);

      const fmDepth = ctx.createGain();
      fmDepth.gain.setValueAtTime(22, t0);
      const amGain = ctx.createGain();
      amGain.gain.setValueAtTime(0.55, t0);
      const amDepth = ctx.createGain();
      amDepth.gain.setValueAtTime(0.42, t0);

      // Nasal closed-mouth formants F1 + F2
      const f1 = ctx.createBiquadFilter();
      f1.type = "bandpass";
      f1.frequency.setValueAtTime(440 * fs, t0);
      f1.frequency.exponentialRampToValueAtTime(720 * fs, t0 + dur);
      f1.Q.setValueAtTime(2.2, t0);

      const f2 = ctx.createBiquadFilter();
      f2.type = "bandpass";
      f2.frequency.setValueAtTime(1180 * fs, t0);
      f2.frequency.exponentialRampToValueAtTime(1680 * fs, t0 + dur);
      f2.Q.setValueAtTime(2.8, t0);
      const f2Gain = ctx.createGain();
      f2Gain.gain.setValueAtTime(0.35 + bv.nasality * 0.2, t0);

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(2700, t0);

      // Soft nasal aspiration puff
      const puff = ctx.createBufferSource();
      puff.buffer = this._pinkBuffer;
      const puffBp = ctx.createBiquadFilter();
      puffBp.type = "bandpass";
      puffBp.frequency.setValueAtTime(1250, t0);
      puffBp.Q.setValueAtTime(1.4, t0);
      const puffGain = ctx.createGain();
      puffGain.gain.setValueAtTime(0.14 * (0.6 + bv.breathiness), t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.40 * gainMul, t0 + 0.036);
      env.gain.exponentialRampToValueAtTime(0.34 * gainMul, t0 + dur * 0.72);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      flutter.connect(fmDepth);
      fmDepth.connect(carrier.frequency);
      flutter.connect(amDepth);
      amDepth.connect(amGain.gain);

      carrier.connect(amGain);
      puff.connect(puffBp);
      puffBp.connect(puffGain);
      puffGain.connect(amGain);

      amGain.connect(f1);
      amGain.connect(f2);
      f1.connect(lpf);
      f2.connect(f2Gain);
      f2Gain.connect(lpf);
      lpf.connect(env);
      env.connect(this._graph.sfxBus);

      const stopAt = t0 + dur + 0.025;
      carrier.onended = () => { env.disconnect(); };
      carrier.start(t0);
      flutter.start(t0);
      puff.start(t0, randomBufferOffset(this._pinkBuffer, dur + 0.04), dur + 0.025);
      carrier.stop(stopAt);
      flutter.stop(stopAt);
    }

    _synthChatter(t0, pMul, gainMul) {
      const ctx = this._ctx;
      const count = 4 + Math.floor(Math.random() * 3); // 4-6 staccato ek-ek-ek bursts
      let cursor = t0;

      for (let i = 0; i < count; i += 1) {
        const burstDur = 0.038 + Math.random() * 0.020;
        const gap = (i % 2 === 1 ? 0.048 : 0.072) * jitter(0.24);
        const fStart = clamp((980 + (Math.random() * 2 - 1) * 170) * pMul, 740, 1450);
        const fEnd = clamp(fStart * 0.72, 560, 1020);

        const osc = this._createGlottalOsc(fStart, cursor);
        osc.frequency.exponentialRampToValueAtTime(fEnd, cursor + burstDur);

        const formant = ctx.createBiquadFilter();
        formant.type = "bandpass";
        formant.frequency.setValueAtTime(1180 * this._breedVoice.formantScale, cursor);
        formant.Q.setValueAtTime(3.0, cursor);

        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, cursor);
        env.gain.exponentialRampToValueAtTime(0.22 * gainMul, cursor + 0.005);
        // Abrupt glottal stop truncation
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, cursor + burstDur);

        osc.connect(formant);
        formant.connect(env);
        env.connect(this._graph.sfxBus);
        osc.onended = () => { env.disconnect(); };
        osc.start(cursor);
        osc.stop(cursor + burstDur + 0.01);

        // Crisp jaw-clack / voiceless consonant puff
        const click = ctx.createBufferSource();
        click.buffer = this._whiteBuffer;
        const clickBp = ctx.createBiquadFilter();
        clickBp.type = "bandpass";
        clickBp.frequency.setValueAtTime(2800 * jitter(0.14), cursor);
        clickBp.Q.setValueAtTime(2.4, cursor);
        const clickEnv = ctx.createGain();
        clickEnv.gain.setValueAtTime(GAIN_FLOOR, cursor);
        clickEnv.gain.exponentialRampToValueAtTime(0.095 * gainMul, cursor + 0.0025);
        clickEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, cursor + 0.014);

        click.connect(clickBp);
        clickBp.connect(clickEnv);
        clickEnv.connect(this._graph.sfxBus);
        click.onended = () => { clickEnv.disconnect(); };
        click.start(cursor, randomBufferOffset(this._whiteBuffer, 0.025), 0.02);

        cursor += burstDur + gap;
      }
    }

    _synthHissSoft(t0, gainMul) {
      const ctx = this._ctx;
      const dur = 0.40;

      // Dual-band turbulent sibilance (3.5-8.5 kHz + 1.6-2.8 kHz) with crisp <8 ms plosive onset
      const noise = ctx.createBufferSource();
      noise.buffer = this._whiteBuffer;

      const bpHigh = ctx.createBiquadFilter();
      bpHigh.type = "bandpass";
      bpHigh.frequency.setValueAtTime(5400 * jitter(0.08), t0);
      bpHigh.frequency.exponentialRampToValueAtTime(3400, t0 + dur);
      bpHigh.Q.setValueAtTime(0.95, t0);

      const bpMid = ctx.createBiquadFilter();
      bpMid.type = "bandpass";
      bpMid.frequency.setValueAtTime(2200 * jitter(0.06), t0);
      bpMid.frequency.exponentialRampToValueAtTime(1650, t0 + dur);
      bpMid.Q.setValueAtTime(1.4, t0);

      const midGain = ctx.createGain();
      midGain.gain.setValueAtTime(0.75, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.22 * gainMul, t0 + 0.007);
      env.gain.exponentialRampToValueAtTime(0.14 * gainMul, t0 + dur * 0.48);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      noise.connect(bpHigh);
      noise.connect(bpMid);
      bpHigh.connect(env);
      bpMid.connect(midGain);
      midGain.connect(env);
      env.connect(this._graph.sfxBus);
      noise.onended = () => { env.disconnect(); };
      noise.start(t0, randomBufferOffset(this._whiteBuffer, dur + 0.04), dur + 0.03);

      // Subtle pharyngeal sub-huff body (180-230 Hz)
      const huff = ctx.createBufferSource();
      huff.buffer = this._pinkBuffer;
      const huffBp = ctx.createBiquadFilter();
      huffBp.type = "bandpass";
      huffBp.frequency.setValueAtTime(205, t0);
      huffBp.Q.setValueAtTime(2.0, t0);
      const huffEnv = ctx.createGain();
      huffEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      huffEnv.gain.exponentialRampToValueAtTime(0.12 * gainMul, t0 + 0.015);
      huffEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur * 0.65);

      huff.connect(huffBp);
      huffBp.connect(huffEnv);
      huffEnv.connect(this._graph.sfxBus);
      huff.onended = () => { huffEnv.disconnect(); };
      huff.start(t0, randomBufferOffset(this._pinkBuffer, dur), dur * 0.7);
    }

    _synthLowGrowl(t0, pMul, gainMul) {
      const ctx = this._ctx;
      const dur = 0.52;
      const osc = this._createGlottalOsc(115 * pMul, t0);
      osc.frequency.exponentialRampToValueAtTime(92 * pMul, t0 + dur);
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(240, t0);
      bp.Q.setValueAtTime(1.8, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.18 * gainMul, t0 + 0.08);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
      osc.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      osc.onended = () => { env.disconnect(); };
      osc.start(t0);
      osc.stop(t0 + dur + 0.02);
    }

    // Authentic 1.5s feline yawn: soft inhale stretch -> peak hold -> descending nasal squeak -> jaw shut tick!
    _synthYawnSqueak(t0, pMul, gainMul) {
      const ctx = this._ctx;
      const pScale = pMul * jitter(0.04);
      const fs = this._breedVoice.formantScale;

      // Phase 1: Soft nasal inhale stretch (0..0.55 s)
      const inhale = ctx.createBufferSource();
      inhale.buffer = this._pinkBuffer;
      const inBp = ctx.createBiquadFilter();
      inBp.type = "bandpass";
      inBp.frequency.setValueAtTime(520 * fs, t0);
      inBp.frequency.exponentialRampToValueAtTime(920 * fs, t0 + 0.52);
      inBp.Q.setValueAtTime(1.4, t0);
      const inEnv = ctx.createGain();
      inEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      inEnv.gain.exponentialRampToValueAtTime(0.075 * gainMul, t0 + 0.24);
      inEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.58);
      inhale.connect(inBp);
      inBp.connect(inEnv);
      inEnv.connect(this._graph.sfxBus);
      inhale.onended = () => { inEnv.disconnect(); };
      inhale.start(t0, randomBufferOffset(this._pinkBuffer, 0.65), 0.62);

      // Phase 3: Descending formant-filtered nasal squeak + warm exhale (0.82..1.48 s)
      const tSq = t0 + 0.82;
      const sqDur = 0.62;
      const osc = this._createGlottalOsc(1040 * pScale, tSq);
      osc.frequency.exponentialRampToValueAtTime(440 * pScale, tSq + sqDur);

      const sqFormant = ctx.createBiquadFilter();
      sqFormant.type = "bandpass";
      sqFormant.frequency.setValueAtTime(1450 * fs, tSq);
      sqFormant.frequency.exponentialRampToValueAtTime(760 * fs, tSq + sqDur);
      sqFormant.Q.setValueAtTime(2.6, tSq);

      const sqEnv = ctx.createGain();
      sqEnv.gain.setValueAtTime(GAIN_FLOOR, tSq);
      sqEnv.gain.exponentialRampToValueAtTime(0.115 * gainMul, tSq + 0.085);
      sqEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, tSq + sqDur);

      osc.connect(sqFormant);
      sqFormant.connect(sqEnv);
      sqEnv.connect(this._graph.sfxBus);
      osc.onended = () => { sqEnv.disconnect(); };
      osc.start(tSq);
      osc.stop(tSq + sqDur + 0.02);

      const exAir = ctx.createBufferSource();
      exAir.buffer = this._pinkBuffer;
      const exBp = ctx.createBiquadFilter();
      exBp.type = "bandpass";
      exBp.frequency.setValueAtTime(1080 * fs, tSq);
      exBp.frequency.exponentialRampToValueAtTime(520 * fs, tSq + sqDur);
      exBp.Q.setValueAtTime(1.25, tSq);
      const exEnv = ctx.createGain();
      exEnv.gain.setValueAtTime(GAIN_FLOOR, tSq);
      exEnv.gain.exponentialRampToValueAtTime(0.13 * gainMul, tSq + 0.12);
      exEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, tSq + sqDur);
      exAir.connect(exBp);
      exBp.connect(exEnv);
      exEnv.connect(this._graph.sfxBus);
      exAir.onended = () => { exEnv.disconnect(); };
      exAir.start(tSq, randomBufferOffset(this._pinkBuffer, sqDur + 0.05), sqDur + 0.03);

      // Phase 4: Delicate damp jaw-shut tick (t0 + 1.48 s)
      const tShut = t0 + 1.48;
      const tick = ctx.createBufferSource();
      tick.buffer = this._whiteBuffer;
      const tickBp = ctx.createBiquadFilter();
      tickBp.type = "bandpass";
      tickBp.frequency.setValueAtTime(1750, tShut);
      tickBp.Q.setValueAtTime(2.5, tShut);
      const tickEnv = ctx.createGain();
      tickEnv.gain.setValueAtTime(GAIN_FLOOR, tShut);
      tickEnv.gain.exponentialRampToValueAtTime(0.05 * gainMul, tShut + 0.002);
      tickEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, tShut + 0.011);
      tick.connect(tickBp);
      tickBp.connect(tickEnv);
      tickEnv.connect(this._graph.sfxBus);
      tick.onended = () => { tickEnv.disconnect(); };
      tick.start(tShut, randomBufferOffset(this._whiteBuffer, 0.02), 0.015);
    }

    _synthSighSleep(t0, gainMul) {
      const ctx = this._ctx;
      const dur = 0.72;
      const air = ctx.createBufferSource();
      air.buffer = this._pinkBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(760, t0);
      bp.frequency.exponentialRampToValueAtTime(420, t0 + dur);
      bp.Q.setValueAtTime(1.1, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.11 * gainMul, t0 + 0.14);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
      air.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      air.onended = () => { env.disconnect(); };
      air.start(t0, randomBufferOffset(this._pinkBuffer, dur + 0.05), dur + 0.03);
    }

    // ── Foley Synthesizers ──
    _synthKibbleCrunch(t0, gainMul) {
      const ctx = this._ctx;
      // 9-13 micro-fracture brittle clicks + mid-band crack + optional ceramic bowl ping
      const fractures = 9 + Math.floor(Math.random() * 5);
      for (let i = 0; i < fractures; i += 1) {
        const start = t0 + Math.pow(i / fractures, 1.35) * 0.135 + Math.random() * 0.012;
        const dur = 0.006 + Math.random() * 0.014;
        const noise = ctx.createBufferSource();
        noise.buffer = this._whiteBuffer;
        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(1700 + Math.random() * 6400, start);
        bp.Q.setValueAtTime(2.2 + Math.random() * 1.4, start);
        const env = ctx.createGain();
        const peak = (0.20 + Math.random() * 0.12) * (1.0 - (i / fractures) * 0.45) * gainMul;
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(Math.max(GAIN_FLOOR * 2, peak), start + 0.0018);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + dur);
        noise.connect(bp);
        bp.connect(env);
        env.connect(this._graph.sfxBus);
        noise.onended = () => { env.disconnect(); };
        noise.start(start, randomBufferOffset(this._whiteBuffer, dur + 0.02), dur + 0.01);
      }
      // 25% ceramic bowl modal ping as kibble shifts
      if (Math.random() < 0.28) {
        this._synthBowlPing(t0 + 0.03, 0.08 * gainMul);
      }
    }

    _synthBowlPing(t0, gain) {
      const ctx = this._ctx;
      const modes = [1180 * jitter(0.03), 2390 * jitter(0.03)];
      for (let i = 0; i < modes.length; i += 1) {
        const osc = ctx.createOscillator();
        osc.type = "sine";
        osc.frequency.setValueAtTime(modes[i], t0);
        const env = ctx.createGain();
        const dur = i === 0 ? 0.14 : 0.085;
        env.gain.setValueAtTime(GAIN_FLOOR, t0);
        env.gain.exponentialRampToValueAtTime(Math.max(GAIN_FLOOR * 2, gain * (i === 0 ? 1.0 : 0.52)), t0 + 0.003);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
        osc.connect(env);
        env.connect(this._graph.sfxBus);
        osc.onended = () => { env.disconnect(); };
        osc.start(t0);
        osc.stop(t0 + dur + 0.015);
      }
    }

    _synthWetLick(t0, gainMul) {
      const ctx = this._ctx;
      const smack = ctx.createBufferSource();
      smack.buffer = this._whiteBuffer;
      const smBp = ctx.createBiquadFilter();
      smBp.type = "bandpass";
      smBp.frequency.setValueAtTime(720 * jitter(0.12), t0);
      smBp.Q.setValueAtTime(2.6, t0);
      const smEnv = ctx.createGain();
      smEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      smEnv.gain.exponentialRampToValueAtTime(0.12 * gainMul, t0 + 0.003);
      smEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.016);
      smack.connect(smBp);
      smBp.connect(smEnv);
      smEnv.connect(this._graph.sfxBus);
      smack.onended = () => { smEnv.disconnect(); };
      smack.start(t0, randomBufferOffset(this._whiteBuffer, 0.025), 0.02);

      const slurp = ctx.createBufferSource();
      slurp.buffer = this._pinkBuffer;
      const slBp = ctx.createBiquadFilter();
      slBp.type = "bandpass";
      slBp.frequency.setValueAtTime(780 * jitter(0.08), t0 + 0.014);
      slBp.frequency.exponentialRampToValueAtTime(1760 * jitter(0.08), t0 + 0.12);
      slBp.Q.setValueAtTime(2.3, t0 + 0.014);
      const slEnv = ctx.createGain();
      slEnv.gain.setValueAtTime(GAIN_FLOOR, t0 + 0.014);
      slEnv.gain.exponentialRampToValueAtTime(0.24 * gainMul, t0 + 0.045);
      slEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.13);
      slurp.connect(slBp);
      slBp.connect(slEnv);
      slEnv.connect(this._graph.sfxBus);
      slurp.onended = () => { slEnv.disconnect(); };
      slurp.start(t0 + 0.014, randomBufferOffset(this._pinkBuffer, 0.14), 0.13);
    }

    // Minnaert rising-pitch bubble resonators + delicate surface meniscus slap
    _synthWaterLap(t0, gainMul) {
      const ctx = this._ctx;
      const slap = ctx.createBufferSource();
      slap.buffer = this._whiteBuffer;
      const slapBp = ctx.createBiquadFilter();
      slapBp.type = "bandpass";
      slapBp.frequency.setValueAtTime(1450 * jitter(0.14), t0);
      slapBp.Q.setValueAtTime(2.2, t0);
      const slapEnv = ctx.createGain();
      slapEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      slapEnv.gain.exponentialRampToValueAtTime(0.13 * gainMul, t0 + 0.004);
      slapEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.022);
      slap.connect(slapBp);
      slapBp.connect(slapEnv);
      slapEnv.connect(this._graph.sfxBus);
      slap.onended = () => { slapEnv.disconnect(); };
      slap.start(t0, randomBufferOffset(this._whiteBuffer, 0.03), 0.026);

      // 2-3 Minnaert bubble drops (rising pitch during short decay)
      const bubbles = 2 + (Math.random() < 0.55 ? 1 : 0);
      for (let i = 0; i < bubbles; i += 1) {
        const start = t0 + 0.008 + i * 0.022 + Math.random() * 0.012;
        const dur = 0.032 + Math.random() * 0.022;
        const f0 = 1050 + Math.random() * 1450;
        const osc = ctx.createOscillator();
        osc.type = "sine";
        osc.frequency.setValueAtTime(f0, start);
        osc.frequency.exponentialRampToValueAtTime(f0 * 1.22, start + dur);
        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(0.095 * (1 - i * 0.2) * gainMul, start + 0.004);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + dur);
        osc.connect(env);
        env.connect(this._graph.sfxBus);
        osc.onended = () => { env.disconnect(); };
        osc.start(start);
        osc.stop(start + dur + 0.012);
      }

      // Delicate splash mist
      const mist = ctx.createBufferSource();
      mist.buffer = this._whiteBuffer;
      const mistBp = ctx.createBiquadFilter();
      mistBp.type = "bandpass";
      mistBp.frequency.setValueAtTime(4200 * jitter(0.15), t0 + 0.01);
      mistBp.Q.setValueAtTime(2.0, t0 + 0.01);
      const mistEnv = ctx.createGain();
      mistEnv.gain.setValueAtTime(GAIN_FLOOR, t0 + 0.01);
      mistEnv.gain.exponentialRampToValueAtTime(0.09 * gainMul, t0 + 0.024);
      mistEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.085);
      mist.connect(mistBp);
      mistBp.connect(mistEnv);
      mistEnv.connect(this._graph.sfxBus);
      mist.onended = () => { mistEnv.disconnect(); };
      mist.start(t0 + 0.01, randomBufferOffset(this._whiteBuffer, 0.095), 0.085);
    }

    // Wet grooming tongue rasp: keratin papillae micro-grain comb AM over fur sweep!
    _synthGroomLick(t0, gainMul) {
      const ctx = this._ctx;
      const dur = 0.18 + Math.random() * 0.04;

      const noise = ctx.createBufferSource();
      noise.buffer = this._whiteBuffer;

      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(1950 * jitter(0.08), t0);
      bp.frequency.exponentialRampToValueAtTime(4850 * jitter(0.06), t0 + dur);
      bp.Q.setValueAtTime(1.65, t0);

      // Irregular 65-98 Hz keratin-papillae hook rasp AM
      const raspOsc = ctx.createOscillator();
      raspOsc.type = "sawtooth";
      raspOsc.frequency.setValueAtTime(68 + Math.random() * 30, t0);
      raspOsc.frequency.exponentialRampToValueAtTime(98 + Math.random() * 20, t0 + dur);

      const raspGain = ctx.createGain();
      raspGain.gain.setValueAtTime(0.58, t0);
      const raspDepth = ctx.createGain();
      raspDepth.gain.setValueAtTime(0.40, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.16 * gainMul, t0 + 0.025);
      env.gain.exponentialRampToValueAtTime(0.12 * gainMul, t0 + dur * 0.72);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      raspOsc.connect(raspDepth);
      raspDepth.connect(raspGain.gain);
      noise.connect(bp);
      bp.connect(raspGain);
      raspGain.connect(env);
      env.connect(this._graph.sfxBus);

      noise.onended = () => { env.disconnect(); };
      raspOsc.start(t0);
      raspOsc.stop(t0 + dur + 0.02);
      noise.start(t0, randomBufferOffset(this._whiteBuffer, dur + 0.03), dur + 0.02);
    }

    // Scratcher sisal scrape: fibrous snag train + claw twang + hollow post body
    _synthScratchSisal(t0, gainMul) {
      const ctx = this._ctx;
      for (let i = 0; i < 2; i += 1) {
        const start = t0 + i * (0.11 + Math.random() * 0.02);
        const dur = 0.115;

        const noise = ctx.createBufferSource();
        noise.buffer = this._whiteBuffer;
        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(1350 * jitter(0.1), start);
        bp.frequency.exponentialRampToValueAtTime(3450 * jitter(0.08), start + dur * 0.55);
        bp.frequency.exponentialRampToValueAtTime(1650, start + dur);
        bp.Q.setValueAtTime(1.9, start);

        const snagOsc = ctx.createOscillator();
        snagOsc.type = "sawtooth";
        snagOsc.frequency.setValueAtTime(42 * jitter(0.14), start);
        const snagGain = ctx.createGain();
        snagGain.gain.setValueAtTime(0.58, start);
        const snagDepth = ctx.createGain();
        snagDepth.gain.setValueAtTime(0.38, start);

        // Hollow cardboard scratching-post body resonance (215 Hz)
        const postBp = ctx.createBiquadFilter();
        postBp.type = "bandpass";
        postBp.frequency.setValueAtTime(215 * jitter(0.05), start);
        postBp.Q.setValueAtTime(4.2, start);
        const postGain = ctx.createGain();
        postGain.gain.setValueAtTime(0.55, start);

        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(0.24 * gainMul, start + 0.014);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + dur);

        snagOsc.connect(snagDepth);
        snagDepth.connect(snagGain.gain);
        noise.connect(bp);
        bp.connect(snagGain);
        snagGain.connect(env);
        noise.connect(postBp);
        postBp.connect(postGain);
        postGain.connect(env);
        env.connect(this._graph.sfxBus);

        noise.onended = () => { env.disconnect(); };
        snagOsc.start(start);
        snagOsc.stop(start + dur + 0.02);
        noise.start(start, randomBufferOffset(this._whiteBuffer, dur + 0.03), dur + 0.02);
      }
    }

    // Surface-aware 1:1 IK paw footstep (Wood oak pad tap vs WovenRug muffled thump!)
    _synthPawStep(t0, surface, paw, gainMul, pitchBias) {
      const ctx = this._ctx;
      const surf = normalizeSurface(surface);
      const pawPitch = (PAW_PITCH_MAP[paw] || 1.0) * pitchBias * jitter(0.05);
      const g = clamp(gainMul, 0.14, 1.0);

      if (surf === "WovenRug" || surf === "Cloth") {
        // Muffled soft cushion thump (85-138 Hz) + subtle woven linen brush, zero sharp claw click
        const dur = 0.044;
        const thump = ctx.createOscillator();
        thump.type = "sine";
        thump.frequency.setValueAtTime(clamp(124 * pawPitch, 82, 155), t0);
        thump.frequency.exponentialRampToValueAtTime(clamp(74 * pawPitch, 55, 100), t0 + dur);
        const thumpEnv = ctx.createGain();
        thumpEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
        thumpEnv.gain.exponentialRampToValueAtTime(0.075 * g, t0 + 0.008);
        thumpEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
        thump.connect(thumpEnv);
        thumpEnv.connect(this._graph.sfxBus);
        thump.onended = () => { thumpEnv.disconnect(); };
        thump.start(t0);
        thump.stop(t0 + dur + 0.012);

        const weave = ctx.createBufferSource();
        weave.buffer = this._pinkBuffer;
        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(1650 * pawPitch, t0);
        bp.Q.setValueAtTime(1.2, t0);
        const wEnv = ctx.createGain();
        wEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
        wEnv.gain.exponentialRampToValueAtTime(0.042 * g, t0 + 0.009);
        wEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.042);
        weave.connect(bp);
        bp.connect(wEnv);
        wEnv.connect(this._graph.sfxBus);
        weave.onended = () => { wEnv.disconnect(); };
        weave.start(t0, randomBufferOffset(this._pinkBuffer, 0.05), 0.048);
        return;
      }

      // Wood (default satin oak): soft hollow plank tap + gentle pad brush + subtle claw tick on brisk steps
      const dur = 0.032;
      const plank = ctx.createOscillator();
      plank.type = "triangle";
      plank.frequency.setValueAtTime(clamp(218 * pawPitch, 165, 265), t0);
      plank.frequency.exponentialRampToValueAtTime(clamp(132 * pawPitch, 105, 165), t0 + dur);
      const plankLpf = ctx.createBiquadFilter();
      plankLpf.type = "lowpass";
      plankLpf.frequency.setValueAtTime(520, t0);
      const plankEnv = ctx.createGain();
      plankEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      plankEnv.gain.exponentialRampToValueAtTime(0.105 * g, t0 + 0.004);
      plankEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
      plank.connect(plankLpf);
      plankLpf.connect(plankEnv);
      plankEnv.connect(this._graph.sfxBus);
      plank.onended = () => { plankEnv.disconnect(); };
      plank.start(t0);
      plank.stop(t0 + dur + 0.012);

      const pad = ctx.createBufferSource();
      pad.buffer = this._pinkBuffer;
      const padLpf = ctx.createBiquadFilter();
      padLpf.type = "lowpass";
      padLpf.frequency.setValueAtTime(680, t0);
      const padEnv = ctx.createGain();
      padEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      padEnv.gain.exponentialRampToValueAtTime(0.088 * g, t0 + 0.005);
      padEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.028);
      pad.connect(padLpf);
      padLpf.connect(padEnv);
      padEnv.connect(this._graph.sfxBus);
      pad.onended = () => { padEnv.disconnect(); };
      pad.start(t0, randomBufferOffset(this._pinkBuffer, 0.04), 0.034);

      // Subtle keratin claw tick when walking briskly / trotting (intensity > 0.42)
      if (g > 0.42) {
        const clawGain = (g - 0.42) * 0.11;
        const claw = ctx.createBufferSource();
        claw.buffer = this._whiteBuffer;
        const clawBp = ctx.createBiquadFilter();
        clawBp.type = "bandpass";
        clawBp.frequency.setValueAtTime(3400 * pawPitch, t0);
        clawBp.Q.setValueAtTime(3.2, t0);
        const clawEnv = ctx.createGain();
        clawEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
        clawEnv.gain.exponentialRampToValueAtTime(Math.max(GAIN_FLOOR * 2, clawGain), t0 + 0.0015);
        clawEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.008);
        claw.connect(clawBp);
        clawBp.connect(clawEnv);
        clawEnv.connect(this._graph.sfxBus);
        claw.onended = () => { clawEnv.disconnect(); };
        claw.start(t0, randomBufferOffset(this._whiteBuffer, 0.015), 0.011);
      }
    }

    _synthSniffPuff(t0, gainMul) {
      const ctx = this._ctx;
      const src = ctx.createBufferSource();
      src.buffer = this._pinkBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(1850 * jitter(0.1), t0);
      bp.Q.setValueAtTime(1.8, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.075 * gainMul, t0 + 0.008);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.036);
      src.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      src.onended = () => { env.disconnect(); };
      src.start(t0, randomBufferOffset(this._pinkBuffer, 0.05), 0.042);
    }

    _synthWaterDip(t0, gainMul) {
      this._synthWaterLap(t0, gainMul * 0.65);
    }

    _synthPawScrape(t0, surface, gainMul) {
      const ctx = this._ctx;
      const src = ctx.createBufferSource();
      src.buffer = this._pinkBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(normalizeSurface(surface) === "WovenRug" ? 900 : 1550, t0);
      bp.Q.setValueAtTime(1.4, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.095 * gainMul, t0 + 0.025);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.12);
      src.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      src.onended = () => { env.disconnect(); };
      src.start(t0, randomBufferOffset(this._pinkBuffer, 0.14), 0.13);
    }

    _synthClothKnead(t0, gainMul) {
      this._synthPawStep(t0, "WovenRug", "FL", gainMul * 0.85, 0.92);
    }

    _synthSoftThump(t0, gainMul) {
      const ctx = this._ctx;
      const osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.setValueAtTime(112 * jitter(0.06), t0);
      osc.frequency.exponentialRampToValueAtTime(58, t0 + 0.065);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.14 * gainMul, t0 + 0.008);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.072);
      osc.connect(env);
      env.connect(this._graph.sfxBus);
      osc.onended = () => { env.disconnect(); };
      osc.start(t0);
      osc.stop(t0 + 0.085);
    }

    _synthToyBat(t0, gainMul) {
      this._synthSoftThump(t0, gainMul * 0.72);
      this._synthBowlPing(t0 + 0.005, 0.045 * gainMul);
    }

    _synthSkinRipple(t0, gainMul) {
      const ctx = this._ctx;
      const src = ctx.createBufferSource();
      src.buffer = this._pinkBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(2100, t0);
      bp.Q.setValueAtTime(1.5, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.055 * gainMul, t0 + 0.015);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.065);
      src.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      src.onended = () => { env.disconnect(); };
      src.start(t0, randomBufferOffset(this._pinkBuffer, 0.08), 0.07);
    }

    _synthWaterPour(t0, gainMul) {
      const ctx = this._ctx;
      const dur = 0.55;
      const src = ctx.createBufferSource();
      src.buffer = this._pinkBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(850, t0);
      bp.frequency.exponentialRampToValueAtTime(1950, t0 + dur);
      bp.Q.setValueAtTime(1.6, t0);
      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.16 * gainMul, t0 + 0.08);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);
      src.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);
      src.onended = () => { env.disconnect(); };
      src.start(t0, randomBufferOffset(this._pinkBuffer, dur + 0.05), dur + 0.03);
    }
  }

  function createCatAudioV4(opts) {
    return new CatAudioV4(opts);
  }

  if (typeof window !== "undefined") {
    window.CatAudioV4 = CatAudioV4;
    window.createCatAudioV4 = createCatAudioV4;
    if (!window.CatAudio) window.CatAudio = CatAudioV4;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.CatAudioV4 = CatAudioV4;
    globalThis.createCatAudioV4 = createCatAudioV4;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { CatAudioV4, createCatAudioV4, BREED_VOICES, resolveBreedVoice, normalizeSurface };
  }
})();
