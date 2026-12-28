/** The live channel: WebSocket, microphone capture and gapless playback. Framework-free on purpose. */
export type State = "idle" | "standby" | "listening" | "thinking" | "speaking";
type Handler = (m: any) => void;

export class Live {
  private ws: WebSocket | null = null;
  private ctx: AudioContext | null = null;
  /** The microphone has its own context: in Safari, capture can suspend the one that plays sound. */
  private micCtx: AudioContext | null = null;
  private queue: { buf: AudioBuffer; src: AudioBufferSourceNode }[] = [];
  private watchdog = 0;
  private stream: MediaStream | null = null;
  private node: AudioWorkletNode | null = null;
  private micAnalyser: AnalyserNode | null = null;
  private outAnalyser: AnalyserNode | null = null;
  private sources = new Set<AudioBufferSourceNode>();
  private playAt = 0;
  private wakeLock: { release(): Promise<void> } | null = null;
  private retry = 0;
  private again = 0;
  private silence = 0;
  private stopped = false;
  private standby = false;
  private spectrum = new Uint8Array(128);
  /** Reopened on the server after a reconnect. */
  conversationId: string | null = null;
  micActive = false;
  playing = false;
  state: State = "idle";

  constructor(private on: Handler) {}

  connect(): void {
    this.stopped = false;
    clearTimeout(this.again);
    const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
    ws.binaryType = "arraybuffer";
    this.ws = ws;
    // A connection that neither opens nor fails would otherwise hang for minutes.
    const slow = setTimeout(() => { if (ws.readyState === WebSocket.CONNECTING) { ws.onclose = null; ws.close(); lost(); } }, 5000);
    ws.onopen = () => {
      clearTimeout(slow);
      this.retry = 0;
      if (this.conversationId) this.send({ type: "open", conversationId: this.conversationId });
      this.on({ type: "online", online: true });
      if (this.micActive) this.send({ type: "mic_on", standby: this.standby });
    };
    ws.onmessage = (e) => {
      if (e.data instanceof ArrayBuffer) return this.play(e.data);
      const m = JSON.parse(e.data);
      if (m.type === "state") this.state = m.state;
      if (m.type === "stop_audio") this.stopPlayback();
      if (m.type === "conversation") this.conversationId = m.id;
      if (m.type === "mic_stopped") void this.micOff(false);
      this.on(m);
    };
    const lost = () => {
      clearTimeout(slow);
      if (this.ws !== ws) return;
      this.stopPlayback();
      this.on({ type: "online", online: false });
      if (!this.stopped) this.again = window.setTimeout(() => { if (!this.stopped) this.connect(); }, Math.min(3000, 300 * 2 ** this.retry++));
    };
    ws.onclose = lost;
  }

  /** The page is visible again or the network is back: do not wait for the next retry. */
  wake(): void { if (!this.stopped && (!this.ws || this.ws.readyState >= WebSocket.CLOSING)) this.connect(); }

  disconnect(): void { this.stopped = true; clearTimeout(this.again); void this.micOff(false); this.stopPlayback(); this.ws?.close(); this.ws = null; }

  send(m: object): boolean {
    if (this.ws?.readyState !== WebSocket.OPEN) return false;
    this.ws.send(JSON.stringify(m));
    return true;
  }

  /** Must run inside a tap: iOS starts audio only from a user gesture. */
  unlock(): AudioContext {
    if (!this.ctx) {
      this.ctx = new AudioContext({ latencyHint: "interactive" });
      this.outAnalyser = this.ctx.createAnalyser();
      this.outAnalyser.fftSize = 256;
      this.outAnalyser.connect(this.ctx.destination);
    }
    if (this.ctx.state !== "running") void this.ctx.resume();
    return this.ctx;
  }

  async micOn(standby: boolean): Promise<void> {
    if (!navigator.mediaDevices?.getUserMedia) throw Object.assign(new Error("insecure"), { code: "mic_insecure" });
    this.unlock();
    if (!this.stream) {
      try {
        this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
      } catch { throw Object.assign(new Error("denied"), { code: "mic_denied" }); }
      const ctx = (this.micCtx = new AudioContext());
      if (ctx.state !== "running") await ctx.resume();
      await ctx.audioWorklet.addModule("/capture.js");
      const src = ctx.createMediaStreamSource(this.stream);
      this.micAnalyser = ctx.createAnalyser();
      this.micAnalyser.fftSize = 256;
      this.node = new AudioWorkletNode(ctx, "capture", { numberOfInputs: 1, numberOfOutputs: 0 });
      this.node.port.onmessage = (e) => { if (this.micActive && this.ws?.readyState === WebSocket.OPEN && this.ws.bufferedAmount < 500_000) this.ws.send(e.data); };
      src.connect(this.micAnalyser);
      src.connect(this.node);
      const track = this.stream.getAudioTracks()[0]!;
      track.onended = () => void this.micOff();
      track.onmute = () => this.on({ type: "mic_muted", muted: true });
      track.onunmute = () => this.on({ type: "mic_muted", muted: false });
    }
    this.listenForSilence();
    this.unlock(); // Safari may have interrupted playback while asking for the microphone
    this.micActive = true;
    this.standby = standby;
    this.send({ type: "mic_on", standby });
    this.on({ type: "mic", active: true });
    try { this.wakeLock = await (navigator as any).wakeLock?.request("screen"); } catch { /* optional */ }
  }

  /** A microphone that delivers nothing at all looks the same as an assistant that ignores you. Tell them apart. */
  private listenForSilence(): void {
    clearInterval(this.silence);
    let dead = 0;
    const buf = new Uint8Array(256);
    this.silence = window.setInterval(() => {
      if (!this.micAnalyser) return;
      if (this.micCtx && this.micCtx.state !== "running") void this.micCtx.resume().catch(() => {});
      this.micAnalyser.getByteTimeDomainData(buf);
      const flat = buf.every((v) => v >= 127 && v <= 129) && !this.hearsAnything();
      dead = flat ? dead + 1 : 0;
      if (dead === 12) this.on({ type: "mic_silent", silent: true });
      if (!flat) this.on({ type: "mic_silent", silent: false });
    }, 500);
  }
  private hearsAnything(): boolean {
    const f = new Float32Array(256);
    this.micAnalyser!.getFloatTimeDomainData(f);
    return f.some((v) => Math.abs(v) > 0.0002);
  }

  async micOff(tell = true): Promise<void> {
    if (tell && this.micActive) this.send({ type: "mic_off" });
    this.micActive = false;
    clearInterval(this.silence);
    this.node?.disconnect();
    this.node = null;
    this.stream?.getTracks().forEach((x) => { x.onended = x.onmute = x.onunmute = null; x.stop(); });
    this.stream = null;
    this.micAnalyser = null;
    void this.micCtx?.close().catch(() => {});
    this.micCtx = null;
    void this.wakeLock?.release().catch(() => {});
    this.wakeLock = null;
    this.on({ type: "mic", active: false });
  }

  private play(data: ArrayBuffer): void {
    const ctx = this.unlock();
    const rate = new DataView(data).getUint32(4, true);
    const pcm = new Int16Array(data, 8, (data.byteLength - 8) >> 1);
    if (!pcm.length) return;
    const buf = ctx.createBuffer(1, pcm.length, rate);
    const ch = buf.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) ch[i] = pcm[i]! / 32768;
    this.schedule(buf);
    this.setPlaying(true);
    if (!this.watchdog) this.watch(ctx.currentTime, false);
  }

  /** If the audio clock stands still, playback is dead however healthy it looks: rebuild it once, then say so. */
  private watch(from: number, rebuilt: boolean): void {
    this.watchdog = window.setTimeout(() => {
      this.watchdog = 0;
      if (!this.sources.size || (this.ctx && this.ctx.state === "running" && this.ctx.currentTime > from)) return;
      if (rebuilt) { this.stopPlayback(); this.on({ type: "error", code: "sound_blocked", message: "The browser blocked sound" }); return; }
      const waiting = this.queue.map((q) => q.buf);
      for (const s of this.sources) s.onended = null;
      this.sources.clear();
      this.queue = [];
      void this.ctx?.close().catch(() => {});
      this.ctx = null;
      this.playAt = 0;
      const ctx = this.unlock();
      for (const b of waiting) this.schedule(b);
      this.watch(ctx.currentTime, true);
    }, 900);
  }

  private schedule(buf: AudioBuffer): void {
    const ctx = this.ctx!;
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(this.outAnalyser!);
    this.playAt = Math.max(this.playAt, ctx.currentTime + 0.06);
    src.start(this.playAt);
    this.playAt += buf.duration;
    this.sources.add(src);
    this.queue.push({ buf, src });
    src.onended = () => {
      this.sources.delete(src);
      this.queue = this.queue.filter((q) => q.src !== src);
      // A short grace period: the next sentence may still be on its way.
      if (!this.sources.size) setTimeout(() => { if (!this.sources.size) this.setPlaying(false); }, 250);
    };
  }

  private setPlaying(v: boolean): void {
    if (this.playing === v) return;
    this.playing = v;
    this.send({ type: "playback", active: v });
    this.on({ type: "playing", active: v });
  }

  stopPlayback(): void {
    for (const s of this.sources) { s.onended = null; try { s.stop(); } catch { /* not started */ } }
    this.sources.clear();
    this.queue = [];
    clearTimeout(this.watchdog);
    this.watchdog = 0;
    this.playAt = 0;
    this.setPlaying(false);
  }

  /** 0..1 loudness and a spectrum of whoever is speaking, for the visualisation. */
  levels(): { level: number; spectrum: Uint8Array } {
    const a = this.playing ? this.outAnalyser : this.micAnalyser;
    if (!a) { this.spectrum.fill(0); return { level: 0, spectrum: this.spectrum }; }
    a.getByteFrequencyData(this.spectrum);
    let sum = 0;
    for (let i = 1; i < 48; i++) sum += this.spectrum[i]!;
    return { level: Math.min(1, sum / 47 / 150), spectrum: this.spectrum };
  }
}
