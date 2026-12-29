(() => {
  "use strict";

  const GAIN_FLOOR = 0.00001;
  const FOUNTAIN_TARGET_GAIN = 0.34;
  const INHALE_SPLIT = 0.42;
  const EXHALE_SPAN = 1 - INHALE_SPLIT;

  function clamp(value, min, max) {
    if (!Number.isFinite(value)) {
      return min;
    }
    if (value < min) {
      return min;
    }
    if (value > max) {
      return max;
    }
    return value;
  }

  function wrapUnit(value) {
    if (!Number.isFinite(value)) {
      return 0;
    }
    const wrapped = value % 1;
    return wrapped < 0 ? wrapped + 1 : wrapped;
  }

  function jitter(scale) {
    return 1 + (Math.random() * 2 - 1) * scale;
  }

  function rampExp(param, target, now, duration, floor) {
    const safeNow = Number.isFinite(now) ? now : 0;
    const safeDur = Math.max(0.008, duration);
    const safeTarget = Math.max(floor, Number.isFinite(target) ? target : floor);
    if (typeof param.cancelAndHoldAtTime === "function") {
      param.cancelAndHoldAtTime(safeNow);
      if (param.value < floor) {
        param.setValueAtTime(floor, safeNow);
      }
    } else {
      param.cancelScheduledValues(safeNow);
      param.setValueAtTime(Math.max(floor, param.value), safeNow);
    }
    param.exponentialRampToValueAtTime(safeTarget, safeNow + safeDur);
  }

  function buildPinkNoiseBuffer(ctx, seconds) {
    const length = Math.max(1024, Math.floor(ctx.sampleRate * seconds));
    const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let b0 = 0;
    let b1 = 0;
    let b2 = 0;
    let b3 = 0;
    let b4 = 0;
    let b5 = 0;
    let b6 = 0;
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

  function randomBufferOffset(buffer, clipDuration) {
    const maxOffset = Math.max(0, buffer.duration - clipDuration - 0.05);
    return maxOffset > 0 ? Math.random() * maxOffset : 0;
  }

  class CatAudio {
    constructor() {
      this._ctx = null;
      this._supported = true;
      this._disposed = false;
      this._muted = false;
      this._volume = 0.85;
      this._lastError = null;
      this._lastVocalSeq = 0;
      this._lastFoleySeq = 0;
      this._fountainOn = false;
      this._pinkBuffer = null;
      this._whiteBuffer = null;
      this._graph = null;
      this._persistentSources = [];
    }

    unlock() {
      if (this._disposed || !this._supported) {
        return false;
      }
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
      if (this._ctx.state === "suspended") {
        const resumeResult = this._ctx.resume();
        if (resumeResult && typeof resumeResult.then === "function") {
          resumeResult.then(
            () => {
              this._applyMasterGain(0.015);
            },
            (err) => {
              this._lastError = err;
            }
          );
        }
      } else {
        this._applyMasterGain(0.015);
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

    update(snapshot) {
      if (this._disposed || !snapshot || typeof snapshot !== "object") {
        return;
      }
      const audio = snapshot.audio && typeof snapshot.audio === "object" ? snapshot.audio : null;
      const room = snapshot.room && typeof snapshot.room === "object" ? snapshot.room : null;

      let triggerVocal = null;
      let triggerFoley = null;

      if (audio) {
        if (typeof audio.vocal_seq === "number" && Number.isFinite(audio.vocal_seq)) {
          const seq = Math.trunc(audio.vocal_seq);
          if (seq > this._lastVocalSeq) {
            this._lastVocalSeq = seq;
            if (typeof audio.vocal_event === "string" && audio.vocal_event !== "None") {
              triggerVocal = audio.vocal_event;
            }
          } else if (seq < this._lastVocalSeq) {
            this._lastVocalSeq = seq;
          }
        }
        if (typeof audio.foley_seq === "number" && Number.isFinite(audio.foley_seq)) {
          const seq = Math.trunc(audio.foley_seq);
          if (seq > this._lastFoleySeq) {
            this._lastFoleySeq = seq;
            if (typeof audio.foley_event === "string" && audio.foley_event !== "None") {
              triggerFoley = audio.foley_event;
            }
          } else if (seq < this._lastFoleySeq) {
            this._lastFoleySeq = seq;
          }
        }
      }

      if (!this._ctx || !this._graph) {
        return;
      }

      const now = this._ctx.currentTime;
      if (audio) {
        this._updatePurr(audio, now);
      }
      if (room) {
        this._updateFountain(Boolean(room.fountain_active), now);
      }

      if (this._ctx.state === "running" && !this._muted && this._volume > GAIN_FLOOR) {
        if (triggerVocal) {
          this._playVocal(triggerVocal, now);
        }
        if (triggerFoley) {
          this._playFoley(triggerFoley, now);
        }
      }
    }

    dispose() {
      if (this._disposed) {
        return;
      }
      this._disposed = true;
      for (let i = 0; i < this._persistentSources.length; i += 1) {
        const src = this._persistentSources[i];
        try {
          src.stop();
        } catch (err) {
          this._lastError = err;
        }
        try {
          src.disconnect();
        } catch (err) {
          this._lastError = err;
        }
      }
      this._persistentSources = [];

      if (this._graph) {
        try {
          this._graph.masterGain.disconnect();
          this._graph.compressor.disconnect();
        } catch (err) {
          this._lastError = err;
        }
        this._graph = null;
      }

      const ctx = this._ctx;
      this._ctx = null;
      this._pinkBuffer = null;
      this._whiteBuffer = null;

      if (ctx && ctx.state !== "closed") {
        try {
          const closeResult = ctx.close();
          if (closeResult && typeof closeResult.catch === "function") {
            closeResult.catch((err) => {
              this._lastError = err;
            });
          }
        } catch (err) {
          this._lastError = err;
        }
      }
    }

    _applyMasterGain(duration) {
      if (!this._ctx || !this._graph) {
        return;
      }
      const now = this._ctx.currentTime;
      const target = this._muted ? GAIN_FLOOR : Math.max(GAIN_FLOOR, this._volume);
      rampExp(this._graph.masterGain.gain, target, now, duration, GAIN_FLOOR);
    }

    _buildGraph() {
      const ctx = this._ctx;
      const now = ctx.currentTime;

      this._pinkBuffer = buildPinkNoiseBuffer(ctx, 3.2);
      this._whiteBuffer = buildWhiteNoiseBuffer(ctx, 1.6);

      const compressor = ctx.createDynamicsCompressor();
      compressor.threshold.setValueAtTime(-6, now);
      compressor.knee.setValueAtTime(12, now);
      compressor.ratio.setValueAtTime(4, now);
      compressor.attack.setValueAtTime(0.005, now);
      compressor.release.setValueAtTime(0.12, now);

      const masterGain = ctx.createGain();
      masterGain.gain.setValueAtTime(GAIN_FLOOR, now);

      const sfxBus = ctx.createGain();
      sfxBus.gain.setValueAtTime(1, now);

      sfxBus.connect(compressor);
      compressor.connect(masterGain);
      masterGain.connect(ctx.destination);

      const purrOsc1 = ctx.createOscillator();
      purrOsc1.type = "sine";
      purrOsc1.frequency.setValueAtTime(27, now);

      const purrOsc2 = ctx.createOscillator();
      purrOsc2.type = "triangle";
      purrOsc2.frequency.setValueAtTime(54, now);

      const purrOsc3 = ctx.createOscillator();
      purrOsc3.type = "sine";
      purrOsc3.frequency.setValueAtTime(81, now);

      const purrGain1 = ctx.createGain();
      purrGain1.gain.setValueAtTime(0.28, now);

      const purrGain2 = ctx.createGain();
      purrGain2.gain.setValueAtTime(0.24, now);

      const purrGain3 = ctx.createGain();
      purrGain3.gain.setValueAtTime(0.16, now);

      const rumbleNoise = ctx.createBufferSource();
      rumbleNoise.buffer = this._pinkBuffer;
      rumbleNoise.loop = true;

      const rumbleLpf = ctx.createBiquadFilter();
      rumbleLpf.type = "lowpass";
      rumbleLpf.frequency.setValueAtTime(480, now);
      rumbleLpf.Q.setValueAtTime(0.8, now);

      const rumbleModGain = ctx.createGain();
      rumbleModGain.gain.setValueAtTime(0.55, now);

      const rumbleModDepth = ctx.createGain();
      rumbleModDepth.gain.setValueAtTime(0.42, now);

      const rumbleLevel = ctx.createGain();
      rumbleLevel.gain.setValueAtTime(0.52, now);

      const purrSum = ctx.createGain();
      purrSum.gain.setValueAtTime(1, now);

      const purrWarmLpf = ctx.createBiquadFilter();
      purrWarmLpf.type = "lowpass";
      purrWarmLpf.frequency.setValueAtTime(135, now);
      purrWarmLpf.Q.setValueAtTime(0.7, now);

      const purrWarmGain = ctx.createGain();
      purrWarmGain.gain.setValueAtTime(0.72, now);

      const purrFormant = ctx.createBiquadFilter();
      purrFormant.type = "bandpass";
      purrFormant.frequency.setValueAtTime(185, now);
      purrFormant.Q.setValueAtTime(2.0, now);

      const purrFormantGain = ctx.createGain();
      purrFormantGain.gain.setValueAtTime(1.35, now);

      const purrHpf = ctx.createBiquadFilter();
      purrHpf.type = "highpass";
      purrHpf.frequency.setValueAtTime(35, now);
      purrHpf.Q.setValueAtTime(0.707, now);

      const purrOutGain = ctx.createGain();
      purrOutGain.gain.setValueAtTime(GAIN_FLOOR, now);

      purrOsc1.connect(purrGain1);
      purrOsc2.connect(purrGain2);
      purrOsc3.connect(purrGain3);
      purrGain1.connect(purrSum);
      purrGain2.connect(purrSum);
      purrGain3.connect(purrSum);

      rumbleNoise.connect(rumbleLpf);
      rumbleLpf.connect(rumbleModGain);
      purrOsc1.connect(rumbleModDepth);
      rumbleModDepth.connect(rumbleModGain.gain);
      rumbleModGain.connect(rumbleLevel);
      rumbleLevel.connect(purrSum);

      purrSum.connect(purrWarmLpf);
      purrWarmLpf.connect(purrWarmGain);
      purrWarmGain.connect(purrHpf);

      purrSum.connect(purrFormant);
      purrFormant.connect(purrFormantGain);
      purrFormantGain.connect(purrHpf);

      purrHpf.connect(purrOutGain);
      purrOutGain.connect(compressor);

      const breathNoise = ctx.createBufferSource();
      breathNoise.buffer = this._pinkBuffer;
      breathNoise.loop = true;

      const breathFilter = ctx.createBiquadFilter();
      breathFilter.type = "bandpass";
      breathFilter.frequency.setValueAtTime(760, now);
      breathFilter.Q.setValueAtTime(1.4, now);

      const breathGain = ctx.createGain();
      breathGain.gain.setValueAtTime(GAIN_FLOOR, now);

      breathNoise.connect(breathFilter);
      breathFilter.connect(breathGain);
      breathGain.connect(compressor);

      const solOsc = ctx.createOscillator();
      solOsc.type = "sine";
      solOsc.frequency.setValueAtTime(365, now);

      const solModGain = ctx.createGain();
      solModGain.gain.setValueAtTime(0.62, now);

      const solModDepth = ctx.createGain();
      solModDepth.gain.setValueAtTime(0.32, now);

      const solFilter = ctx.createBiquadFilter();
      solFilter.type = "bandpass";
      solFilter.frequency.setValueAtTime(390, now);
      solFilter.Q.setValueAtTime(1.5, now);

      const solGain = ctx.createGain();
      solGain.gain.setValueAtTime(GAIN_FLOOR, now);

      solOsc.connect(solModGain);
      purrOsc1.connect(solModDepth);
      solModDepth.connect(solModGain.gain);
      solModGain.connect(solFilter);
      solFilter.connect(solGain);
      solGain.connect(compressor);

      const fountainNoise = ctx.createBufferSource();
      fountainNoise.buffer = this._pinkBuffer;
      fountainNoise.loop = true;

      const fountainBodyFilter = ctx.createBiquadFilter();
      fountainBodyFilter.type = "bandpass";
      fountainBodyFilter.frequency.setValueAtTime(1150, now);
      fountainBodyFilter.Q.setValueAtTime(1.1, now);

      const fountainBodyGain = ctx.createGain();
      fountainBodyGain.gain.setValueAtTime(0.65, now);

      const fountainShimmerFilter = ctx.createBiquadFilter();
      fountainShimmerFilter.type = "bandpass";
      fountainShimmerFilter.frequency.setValueAtTime(2750, now);
      fountainShimmerFilter.Q.setValueAtTime(2.4, now);

      const fountainShimmerGain = ctx.createGain();
      fountainShimmerGain.gain.setValueAtTime(0.35, now);

      const fountainLfo1 = ctx.createOscillator();
      fountainLfo1.type = "sine";
      fountainLfo1.frequency.setValueAtTime(0.37, now);

      const fountainLfo1Depth = ctx.createGain();
      fountainLfo1Depth.gain.setValueAtTime(380, now);

      const fountainLfo2 = ctx.createOscillator();
      fountainLfo2.type = "sine";
      fountainLfo2.frequency.setValueAtTime(0.71, now);

      const fountainLfo2Depth = ctx.createGain();
      fountainLfo2Depth.gain.setValueAtTime(0.14, now);

      const fountainOutGain = ctx.createGain();
      fountainOutGain.gain.setValueAtTime(GAIN_FLOOR, now);

      fountainNoise.connect(fountainBodyFilter);
      fountainBodyFilter.connect(fountainBodyGain);
      fountainBodyGain.connect(fountainOutGain);

      fountainNoise.connect(fountainShimmerFilter);
      fountainShimmerFilter.connect(fountainShimmerGain);
      fountainShimmerGain.connect(fountainOutGain);

      fountainLfo1.connect(fountainLfo1Depth);
      fountainLfo1Depth.connect(fountainShimmerFilter.frequency);
      fountainLfo2.connect(fountainLfo2Depth);
      fountainLfo2Depth.connect(fountainShimmerGain.gain);

      fountainOutGain.connect(compressor);

      purrOsc1.start(now);
      purrOsc2.start(now);
      purrOsc3.start(now);
      rumbleNoise.start(now, 0);
      breathNoise.start(now, 1.05);
      solOsc.start(now);
      fountainNoise.start(now, 2.1);
      fountainLfo1.start(now);
      fountainLfo2.start(now);

      this._persistentSources = [
        purrOsc1,
        purrOsc2,
        purrOsc3,
        rumbleNoise,
        breathNoise,
        solOsc,
        fountainNoise,
        fountainLfo1,
        fountainLfo2,
      ];

      this._graph = {
        compressor,
        masterGain,
        sfxBus,
        purrOsc1,
        purrOsc2,
        purrOsc3,
        purrGain2,
        purrGain3,
        purrFormant,
        purrOutGain,
        breathFilter,
        breathGain,
        solOsc,
        solFilter,
        solGain,
        fountainOutGain,
      };
    }

    _updatePurr(audio, now) {
      const g = this._graph;
      const intensity = clamp(Number(audio.purr_intensity), 0, 1);
      const solicitation = clamp(Number(audio.solicitation_weight), 0, 1);
      const phase = wrapUnit(Number(audio.breathing_phase));
      const rampDur = 0.055;

      const isInhale = phase < INHALE_SPLIT;
      const inhaleArc = isInhale ? Math.sin(Math.PI * (phase / INHALE_SPLIT)) : 0;
      const exhaleArc = isInhale ? 0 : Math.sin(Math.PI * ((phase - INHALE_SPLIT) / EXHALE_SPAN));

      const f0 = 26.8 + 1.2 * inhaleArc - 0.8 * exhaleArc;
      const formantFreq = 185 + 52 * inhaleArc - 32 * exhaleArc;
      const breathBody = 0.24 + 0.76 * Math.pow(inhaleArc, 0.75) + 0.64 * Math.pow(exhaleArc, 0.85);
      const exhaleBreath = Math.pow(exhaleArc, 1.15);

      rampExp(g.purrOsc1.frequency, f0, now, rampDur, 20);
      rampExp(g.purrOsc2.frequency, f0 * 2, now, rampDur, 40);
      rampExp(g.purrOsc3.frequency, f0 * 3, now, rampDur, 60);
      rampExp(g.purrFormant.frequency, formantFreq, now, rampDur, 120);

      const harmonicLift = 1 + 0.22 * inhaleArc;
      rampExp(g.purrGain2.gain, 0.23 * harmonicLift, now, rampDur, GAIN_FLOOR);
      rampExp(g.purrGain3.gain, 0.15 * harmonicLift, now, rampDur, GAIN_FLOOR);

      const purrTarget = intensity > 0.005 ? intensity * breathBody * 0.34 : GAIN_FLOOR;
      rampExp(g.purrOutGain.gain, purrTarget, now, rampDur, GAIN_FLOOR);

      const breathTarget = intensity > 0.005 ? intensity * exhaleBreath * 0.12 : GAIN_FLOOR;
      rampExp(g.breathFilter.frequency, 720 + 180 * exhaleArc, now, rampDur, 300);
      rampExp(g.breathGain.gain, breathTarget, now, rampDur, GAIN_FLOOR);

      if (intensity > 0.005 && solicitation > 0.05) {
        const solMix = clamp((solicitation - 0.05) / 0.95, 0, 1);
        const solFreq = 365 + 65 * inhaleArc - 40 * exhaleArc;
        const solEnv = 0.35 + 0.65 * Math.max(inhaleArc, exhaleArc);
        rampExp(g.solOsc.frequency, solFreq, now, rampDur, 240);
        rampExp(g.solFilter.frequency, solFreq * 1.06, now, rampDur, 260);
        rampExp(g.solGain.gain, solMix * intensity * solEnv * 0.068, now, rampDur, GAIN_FLOOR);
      } else {
        rampExp(g.solGain.gain, GAIN_FLOOR, now, rampDur, GAIN_FLOOR);
      }
    }

    _updateFountain(active, now) {
      if (active === this._fountainOn) {
        return;
      }
      this._fountainOn = active;
      const target = active ? FOUNTAIN_TARGET_GAIN : GAIN_FLOOR;
      rampExp(this._graph.fountainOutGain.gain, target, now, 0.35, GAIN_FLOOR);
    }

    _playVocal(kind, now) {
      const t0 = now + 0.004;
      switch (kind) {
        case "TrillGreet":
          this._synthTrillGreet(t0);
          break;
        case "MeowSoft":
          this._synthMeow(t0, 460, 620, 410, 0.32, 0.30, false);
          break;
        case "MeowDemand":
          this._synthMeow(t0, 420, 680, 390, 0.48, 0.40, true);
          break;
        case "BirdChatter":
          this._synthBirdChatter(t0);
          break;
        case "YawnSqueak":
          this._synthYawnSqueak(t0);
          break;
        case "HissSoft":
          this._synthHissSoft(t0);
          break;
        default:
          break;
      }
    }

    _playFoley(kind, now) {
      const t0 = now + 0.003;
      switch (kind) {
        case "KibbleCrunch":
          this._synthKibbleCrunch(t0);
          break;
        case "WetLick":
          this._synthWetLick(t0);
          break;
        case "WaterLap":
          this._synthWaterLap(t0);
          break;
        case "GroomLick":
          this._synthGroomLick(t0);
          break;
        case "ScratchSisal":
          this._synthScratchSisal(t0);
          break;
        case "PawStep":
          this._synthPawStep(t0);
          break;
        default:
          break;
      }
    }

    _synthTrillGreet(t0) {
      const ctx = this._ctx;
      const pitchScale = jitter(0.04);
      const dur = 0.24;

      const carrier = ctx.createOscillator();
      carrier.type = "triangle";
      carrier.frequency.setValueAtTime(280 * pitchScale, t0);
      carrier.frequency.exponentialRampToValueAtTime(380 * pitchScale, t0 + 0.12);
      carrier.frequency.exponentialRampToValueAtTime(560 * pitchScale, t0 + dur);

      const flutterOsc = ctx.createOscillator();
      flutterOsc.type = "sine";
      flutterOsc.frequency.setValueAtTime(28 * jitter(0.05), t0);

      const fmDepth = ctx.createGain();
      fmDepth.gain.setValueAtTime(18, t0);

      const amGain = ctx.createGain();
      amGain.gain.setValueAtTime(0.58, t0);

      const amDepth = ctx.createGain();
      amDepth.gain.setValueAtTime(0.38, t0);

      const formant = ctx.createBiquadFilter();
      formant.type = "bandpass";
      formant.frequency.setValueAtTime(620 * pitchScale, t0);
      formant.frequency.exponentialRampToValueAtTime(980 * pitchScale, t0 + dur);
      formant.Q.setValueAtTime(1.5, t0);

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(2200, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.42, t0 + 0.032);
      env.gain.exponentialRampToValueAtTime(0.32, t0 + 0.17);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      flutterOsc.connect(fmDepth);
      fmDepth.connect(carrier.frequency);
      flutterOsc.connect(amDepth);
      amDepth.connect(amGain.gain);

      carrier.connect(amGain);
      amGain.connect(formant);
      formant.connect(lpf);
      lpf.connect(env);
      env.connect(this._graph.sfxBus);

      const stopAt = t0 + dur + 0.02;
      carrier.onended = () => {
        env.disconnect();
      };
      carrier.start(t0);
      flutterOsc.start(t0);
      carrier.stop(stopAt);
      flutterOsc.stop(stopAt);
    }

    _synthMeow(t0, fStart, fPeak, fEnd, dur, peakGain, demanding) {
      const ctx = this._ctx;
      const pitchScale = jitter(0.04);
      const peakTime = t0 + dur * 0.35;

      const oscTri = ctx.createOscillator();
      oscTri.type = "triangle";
      oscTri.frequency.setValueAtTime(fStart * pitchScale, t0);
      oscTri.frequency.exponentialRampToValueAtTime(fPeak * pitchScale, peakTime);
      oscTri.frequency.exponentialRampToValueAtTime(fEnd * pitchScale, t0 + dur);

      const oscSaw = ctx.createOscillator();
      oscSaw.type = "sawtooth";
      oscSaw.frequency.setValueAtTime(fStart * pitchScale, t0);
      oscSaw.frequency.exponentialRampToValueAtTime(fPeak * pitchScale, peakTime);
      oscSaw.frequency.exponentialRampToValueAtTime(fEnd * pitchScale, t0 + dur);

      const sawMix = ctx.createGain();
      sawMix.gain.setValueAtTime(demanding ? 0.34 : 0.24, t0);

      const vibrato = ctx.createOscillator();
      vibrato.type = "sine";
      vibrato.frequency.setValueAtTime(demanding ? 6.5 : 5.8, t0);

      const vibDepth = ctx.createGain();
      vibDepth.gain.setValueAtTime(demanding ? 9 : 6, t0);

      const sourceSum = ctx.createGain();
      sourceSum.gain.setValueAtTime(1, t0);

      const f1 = ctx.createBiquadFilter();
      f1.type = "bandpass";
      f1.frequency.setValueAtTime((demanding ? 600 : 620) * pitchScale, t0);
      f1.frequency.exponentialRampToValueAtTime((demanding ? 920 : 820) * pitchScale, peakTime);
      f1.frequency.exponentialRampToValueAtTime((demanding ? 480 : 520) * pitchScale, t0 + dur);
      f1.Q.setValueAtTime(3.0, t0);

      const f2 = ctx.createBiquadFilter();
      f2.type = "bandpass";
      f2.frequency.setValueAtTime((demanding ? 1500 : 1650) * pitchScale, t0);
      f2.frequency.exponentialRampToValueAtTime((demanding ? 2150 : 1950) * pitchScale, peakTime);
      f2.frequency.exponentialRampToValueAtTime((demanding ? 1200 : 1300) * pitchScale, t0 + dur);
      f2.Q.setValueAtTime(3.8, t0);

      const f2Gain = ctx.createGain();
      f2Gain.gain.setValueAtTime(0.45, t0);

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(3000, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(peakGain, t0 + 0.042);
      env.gain.exponentialRampToValueAtTime(peakGain * 0.78, t0 + dur * 0.68);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      vibrato.connect(vibDepth);
      vibDepth.connect(oscTri.frequency);
      vibDepth.connect(oscSaw.frequency);

      oscTri.connect(sourceSum);
      oscSaw.connect(sawMix);
      sawMix.connect(sourceSum);

      sourceSum.connect(f1);
      sourceSum.connect(f2);
      f1.connect(lpf);
      f2.connect(f2Gain);
      f2Gain.connect(lpf);
      lpf.connect(env);
      env.connect(this._graph.sfxBus);

      const stopAt = t0 + dur + 0.025;
      oscTri.onended = () => {
        env.disconnect();
      };
      oscTri.start(t0);
      oscSaw.start(t0);
      vibrato.start(t0);
      oscTri.stop(stopAt);
      oscSaw.stop(stopAt);
      vibrato.stop(stopAt);
    }

    _synthBirdChatter(t0) {
      const ctx = this._ctx;
      const count = Math.random() < 0.5 ? 4 : 5;
      const step = 0.35 / count;

      for (let i = 0; i < count; i += 1) {
        const start = Math.max(t0, t0 + i * step + (Math.random() - 0.5) * 0.006);
        const burstDur = 0.042;
        const startFreq = clamp(1020 + (Math.random() * 2 - 1) * 160, 860, 1200);
        const endFreq = clamp(760 + (Math.random() * 2 - 1) * 60, 700, 840);

        const osc = ctx.createOscillator();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(startFreq, start);
        osc.frequency.exponentialRampToValueAtTime(endFreq, start + burstDur);

        const formant = ctx.createBiquadFilter();
        formant.type = "bandpass";
        formant.frequency.setValueAtTime(1050, start);
        formant.Q.setValueAtTime(2.5, start);

        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(0.20, start + 0.006);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + burstDur);

        osc.connect(formant);
        formant.connect(env);
        env.connect(this._graph.sfxBus);

        osc.onended = () => {
          env.disconnect();
        };
        osc.start(start);
        osc.stop(start + burstDur + 0.012);

        const click = ctx.createBufferSource();
        click.buffer = this._whiteBuffer;

        const clickFilter = ctx.createBiquadFilter();
        clickFilter.type = "bandpass";
        clickFilter.frequency.setValueAtTime(2400 * jitter(0.1), start);
        clickFilter.Q.setValueAtTime(2.4, start);

        const clickEnv = ctx.createGain();
        clickEnv.gain.setValueAtTime(GAIN_FLOOR, start);
        clickEnv.gain.exponentialRampToValueAtTime(0.075, start + 0.003);
        clickEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + 0.014);

        click.connect(clickFilter);
        clickFilter.connect(clickEnv);
        clickEnv.connect(this._graph.sfxBus);

        click.onended = () => {
          clickEnv.disconnect();
        };
        click.start(start, randomBufferOffset(this._whiteBuffer, 0.02), 0.02);
      }
    }

    _synthYawnSqueak(t0) {
      const ctx = this._ctx;
      const pitchScale = jitter(0.05);
      const dur = 0.30;

      const osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.setValueAtTime(920 * pitchScale, t0);
      osc.frequency.exponentialRampToValueAtTime(540 * pitchScale, t0 + dur);

      const voiceEnv = ctx.createGain();
      voiceEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      voiceEnv.gain.exponentialRampToValueAtTime(0.095, t0 + 0.055);
      voiceEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      osc.connect(voiceEnv);
      voiceEnv.connect(this._graph.sfxBus);
      osc.onended = () => {
        voiceEnv.disconnect();
      };
      osc.start(t0);
      osc.stop(t0 + dur + 0.015);

      const breath = ctx.createBufferSource();
      breath.buffer = this._pinkBuffer;

      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.setValueAtTime(1250 * pitchScale, t0);
      filter.frequency.exponentialRampToValueAtTime(680 * pitchScale, t0 + dur);
      filter.Q.setValueAtTime(1.3, t0);

      const breathEnv = ctx.createGain();
      breathEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      breathEnv.gain.exponentialRampToValueAtTime(0.16, t0 + 0.08);
      breathEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      breath.connect(filter);
      filter.connect(breathEnv);
      breathEnv.connect(this._graph.sfxBus);
      breath.onended = () => {
        breathEnv.disconnect();
      };
      breath.start(t0, randomBufferOffset(this._pinkBuffer, dur + 0.03), dur + 0.02);
    }

    _synthHissSoft(t0) {
      const ctx = this._ctx;
      const dur = 0.22;

      const noise = ctx.createBufferSource();
      noise.buffer = this._whiteBuffer;

      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(2600 * jitter(0.06), t0);
      bp.frequency.exponentialRampToValueAtTime(1900, t0 + dur);
      bp.Q.setValueAtTime(1.2, t0);

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(5000, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.16, t0 + 0.028);
      env.gain.exponentialRampToValueAtTime(0.11, t0 + 0.11);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      noise.connect(bp);
      bp.connect(lpf);
      lpf.connect(env);
      env.connect(this._graph.sfxBus);

      noise.onended = () => {
        env.disconnect();
      };
      noise.start(t0, randomBufferOffset(this._whiteBuffer, dur + 0.03), dur + 0.02);
    }

    _synthKibbleCrunch(t0) {
      const ctx = this._ctx;
      const count = Math.random() < 0.45 ? 2 : 3;

      for (let i = 0; i < count; i += 1) {
        const start = t0 + i * 0.056 + Math.random() * 0.01;
        const dur = 0.032 + Math.random() * 0.012;

        const noise = ctx.createBufferSource();
        noise.buffer = this._whiteBuffer;

        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(3400 + Math.random() * 2400, start);
        bp.Q.setValueAtTime(2.1, start);

        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(0.28 * (1 - i * 0.14), start + 0.004);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + dur);

        noise.connect(bp);
        bp.connect(env);
        env.connect(this._graph.sfxBus);

        noise.onended = () => {
          env.disconnect();
        };
        noise.start(start, randomBufferOffset(this._whiteBuffer, dur + 0.02), dur + 0.015);
      }
    }

    _synthWetLick(t0) {
      const ctx = this._ctx;

      const tapOsc = ctx.createOscillator();
      tapOsc.type = "sine";
      tapOsc.frequency.setValueAtTime(320 * jitter(0.08), t0);
      tapOsc.frequency.exponentialRampToValueAtTime(590 * jitter(0.08), t0 + 0.036);

      const tapEnv = ctx.createGain();
      tapEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      tapEnv.gain.exponentialRampToValueAtTime(0.095, t0 + 0.007);
      tapEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.04);

      tapOsc.connect(tapEnv);
      tapEnv.connect(this._graph.sfxBus);
      tapOsc.onended = () => {
        tapEnv.disconnect();
      };
      tapOsc.start(t0);
      tapOsc.stop(t0 + 0.05);

      const slurp = ctx.createBufferSource();
      slurp.buffer = this._pinkBuffer;

      const lpf = ctx.createBiquadFilter();
      lpf.type = "bandpass";
      lpf.frequency.setValueAtTime(950 * jitter(0.08), t0 + 0.018);
      lpf.frequency.exponentialRampToValueAtTime(1850 * jitter(0.08), t0 + 0.11);
      lpf.Q.setValueAtTime(2.4, t0 + 0.018);

      const slurpEnv = ctx.createGain();
      slurpEnv.gain.setValueAtTime(GAIN_FLOOR, t0 + 0.018);
      slurpEnv.gain.exponentialRampToValueAtTime(0.28, t0 + 0.048);
      slurpEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.12);

      slurp.connect(lpf);
      lpf.connect(slurpEnv);
      slurpEnv.connect(this._graph.sfxBus);
      slurp.onended = () => {
        slurpEnv.disconnect();
      };
      slurp.start(t0 + 0.018, randomBufferOffset(this._pinkBuffer, 0.13), 0.115);
    }

    _synthWaterLap(t0) {
      const ctx = this._ctx;
      const fStart = 2600 + Math.random() * 500;
      const fEnd = clamp(fStart * 1.48, 3400, 4500);

      const dropOsc = ctx.createOscillator();
      dropOsc.type = "sine";
      dropOsc.frequency.setValueAtTime(fStart, t0);
      dropOsc.frequency.exponentialRampToValueAtTime(fEnd, t0 + 0.042);

      const dropEnv = ctx.createGain();
      dropEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      dropEnv.gain.exponentialRampToValueAtTime(0.11, t0 + 0.006);
      dropEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.048);

      dropOsc.connect(dropEnv);
      dropEnv.connect(this._graph.sfxBus);
      dropOsc.onended = () => {
        dropEnv.disconnect();
      };
      dropOsc.start(t0);
      dropOsc.stop(t0 + 0.058);

      const splash = ctx.createBufferSource();
      splash.buffer = this._whiteBuffer;

      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(2900 + Math.random() * 1400, t0);
      bp.Q.setValueAtTime(2.6, t0);

      const splashEnv = ctx.createGain();
      splashEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      splashEnv.gain.exponentialRampToValueAtTime(0.15, t0 + 0.012);
      splashEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.075);

      splash.connect(bp);
      bp.connect(splashEnv);
      splashEnv.connect(this._graph.sfxBus);
      splash.onended = () => {
        splashEnv.disconnect();
      };
      splash.start(t0, randomBufferOffset(this._whiteBuffer, 0.09), 0.085);
    }

    _synthGroomLick(t0) {
      const ctx = this._ctx;
      const dur = 0.14;

      const noise = ctx.createBufferSource();
      noise.buffer = this._whiteBuffer;

      const bp = ctx.createBiquadFilter();
      bp.type = "bandpass";
      bp.frequency.setValueAtTime(2200 * jitter(0.08), t0);
      bp.frequency.exponentialRampToValueAtTime(4600 * jitter(0.06), t0 + dur);
      bp.Q.setValueAtTime(1.8, t0);

      const env = ctx.createGain();
      env.gain.setValueAtTime(GAIN_FLOOR, t0);
      env.gain.exponentialRampToValueAtTime(0.14, t0 + 0.032);
      env.gain.exponentialRampToValueAtTime(0.11, t0 + 0.095);
      env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      noise.connect(bp);
      bp.connect(env);
      env.connect(this._graph.sfxBus);

      noise.onended = () => {
        env.disconnect();
      };
      noise.start(t0, randomBufferOffset(this._whiteBuffer, dur + 0.03), dur + 0.02);
    }

    _synthScratchSisal(t0) {
      const ctx = this._ctx;
      const strokes = 2;

      for (let i = 0; i < strokes; i += 1) {
        const start = t0 + i * 0.105;
        const dur = 0.095;

        const noise = ctx.createBufferSource();
        noise.buffer = this._whiteBuffer;

        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.setValueAtTime(1200 * jitter(0.1), start);
        bp.frequency.exponentialRampToValueAtTime(3200 * jitter(0.08), start + dur * 0.55);
        bp.frequency.exponentialRampToValueAtTime(1600, start + dur);
        bp.Q.setValueAtTime(2.0, start);

        const modOsc = ctx.createOscillator();
        modOsc.type = "sine";
        modOsc.frequency.setValueAtTime(42 * jitter(0.08), start);

        const modGain = ctx.createGain();
        modGain.gain.setValueAtTime(0.62, start);

        const modDepth = ctx.createGain();
        modDepth.gain.setValueAtTime(0.35, start);

        const env = ctx.createGain();
        env.gain.setValueAtTime(GAIN_FLOOR, start);
        env.gain.exponentialRampToValueAtTime(0.24, start + 0.018);
        env.gain.exponentialRampToValueAtTime(GAIN_FLOOR, start + dur);

        modOsc.connect(modDepth);
        modDepth.connect(modGain.gain);
        noise.connect(bp);
        bp.connect(modGain);
        modGain.connect(env);
        env.connect(this._graph.sfxBus);

        noise.onended = () => {
          env.disconnect();
        };
        modOsc.start(start);
        modOsc.stop(start + dur + 0.02);
        noise.start(start, randomBufferOffset(this._whiteBuffer, dur + 0.03), dur + 0.02);
      }
    }

    _synthPawStep(t0) {
      const ctx = this._ctx;
      const dur = 0.055;

      const osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.setValueAtTime(clamp(215 * jitter(0.08), 180, 240), t0);
      osc.frequency.exponentialRampToValueAtTime(clamp(135 * jitter(0.06), 120, 155), t0 + dur);

      const oscEnv = ctx.createGain();
      oscEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      oscEnv.gain.exponentialRampToValueAtTime(0.10, t0 + 0.008);
      oscEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + dur);

      osc.connect(oscEnv);
      oscEnv.connect(this._graph.sfxBus);
      osc.onended = () => {
        oscEnv.disconnect();
      };
      osc.start(t0);
      osc.stop(t0 + dur + 0.015);

      const pad = ctx.createBufferSource();
      pad.buffer = this._pinkBuffer;

      const lpf = ctx.createBiquadFilter();
      lpf.type = "lowpass";
      lpf.frequency.setValueAtTime(420, t0);

      const padEnv = ctx.createGain();
      padEnv.gain.setValueAtTime(GAIN_FLOOR, t0);
      padEnv.gain.exponentialRampToValueAtTime(0.11, t0 + 0.007);
      padEnv.gain.exponentialRampToValueAtTime(GAIN_FLOOR, t0 + 0.038);

      pad.connect(lpf);
      lpf.connect(padEnv);
      padEnv.connect(this._graph.sfxBus);
      pad.onended = () => {
        padEnv.disconnect();
      };
      pad.start(t0, randomBufferOffset(this._pinkBuffer, 0.05), 0.045);
    }
  }

  if (typeof window !== "undefined") {
    window.CatAudio = CatAudio;
  }
  if (typeof globalThis !== "undefined") {
    globalThis.CatAudio = CatAudio;
  }
})();
