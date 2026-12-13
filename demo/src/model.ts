export type Host = 'lera' | 'max'
export type Mode = 'presentation' | 'live'
export type Fact = 'regular' | 'fast' | 'click'
export type Status =
  'ready' | 'playing' | 'paused' | 'edit' | 'recording' | 'transcribing' | 'thinking' | 'waiting'
export type Quote = 'exception' | 'button' | 'missing'
export type Clip = {
  host: Host
  text: string
  source: null | Quote
  shot: 'wide' | 'close' | 'insert' | 'ask' | 'boundary'
}
export type Show = {
  clips: Record<string, Clip>
  prompts: Record<string, [string, [string, string][]]>
  source: { title: string; url: string; date: string; quotes: Record<Quote, string> }
  facts: Record<Fact, string>
  provider: string
  mic: boolean
}
export type Lesson = {
  fact: Fact
  pending: Fact | null
  branch: Fact | null
  route: 'button' | 'missing' | 'contrast'
  ask: string
  lines: string[]
  changes: [Fact, Fact][]
  errors: string[]
  history: string[]
  passed: string[]
}
export type Snapshot = { state: Lesson; rev: number; epoch: number }
export type Studio = Snapshot & {
  show: Show
  mode: Mode
  status: Status
  line: number
  text: string
  error: string
  speed: number
  muted: boolean
  metrics: string
  progress: number
  heard: string[]
}
export const hosts = { lera: { name: 'Лера', role: 'Эксперт' }, max: { name: 'Макс', role: 'Стажёр' } }
export const typing = (status: Status) => ['edit', 'recording', 'transcribing'].includes(status)
export const activeClip = (s: Studio) => s.show.clips[s.state.lines[s.line]]
