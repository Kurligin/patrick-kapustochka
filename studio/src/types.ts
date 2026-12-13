export type Status = {
  provider: 'off' | 'api' | 'local' | 'chatgpt'
  model: string
  models: { id: string; name: string }[]
  verified: boolean
  configured: boolean
  error: string
  connection: string
  limit: number
  calls: number
  ms: number
  tokens: number
  local: boolean
  env: boolean
  defaultModel: string
  registered: boolean
  tts: boolean
  stt: boolean
}
export type Doc = {
  name: string
  parts: { id: number; label: string; text: string }[]
  warning: string
}
export type Topic = {
  title: string
  detail: string
  minutes: number
  example: string
  task: string
  refs: number[]
}
export type Issue = { kind: string; text: string; refs: number[] }
export type Plan = { title: string; summary: string; goals: string[]; topics: Topic[]; issues: Issue[] }
export type Analysis = {
  summary: string
  knowledge: string[]
  goal: string
  audience: string
  outline: string[]
  issues: Issue[]
}
export type Setup = {
  title: string
  team: string
  audience: string
  level: string
  goal: string
  minutes: number
  style: string
  depth: string
  wishes: string
  names: string[]
  roles: string[]
  voices: string[]
}
export type Draft = { docs: Doc[]; settings: Setup; plan: Plan | null; analysis: Analysis | null }
export type Course = {
  id: string
  draft: Draft
  version: number
  rev: number
  changed: boolean
  inbox: { text: string; version: number }[]
  published: Draft | null
}
export type Listing = { title: string; summary: string; minutes: number; topics: number; docs: number }
export type Library = {
  courses: (Omit<Course, 'draft' | 'published'> & { draft: Listing; published: Listing | null })[]
  sessions: {
    id: string
    cid: string
    title: string
    version: number
    done: number
    count: number
    updated: number
    ended: boolean
    preview: boolean
  }[]
}
export type Line = { who: number; text: string; interrupted?: boolean; refs?: number[] }
export type Session = {
  id: string
  cid: string
  course: Draft & { plan: Plan }
  version: number
  rev: number
  preview: boolean
  queue: (Topic & { key: number; played: number; personal?: string })[]
  pos: number
  scene: {
    quote?: string
    op: string
    lines: Line[]
    basis: string
    refs: number[]
    model: string
    route?: string
  } | null
  line: number
  log: Line[]
  done: number[]
  quiz: { question: string; refs: number[] } | null
  results: {
    quote?: string
    answer: string
    question: string
    result: string
    feedback: string
    recommendation: string
    refs: number[]
  }[]
  gaps: { text: string; sent: boolean }[]
  ended: boolean
  changes: { route: string; title: string; why: string; question: string }[]
}
export type Common = {
  status: Status
  refresh: () => Promise<void>
  settings: () => void
  back: () => void
  notify: (message: string) => void
}
export async function fetchRaw(url: string, body?: unknown, signal?: AbortSignal, method?: string) {
  const form = body instanceof FormData || body instanceof Blob
  const res = await fetch('/api/' + url, {
    method: method ?? (body === undefined ? 'GET' : 'POST'),
    signal,
    headers: { 'X-Studio': '1', ...(!form ? { 'Content-Type': 'application/json' } : {}) },
    body: form ? body : JSON.stringify(body),
  }).catch((e) => {
    if (e.name === 'AbortError') throw e
    throw Error('Сервер студии недоступен. Проверьте запуск и повторите.')
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw Error(data.detail || `Ошибка сервера (${res.status}). Повторите запрос.`)
  }
  return res
}
export async function api<T>(
  url: string,
  body?: unknown,
  signal?: AbortSignal,
  method?: string,
): Promise<T> {
  return (await fetchRaw(url, body, signal, method)).json()
}
export const message = (e: unknown) =>
  e instanceof Error ? e.message : 'Не удалось выполнить действие.'
export const label = (s: Status) =>
  s.provider === 'off'
    ? 'AI не подключён'
    : s.error
      ? 'Ошибка подключения'
      : s.verified
        ? 'Соединение подтверждено'
        : 'Требуется проверка'
export const provider = (p: Status['provider']) =>
  ({ local: 'На Mac', api: 'OpenAI API', chatgpt: 'ChatGPT', off: 'AI не подключён' })[p]
