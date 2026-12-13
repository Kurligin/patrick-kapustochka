import { AudioController, Microphone } from './audio'
import { activeClip, typing, type Mode, type Snapshot, type Studio, type Show } from './model'

const slot = 'resonance-v1'
export class SessionController {
  audio = new AudioController()
  mic = new Microphone()
  private key = ''
  private view?: Studio
  private subs = new Set<() => void>()
  private abort = new AbortController()
  private nextTimer = 0
  private lastStatus: Studio['status'] = 'ready'
  private resetting = false
  private sequence = 0
  private cutRequest: Promise<boolean> = Promise.resolve(false)
  private micPending = false
  private failure = ''
  get = () => this.view
  get error() {
    return this.failure
  }
  subscribe = (cb: () => void) => {
    this.subs.add(cb)
    return () => {
      this.subs.delete(cb)
    }
  }
  private notify() {
    for (const cb of this.subs) cb()
  }
  private update(patch: Partial<Studio>) {
    const s = (this.view = { ...this.view!, ...patch })
    if (patch.status || patch.mode || patch.line !== undefined || patch.epoch) {
      sessionStorage.setItem(
        slot,
        JSON.stringify({
          key: this.key,
          epoch: s.epoch,
          rev: s.rev,
          status: s.status,
          line: s.line,
          mode: s.mode,
          heard: s.heard,
          muted: s.muted,
          speed: s.speed,
        }),
      )
    }
    this.notify()
  }
  private async request<T>(
    path: string,
    body: object = {},
    signal?: AbortSignal,
    timeout = 11000,
  ): Promise<T> {
    const binary = body instanceof Int16Array
    const r = await fetch('/api/' + path, {
      method: 'POST',
      headers: {
        Authorization: 'Bearer ' + this.key,
        'Content-Type': binary ? 'application/octet-stream' : 'application/json',
      },
      body: binary ? new Blob([body.slice().buffer]) : JSON.stringify(body),
      signal: signal
        ? AbortSignal.any([signal, AbortSignal.timeout(timeout)])
        : AbortSignal.timeout(timeout),
    })
    if (!r.ok) throw new Error(String(r.status))
    return r.json()
  }
  async init() {
    try {
      const show: Show = await (await fetch('/api/show', { signal: AbortSignal.timeout(6000) })).json()
      let saved = JSON.parse(sessionStorage.getItem(slot) || 'null')
      let current: Snapshot | undefined
      if (saved) {
        this.key = saved.key
        try {
          current = await this.request<Snapshot>('current')
          // Supersede pre-reload work, using the last revision actually shown, not an unseen response.
          current = await this.request<Snapshot>('cut', {
            epoch: Math.max(current.epoch, saved.epoch) + 1,
            base: saved.rev,
          })
        } catch (e) {
          if (e instanceof Error && ['401', '409'].includes(e.message)) {
            saved = null
            current = undefined
          } else throw e
        }
      }
      if (!current) {
        const { key, ...data } = await this.request<Snapshot & { key: string }>('session')
        this.key = key
        current = data
      }
      const status =
        !saved || saved.status === 'ready' ? 'ready' : saved.status === 'waiting' ? 'waiting' : 'paused'
      this.sequence = current.epoch
      this.update({
        ...current,
        show,
        status,
        mode: saved?.mode || 'presentation',
        error: '',
        text: '',
        line: Math.min(saved?.line || 0, current.state.lines.length - 1),
        heard: saved?.heard || [],
        speed: saved?.speed || 1,
        muted: saved?.muted || false,
        metrics: '',
        progress: status === 'waiting' ? 1 : 0,
      })
      this.audio.muteOutput(this.view!.muted)
      this.audio.setRate(this.view!.speed)
    } catch {
      this.failure = 'Нет связи с локальной студией. Проверьте запуск сервера.'
      this.notify()
    }
  }
  private play() {
    if (this.resetting) return
    const s = this.view!
    const key = s.state.lines[s.line]
    const seq = this.sequence
    this.update({ status: 'playing', error: '' })
    void this.audio.play(
      key,
      activeClip(s).text.length,
      () => {
        if (this.sequence !== seq || this.view?.status !== 'playing') return
        this.audio.stop()
        const last = s.line === s.state.lines.length - 1
        this.update({
          heard: [...s.heard, key].slice(-60),
          progress: 1,
          status: last ? 'waiting' : 'playing',
        })
        if (!last) this.nextTimer = window.setTimeout(() => this.jump(s.line + 1), 170)
      },
      () => this.update({ error: 'Звук недоступен. Продолжаем с субтитрами.' }),
    )
  }
  pause = () => {
    if (this.view?.status !== 'playing') return
    clearTimeout(this.nextTimer)
    this.audio.pause()
    this.update({ status: 'paused', progress: this.audio.fraction() })
  }
  toggle = () => {
    const s = this.view!
    if (s.status === 'playing') this.pause()
    else if (typing(s.status) || s.status === 'thinking') this.cancel()
    else {
      this.audio.unlock()
      this.play()
    }
  }
  private jump(n: number) {
    if (this.resetting) return
    clearTimeout(this.nextTimer)
    this.audio.stop()
    this.update({ line: n, progress: 0 })
    this.play()
  }
  next = () => {
    if (this.resetting) return
    const s = this.view!
    if (typing(s.status) || s.status === 'thinking') return
    if (s.line < s.state.lines.length - 1) this.jump(s.line + 1)
    else {
      this.audio.stop()
      this.update({ status: 'waiting', progress: 1 })
    }
  }
  repeat = () => {
    this.jump(this.view!.line)
  }
  rate = () => {
    const steps = [1, 1.25, 1.5, 0.85]
    const speed = steps[(steps.indexOf(this.view!.speed) + 1) % steps.length]
    this.audio.setRate(speed)
    this.update({ speed })
  }
  mute = () => {
    const muted = !this.view!.muted
    this.audio.muteOutput(muted)
    this.update({ muted })
  }
  mode = (mode: Mode) => {
    if (this.view?.status === 'thinking') this.cancel()
    this.update({ mode, metrics: '' })
  }
  text = (text: string) => this.update({ text, error: '' })
  private clear() {
    this.abort.abort()
    this.abort = new AbortController()
    clearTimeout(this.nextTimer)
    this.audio.stop()
    this.mic.cancel()
    this.micPending = false
    return ++this.sequence
  }
  private cut() {
    const s = this.view!
    if (!typing(s.status) && s.status !== 'thinking') this.lastStatus = s.status
    const epoch = this.clear()
    this.update({ epoch, status: 'edit', progress: 0, error: '' })
    this.cutRequest = this.request('cut', { epoch, base: s.rev }, this.abort.signal, 3500)
      .then(() => true)
      .catch(() => {
        if (this.sequence === epoch)
          this.update({
            status: 'edit',
            error: 'Студия не ответила. Повторите отправку или обновите страницу.',
          })
        return false
      })
    return epoch
  }
  edit = () => {
    if (!this.resetting && this.view?.status !== 'edit') this.cut()
  }
  cancel = () => {
    this.cut()
    this.update({
      status: this.lastStatus === 'playing' ? 'paused' : this.lastStatus,
      text: '',
      error: '',
    })
    if (this.lastStatus === 'playing') this.play()
  }
  send = async (question?: string) => {
    const s = this.view!,
      text = (question ?? s.text).trim()
    if (!text || this.resetting || s.status === 'thinking') return
    this.audio.unlock()
    const epoch = this.cut(),
      signal = this.abort.signal
    this.update({ text, status: 'thinking' })
    if (!(await this.cutRequest) || epoch !== this.sequence) return
    try {
      const info = await this.request<{ ticket: string; ms: number; via: string }>(
        'turn',
        { epoch, text, mode: s.mode, at: s.state.lines[s.line] },
        signal,
      )
      if (this.sequence !== epoch) return
      const data = await this.request<Snapshot>('commit', { epoch, ticket: info.ticket }, signal)
      if (this.sequence !== epoch) return
      this.update({
        ...data,
        text: '',
        line: 0,
        progress: 0,
        metrics: `${info.via} · ${Math.round(info.ms)} мс`,
      })
      this.play()
    } catch {
      if (this.sequence === epoch)
        this.update({ status: 'edit', error: 'Ответ не получен. Повторите отправку.' })
    }
  }
  record = async () => {
    if (this.resetting) return
    if (this.view?.status === 'recording') {
      void this.finishRecording()
      return
    }
    if (this.micPending || this.view?.status === 'transcribing') return
    this.audio.unlock()
    const epoch = this.cut()
    if (!this.view?.show.mic || !navigator.mediaDevices?.getUserMedia) {
      this.update({ error: 'Распознавание недоступно. Напишите вопрос.' })
      return
    }
    this.micPending = true
    this.update({ error: 'Разрешите доступ к микрофону…' })
    try {
      const started = await this.mic.begin(() => void this.finishRecording())
      if (epoch !== this.sequence) return
      if (started && (await this.cutRequest) && epoch === this.sequence)
        this.update({ status: 'recording', error: '' })
      else if (epoch === this.sequence) this.mic.cancel()
    } catch {
      if (epoch === this.sequence) {
        this.mic.cancel()
        this.update({
          status: 'edit',
          error: 'Нет доступа к микрофону. Напишите вопрос или разрешите запись в браузере.',
        })
      }
    } finally {
      if (epoch === this.sequence) this.micPending = false
    }
  }
  private async finishRecording() {
    const epoch = this.sequence,
      pcm = this.mic.finish()
    if (pcm.length < 3200) {
      this.update({ status: 'edit', error: 'Слишком короткая запись. Попробуйте ещё раз.' })
      return
    }
    this.update({ status: 'transcribing' })
    try {
      const { text, ms } = await this.request<{ text: string; ms: number }>(
        'listen?epoch=' + epoch,
        pcm,
        this.abort.signal,
        21000,
      )
      if (epoch === this.sequence)
        this.update({
          status: 'edit',
          text,
          error: text
            ? 'Проверьте текст и нажмите Enter.'
            : 'Не слышно речи. Повторите или напишите вопрос.',
          metrics: `Whisper · ${ms} мс`,
        })
    } catch {
      if (epoch === this.sequence)
        this.update({ status: 'edit', error: 'Не удалось распознать речь. Введите текст.' })
    }
  }
  reset = async () => {
    if (this.resetting) return
    this.resetting = true
    this.clear()
    this.update({ status: 'paused', error: '', text: '' })
    try {
      const { key, ...data } = await this.request<Snapshot & { key: string }>('reset')
      // Do not reuse the previous request sequence, even though the new server session starts at 0.
      this.key = key
      this.audio.setRate(1)
      this.audio.muteOutput(false)
      this.update({
        ...data,
        epoch: this.sequence,
        line: 0,
        progress: 0,
        status: 'ready',
        heard: [],
        metrics: '',
        speed: 1,
        muted: false,
      })
    } catch {
      this.update({ error: 'Не удалось начать заново. Обновите страницу.' })
    } finally {
      this.resetting = false
    }
  }
}
