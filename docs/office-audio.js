/* Virtual Office 2.0 — Pure Web Audio API Procedural Soundscape (Muted by default) */
class OfficeAudioEngine {
  constructor() {
    this.ctx = null;
    this.enabled = false;
    this.ambientGain = null;
    this.lastStepAt = 0;
    this.lastTypeAt = 0;
  }

  ensureContext() {
    if (!this.ctx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return null;
      this.ctx = new Ctx();
    }
    if (this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  toggle() {
    this.enabled = !this.enabled;
    if (this.enabled) {
      const ctx = this.ensureContext();
      if (ctx) {
        this._startAmbient(ctx);
        this.playChime([523.25, 659.25], 0.08);
      }
    } else if (this.ambientGain && this.ctx) {
      this.ambientGain.gain.setTargetAtTime(0, this.ctx.currentTime, 0.15);
    }
    return this.enabled;
  }

  _startAmbient(ctx) {
    if (!this.ambientGain) {
      const bufferSize = ctx.sampleRate * 2;
      const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      let lastOut = 0;
      for (let i = 0; i < bufferSize; i++) {
        const white = Math.random() * 2 - 1;
        data[i] = (lastOut + 0.02 * white) / 1.02;
        lastOut = data[i];
      }
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.loop = true;

      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 320;

      const gain = ctx.createGain();
      gain.gain.value = 0.025;
      src.connect(filter);
      filter.connect(gain);
      gain.connect(ctx.destination);
      src.start();
      this.ambientGain = gain;
    } else {
      this.ambientGain.gain.setTargetAtTime(0.025, ctx.currentTime, 0.2);
    }
  }

  playStep() {
    if (!this.enabled) return;
    const now = performance.now();
    if (now - this.lastStepAt < 230) return;
    this.lastStepAt = now;
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "triangle";
    osc.frequency.setValueAtTime(110 + Math.random() * 25, t);
    osc.frequency.exponentialRampToValueAtTime(55, t + 0.045);
    g.gain.setValueAtTime(0.035, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.05);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.055);
  }

  playType() {
    if (!this.enabled) return;
    const now = performance.now();
    if (now - this.lastTypeAt < 180) return;
    this.lastTypeAt = now;
    const ctx = this.ensureContext();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = "square";
    osc.frequency.setValueAtTime(600 + Math.random() * 350, t);
    g.gain.setValueAtTime(0.012, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.025);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.03);
  }

  playPlace() {
    if (!this.enabled) return;
    this.playChime([392, 523.25], 0.07);
  }

  playSuccess() {
    if (!this.enabled) return;
    this.playChime([523.25, 659.25, 783.99, 1046.5], 0.09);
  }

  playAlert() {
    if (!this.enabled) return;
    this.playChime([440, 349.23], 0.09);
  }

  playChime(notes = [523.25, 659.25], vol = 0.08) {
    if (!this.enabled) return;
    const ctx = this.ensureContext();
    if (!ctx) return;
    notes.forEach((freq, i) => {
      const t = ctx.currentTime + i * 0.075;
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, t);
      g.gain.setValueAtTime(0.001, t);
      g.gain.linearRampToValueAtTime(vol, t + 0.015);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.24);
      osc.connect(g);
      g.connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.26);
    });
  }
}

window.OfficeAudio = new OfficeAudioEngine();
