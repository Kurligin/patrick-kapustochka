import { fetchRaw } from './types'
let ctx: AudioContext | undefined
export function unlock() {
  ctx ??= new AudioContext()
  if (ctx.state === 'suspended') void ctx.resume()
  return ctx
}
export class AudioDirector {
  source?: AudioBufferSourceNode
  gain?: GainNode
  frame = 0
  volume = 0.8
  epoch = 0
  offset = 0
  start = 0
  cache = new Map<string, Promise<AudioBuffer>>()
  controller = new AbortController()
  current = ''
  fetch(text: string, voice: string) {
    const key = JSON.stringify([text, voice])
    let audio = this.cache.get(key)
    if (!audio) {
      audio = fetchRaw('speech', { text, voice }, this.controller.signal)
        .then((r) => r.arrayBuffer())
        .then((buf) => unlock().decodeAudioData(buf))
      this.cache.set(key, audio)
      audio.catch(() => this.cache.delete(key))
    }
    return audio
  }
  setVolume(x: number) {
    this.volume = x
    if (this.gain) this.gain.gain.value = x
  }
  stop(keep = false) {
    this.epoch++
    cancelAnimationFrame(this.frame)
    if (this.source) {
      this.source.onended = null
      this.source.stop()
      this.source.disconnect()
      this.offset += Math.max(0, unlock().currentTime - this.start)
      this.source = undefined
    }
    this.gain?.disconnect()
    if (!keep) {
      this.offset = 0
      this.controller.abort()
      this.controller = new AbortController()
      this.cache.clear()
    }
  }
  async play(
    text: string,
    voice: string,
    onLevel: (v: number) => void,
    onStart: () => void,
    onEnd: () => void,
  ) {
    const key = voice + '\n' + text
    if (key !== this.current) this.offset = 0
    this.current = key
    const ep = this.epoch,
      buf = await this.fetch(text, voice)
    if (ep !== this.epoch) return
    const context = unlock()
    await context.resume()
    if (ep !== this.epoch) return
    const src = (this.source = context.createBufferSource()),
      gain = (this.gain = context.createGain()),
      meter = context.createAnalyser()
    meter.fftSize = 256
    const data = new Uint8Array(256)
    src.buffer = buf
    gain.gain.value = this.volume
    src.connect(meter).connect(gain).connect(context.destination)
    const tick = () => {
      if (ep !== this.epoch) return
      meter.getByteTimeDomainData(data)
      let e = 0
      for (const x of data) e += (x - 128) ** 2
      onLevel(Math.min(1, Math.sqrt(e / 256) / 21))
      this.frame = requestAnimationFrame(tick)
    }
    src.onended = () => {
      if (ep === this.epoch) {
        this.offset = 0
        this.source = undefined
        cancelAnimationFrame(this.frame)
        src.disconnect()
        gain.disconnect()
        onLevel(0)
        this.cache.delete(JSON.stringify([text, voice]))
        onEnd()
      }
    }
    this.start = context.currentTime
    src.start(0, Math.min(this.offset, buf.duration - 0.001))
    onStart()
    tick()
  }
}
export async function record() {
  if (!navigator.mediaDevices?.getUserMedia) throw Error('Микрофон недоступен в этом браузере.')
  const stream = await navigator.mediaDevices
    .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
    .catch(() => {
      throw Error('Разрешите доступ к микрофону в браузере или задайте вопрос текстом.')
    })
  let recorder: MediaRecorder
  try {
    recorder = new MediaRecorder(stream)
    recorder.start()
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop())
    throw e
  }
  const chunks: Blob[] = []
  recorder.ondataavailable = (e) => chunks.push(e.data)
  return async (discard = false) => {
    const ready = new Promise<void>((r) => (recorder.onstop = () => r()))
    recorder.stop()
    stream.getTracks().forEach((t) => t.stop())
    await ready
    if (discard) return
    const audio = await unlock().decodeAudioData(await new Blob(chunks).arrayBuffer())
    const offline = new OfflineAudioContext(1, Math.ceil(audio.duration * 16000), 16000)
    const src = offline.createBufferSource()
    src.buffer = audio
    src.connect(offline.destination)
    src.start()
    const data = (await offline.startRendering()).getChannelData(0)
    return new Blob([Int16Array.from(data, (x) => Math.max(-32768, Math.min(32767, x * 32767)))], {
      type: 'application/octet-stream',
    })
  }
}
