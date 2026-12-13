// A single Web Audio graph. One source at a time; clips can be cached but never queued.
export class AudioController {
  private context?: AudioContext
  private analyser?: AnalyserNode
  private volume?: GainNode
  private source?: AudioBufferSourceNode
  private cache = new Map<string, AudioBuffer>()
  private samples = new Float32Array(512)
  private offset = 0
  private at = 0
  private duration = 1
  private speed = 1
  private epoch = 0
  private timer = 0
  private end?: () => void
  private playing = false
  private isSilent = false
  private mute = false

  unlock() {
    try {
      if (!this.context) {
        this.context = new AudioContext()
        this.volume = this.context.createGain()
        this.volume.gain.value = this.mute ? 0 : 1
        this.analyser = this.context.createAnalyser()
        this.analyser.fftSize = 512
        this.analyser.connect(this.volume).connect(this.context.destination)
      }
      if (this.context.state === 'suspended') void this.context.resume().catch(() => {})
    } catch {
      /* a timed transcript is always available */
    }
  }
  level() {
    if (!this.playing || !this.analyser || this.isSilent) return 0
    this.analyser.getFloatTimeDomainData(this.samples)
    let power = 0
    for (const n of this.samples) power += n * n
    return Math.min(1, Math.sqrt(power / 512) * 6.5)
  }
  muteOutput(muted: boolean) {
    this.mute = muted
    if (this.volume) this.volume.gain.value = muted ? 0 : 1
  }
  private time() {
    return this.isSilent ? performance.now() / 1000 : this.context?.currentTime || 0
  }
  private position() {
    return this.offset + (this.playing ? (this.time() - this.at) * this.speed : 0)
  }
  fraction() {
    return Math.min(1, this.position() / this.duration)
  }
  setRate(rate: number) {
    this.offset = this.position()
    this.at = this.time()
    this.speed = rate
    if (this.source) this.source.playbackRate.value = rate
    if (this.isSilent && this.playing) this.startTimer()
  }
  pause() {
    this.offset = this.position()
    this.playing = false
    this.epoch++
    if (this.source) {
      this.source.onended = null
      this.source.stop()
      this.source.disconnect()
      this.source = undefined
    }
    clearTimeout(this.timer)
  }
  stop() {
    this.pause()
    this.offset = 0
    this.duration = 1
    this.end = undefined
  }
  private startTimer() {
    clearTimeout(this.timer)
    this.timer = window.setTimeout(
      () => this.end?.(),
      ((this.duration - this.offset) * 1000) / this.speed,
    )
  }
  async play(key: string, length: number, end: () => void, noSound: () => void) {
    const epoch = ++this.epoch
    this.unlock()
    const ctx = this.context
    this.end = () => {
      if (epoch === this.epoch) {
        this.playing = false
        this.source = undefined
        end()
      }
    }
    try {
      if (!ctx || !this.analyser) throw Error()
      let clip = this.cache.get(key)
      if (!clip) {
        const response = await fetch(`/voices/${key}.mp3`, { signal: AbortSignal.timeout(3500) })
        if (!response.ok) throw Error()
        clip = await ctx.decodeAudioData(await response.arrayBuffer())
        if (this.cache.size >= 8) this.cache.delete(this.cache.keys().next().value!)
        this.cache.set(key, clip)
      }
      if (epoch !== this.epoch) return
      if (ctx.state !== 'running') throw Error()
      this.isSilent = false
      this.duration = clip.duration
      const src = ctx.createBufferSource()
      this.source = src
      src.buffer = clip
      src.connect(this.analyser)
      src.playbackRate.value = this.speed
      this.at = this.time()
      this.playing = true
      src.onended = this.end
      src.start(0, this.offset)
    } catch {
      if (epoch !== this.epoch) return
      this.isSilent = true
      this.duration = Math.max(2.4, length / 14)
      this.at = this.time()
      this.playing = true
      this.startTimer()
      noSound()
    }
  }
}

// Push-to-talk. Raw mono PCM avoids browser-dependent media codecs and cloud recognition.
export class Microphone {
  private epoch = 0
  private stream?: MediaStream
  private ctx?: AudioContext
  private capture?: ScriptProcessorNode
  private chunks: Float32Array[] = []
  private timer = 0
  level = 0
  cancel() {
    this.epoch++
    clearTimeout(this.timer)
    this.stream?.getTracks().forEach((track) => track.stop())
    this.stream = undefined
    if (this.capture) {
      this.capture.onaudioprocess = null
      this.capture.disconnect()
      this.capture = undefined
    }
    void this.ctx?.close()
    this.ctx = undefined
    this.chunks = []
    this.level = 0
  }
  async begin(limit: () => void) {
    this.cancel()
    const epoch = this.epoch
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    })
    if (epoch !== this.epoch) {
      stream.getTracks().forEach((t) => t.stop())
      return false
    }
    this.stream = stream
    const ctx = (this.ctx = new AudioContext())
    await ctx.resume()
    if (epoch !== this.epoch) return false
    const node = (this.capture = ctx.createScriptProcessor(4096, 1, 1))
    node.onaudioprocess = ({ inputBuffer }) => {
      if (epoch !== this.epoch) return
      const part = inputBuffer.getChannelData(0).slice()
      this.level = Math.min(1, Math.sqrt(part.reduce((a, n) => a + n * n, 0) / part.length) * 9)
      this.chunks.push(part)
    }
    ctx.createMediaStreamSource(stream).connect(node).connect(ctx.destination)
    this.timer = window.setTimeout(limit, 18000)
    return true
  }
  finish() {
    const rate = (this.ctx?.sampleRate || 48000) / 16000
    const data = new Float32Array(this.chunks.length * 4096)
    this.chunks.forEach((v, i) => data.set(v, i * 4096))
    this.cancel()
    const pcm = new Int16Array(Math.min(320000, Math.floor(data.length / rate)))
    for (let i = 0; i < pcm.length; i++) {
      let n = 0,
        j = Math.floor(i * rate),
        end = Math.floor((i + 1) * rate)
      for (let k = j; k < end; k++) n += data[k]
      pcm[i] = Math.max(-32767, Math.min(32767, (n / Math.max(1, end - j)) * 32767))
    }
    return pcm
  }
}
