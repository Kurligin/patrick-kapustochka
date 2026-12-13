import { activeClip, typing, type Host, type Studio } from './model'

export interface VisualAssetProvider {
  turn: (host: Host) => string[]
}
export const lightSculptures: VisualAssetProvider = {
  turn: (host) => [61, 56, 50, 45, 40, 35, 30, 26, 22].map((deg) => `/studio/${host}${deg}.webp`),
}

// The renderer consumes a shot, not a lesson script. Another renderer can use the same cuts for video.
export function direct(s: Studio) {
  const clip = activeClip(s),
    { status, state } = s
  const live = status === 'playing',
    ready = status === 'ready'
  const awaiting = typing(status) || status === 'thinking'
  const task = clip.shot === 'ask' || status === 'waiting'
  const choice = !awaiting && !ready && task
  const answering = awaiting && task && state.ask !== 'done'
  const speaker = ready || awaiting || status === 'waiting' ? null : clip.host
  const insert = !choice && !awaiting && !ready && clip.shot === 'insert'
  const facing = awaiting || choice ? ('you' as const) : ('studio' as const)
  const shot = ready
    ? 'opening'
    : awaiting
      ? 'listen'
      : choice
        ? 'question'
        : insert
          ? 'source'
          : clip.shot
  const route =
    state.route === 'contrast'
      ? 'Тип доставки'
      : state.route === 'missing'
        ? 'Без кнопки'
        : 'Где кнопка?'
  const detour = state.branch
    ? 'Другой пример'
    : state.pending
      ? 'Поправка'
      : state.ask === 'clarify'
        ? 'Уточнение'
        : ''
  const step = ready
    ? 0
    : state.ask === 'done'
      ? 3
      : detour
        ? 1
        : task || state.passed.length
          ? 2
          : s.rev || s.line > 1
            ? 1
            : 0
  return {
    clip,
    shot,
    facing,
    choice,
    speaker,
    insert,
    live,
    ready,
    awaiting,
    answering,
    step,
    route,
    detour,
  }
}
export type Scene = ReturnType<typeof direct>
