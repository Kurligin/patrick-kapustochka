import { useEffect, useRef, useState, RefObject } from 'react'
import {
  Play,
  Pause,
  Microphone,
  Stop,
  ArrowUp,
  ArrowLeft,
  SpeakerHigh,
  SpeakerSlash,
  ArrowsOut,
  ArrowsIn,
  FileText,
  Check,
  ChatText,
  ListNumbers,
  ArrowRight,
  ArrowCounterClockwise,
  Flag,
  Exam,
  X,
  CaretRight,
  SkipForward,
  Waveform,
  BookOpen,
  DownloadSimple,
  GearSix,
  HandPalm,
  TextT,
} from '@phosphor-icons/react'
import { Common, Session, Line, api, message, Setup } from './types'
import { Wait, Modal, ErrorBox, SourceView } from './shared'
import { AudioDirector, record, unlock } from './media'

type Phase =
  | 'pause'
  | 'generate'
  | 'prepare'
  | 'play'
  | 'read'
  | 'question'
  | 'permit'
  | 'mic'
  | 'decode'
  | 'test'
  | 'grade'
  | 'feedback'
  | 'end'
  | 'error'
  | 'complete'
type Operation = 'ask' | 'lesson' | 'grade' | 'quiz'
type Panel = 'program' | 'log' | 'leave' | ''
const captions: Record<Phase, string> = {
  pause: 'На паузе',
  generate: 'AI готовит разговор',
  prepare: 'Озвучиваем реплику',
  play: 'В эфире',
  read: 'Текстовый режим',
  question: 'Ваш вопрос',
  permit: 'Ждём разрешения',
  mic: 'Идёт запись',
  decode: 'Whisper распознаёт речь',
  test: 'Проверка понимания',
  grade: 'AI проверяет ответ',
  feedback: 'Разбор ответа',
  end: 'Занятие завершено',
  error: 'Эфир остановлен',
  complete: 'Конец программы',
}
const basis: Record<string, string> = {
  source: 'По материалам',
  example: 'Пример',
  gap: 'В источниках нет ответа',
  general: 'Объяснение',
}
const asset = (host: number, angle: number) => `/hosts/${host ? 'max' : 'lera'}${angle}.webp`
const angles = [22, 26, 30, 35, 40, 45, 50, 56, 61]
function VirtualHost({
  index,
  active,
  listen,
  setup,
}: {
  index: number
  active: boolean
  listen: boolean
  setup: Setup
}) {
  const [frame, setFrame] = useState(8)
  const target = listen ? 0 : 8
  useEffect(() => {
    if (target === frame) return
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setFrame(target)
      return
    }
    const id = window.setTimeout(() => setFrame(frame + Math.sign(target - frame)), 38)
    return () => clearTimeout(id)
  }, [target, frame])
  return (
    <div className={'host h' + index + (active ? ' speaking' : '')}>
      <div className="portraitStack">
        {angles.map((a, i) => (
          <img src={asset(index, a)} key={a} style={{ opacity: i === frame ? 1 : 0 }} alt="" />
        ))}
      </div>
      <div className="hostLabel">
        <b>
          {active && <Waveform />}
          {setup.names[index]}
        </b>
        <span>{setup.roles[index]}</span>
      </div>
    </div>
  )
}
function Scene({
  phase,
  line,
  setup,
  level,
}: {
  phase: Phase
  line?: Line
  setup: Setup
  level: RefObject<HTMLDivElement | null>
}) {
  const listen = [
    'question',
    'permit',
    'mic',
    'decode',
    'test',
    'feedback',
    'grade',
    'complete',
    'end',
    'error',
  ].includes(phase)
  const active = phase === 'play' ? line?.who : -1
  return (
    <div
      className={'stage ' + (listen ? 'listen' : '') + ' cam' + active}
      ref={level}
      data-sound={active}
    >
      <div className="orbit" />
      {[0, 1].map((i) => (
        <VirtualHost key={i} index={i} active={active === i} setup={setup} listen={listen} />
      ))}
      <div className="betweenHosts">
        {phase === 'mic' ? (
          <Microphone />
        ) : listen ? (
          <HandPalm />
        ) : phase === 'play' ? (
          <span className="ripple" />
        ) : null}
      </div>
    </div>
  )
}
function Quote({ text }: { text?: string }) {
  return text ? (
    <blockquote>
      <span>Из документа</span>«{text}»
    </blockquote>
  ) : null
}
function exportNotes(s: Session) {
  const content = [
    '# ' + s.course.plan.title,
    ...[
      ...s.log,
      ...(s.scene ? s.scene.lines.slice(0, s.line).map((l) => ({ ...l, refs: s.scene!.refs })) : []),
    ].map(
      (l) =>
        `**${s.course.settings.names[l.who] || 'Вы'}:** ${l.text}${l.interrupted ? ' [прервано]' : ''} ${l.refs?.length ? '(№ ' + l.refs.join(', ') + ')' : ''}`,
    ),
    '## Проверка',
    ...s.results.map(
      (r) =>
        `${r.question}\n\n${r.answer}\n\n${r.result}: ${r.feedback}\n\n${r.recommendation}${r.quote ? `\n\n> ${r.quote}` : ''}`,
    ),
    '## Источники',
    ...s.course.docs.flatMap((d) =>
      d.parts
        .filter(
          (p) =>
            s.log.some((l) => l.refs?.includes(p.id)) || s.results.some((r) => r.refs.includes(p.id)),
        )
        .map((p) => `№ ${p.id} · ${d.name} · ${p.label}\n\n${p.text}`),
    ),
  ].join('\n\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([content], { type: 'text/markdown;charset=utf-8' }))
  a.download = 'Конспект.md'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 3000)
}
export function Studio({
  session: initial,
  back,
  refresh,
  status,
  settings,
}: Common & { session: Session }) {
  const [s, setS] = useState(initial),
    live = useRef(initial),
    alive = useRef(true),
    [phase, setPhase] = useState<Phase>(initial.ended ? 'end' : initial.quiz ? 'test' : 'pause'),
    [panel, setPanel] = useState<Panel>(''),
    [refs, show] = useState<number[]>(),
    [text, setText] = useState(''),
    [error, err] = useState(''),
    [full, setFull] = useState(false),
    [vol, volume] = useState(0.8),
    [silent, mute] = useState(!status.tts),
    [loadingQuestion, responding] = useState(false)
  const question = useRef<HTMLTextAreaElement>(null),
    level = useRef<HTMLDivElement>(null),
    audio = useRef(new AudioDirector()),
    epoch = useRef(0),
    ctrl = useRef(new AbortController()),
    stopRec = useRef<Awaited<ReturnType<typeof record>> | null>(null),
    timer = useRef(0),
    retry = useRef<() => void>(() => resume()),
    next = useRef<{ rev: number; ticket: Promise<{ ticket: string } | null> } | undefined>(undefined),
    pending = useRef<Promise<void>>(Promise.resolve()),
    model = useRef(status.connection),
    silentRef = useRef(silent)
  const url = 'sessions/' + s.id + '/',
    setup = s.course.settings,
    here = s.queue[s.pos],
    line = s.scene?.lines[s.line],
    writing = ['question', 'mic', 'decode', 'permit'].includes(phase),
    playing = ['play', 'prepare', 'read', 'generate'].includes(phase),
    graded = s.results.at(-1),
    personal = s.queue.some((t) => t.key < 0),
    lastChange = s.changes.at(-1)
  function valid(i: number) {
    return alive.current && epoch.current === i
  }
  function amplitude(v: number) {
    level.current?.style.setProperty('--energy', String(v))
  }
  function cancel(keep = false) {
    epoch.current++
    ctrl.current.abort()
    ctrl.current = new AbortController()
    next.current = undefined
    audio.current.stop(keep)
    amplitude(0)
    window.clearTimeout(timer.current)
    if (stopRec.current) {
      void stopRec.current(true)
      stopRec.current = null
    }
    return epoch.current
  }
  function pause() {
    cancel(true)
    if (!s.ended) setPhase(live.current.quiz ? 'test' : 'pause')
  }
  function failure(e: unknown, i: number) {
    if (!valid(i)) return
    cancel()
    err(message(e))
    setPhase('error')
    void refresh()
  }
  function save(path: string, body: object) {
    const result = api<Session>(url + path, { ...body, rev: live.current.rev }).then((updated) => {
      live.current = updated
      if (alive.current) setS(updated)
    })
    pending.current = result.catch(() => {})
    return result
  }
  function prefetch(i: number) {
    const a = live.current
    if (
      !valid(i) ||
      status.provider !== 'local' ||
      !a.scene ||
      next.current ||
      silentRef.current ||
      !a.queue[a.pos]
    )
      return
    const t = a.queue[a.pos]
    if (a.scene.op === 'lesson' && t.played + 1 >= t.minutes && a.pos === a.queue.length - 1) return
    const ticket = api<{ ticket: string }>(
      url + 'prepare',
      { op: 'lesson', rev: a.rev, ahead: true, connection: model.current },
      ctrl.current.signal,
    ).catch(() => null)
    next.current = { ticket, rev: a.rev + a.scene.lines.length - a.line }
  }
  async function generate(op: Operation, input = '', id?: number) {
    const i = id ?? cancel()
    err('')
    responding(op === 'ask')
    setPhase(op === 'grade' ? 'grade' : 'generate')
    retry.current = () => void generate(op, input)
    try {
      await pending.current
      if (!valid(i)) return
      const cur = live.current
      const future = next.current
      next.current = undefined
      let ticket = op === 'lesson' && future?.rev === cur.rev ? await future.ticket : null
      if (!valid(i)) return
      if (!ticket)
        ticket = await api<{ ticket: string }>(
          url + 'prepare',
          { op, rev: cur.rev, text: input, connection: model.current },
          ctrl.current.signal,
        )
      if (!valid(i)) return
      await save('accept', ticket)
      if (!valid(i)) return
      setText('')
      responding(false)
      void refresh()
      if (op === 'quiz') {
        setPhase('test')
        return
      }
      if (op === 'grade') {
        setPhase('feedback')
        return
      }
      void drive(i)
    } catch (e) {
      failure(e, i)
    }
  }
  async function drive(i: number) {
    if (!valid(i)) return
    const a = live.current
    if (a.ended) {
      setPhase('end')
      return
    }
    if (a.quiz) {
      setPhase('test')
      return
    }
    if (!a.scene) {
      if (a.pos >= a.queue.length) {
        setPhase('complete')
        return
      }
      return generate('lesson', '', i)
    }
    retry.current = () => resume()
    if (silentRef.current) {
      setPhase('read')
      return
    }
    const l = a.scene.lines[a.line],
      after = a.scene.lines[a.line + 1]
    setPhase('prepare')
    try {
      await audio.current.play(
        l.text,
        setup.voices[l.who],
        amplitude,
        () => {
          if (!valid(i)) return
          setPhase('play')
          if (after) void audio.current.fetch(after.text, setup.voices[after.who]).catch(() => {})
          prefetch(i)
        },
        () => void heard(i),
      )
    } catch (e) {
      failure(e, i)
    }
  }
  async function heard(i: number) {
    if (!valid(i)) return
    setPhase('prepare')
    try {
      await save('move', { op: 'heard' })
      if (valid(i)) void drive(i)
    } catch (e) {
      failure(e, i)
    }
  }
  function resume() {
    if (!silentRef.current) unlock()
    const i = cancel(true)
    err('')
    setPanel('')
    void pending.current.then(() => drive(i))
  }
  async function move(op: 'end' | 'jump' | 'return' | 'skipQuiz', pos = 0) {
    const i = cancel()
    setPanel('')
    setText('')
    err('')
    setPhase('pause')
    retry.current = () => void move(op, pos)
    try {
      await pending.current
      if (!valid(i)) return
      await save('move', { op, pos })
      if (valid(i)) void drive(i)
    } catch (e) {
      failure(e, i)
    }
  }
  function interrupt() {
    cancel()
    err('')
    setPhase('question')
    window.setTimeout(() => question.current?.focus(), 0)
  }
  async function startMic() {
    const i = cancel()
    err('')
    setPhase('permit')
    try {
      unlock()
      const finish = await record()
      if (!valid(i)) {
        void finish(true)
        return
      }
      stopRec.current = finish
      setPhase('mic')
      timer.current = window.setTimeout(() => void finishMic(), 59000)
    } catch (e) {
      if (valid(i)) {
        err(message(e))
        setPhase('question')
      }
    }
  }
  async function finishMic() {
    const fn = stopRec.current
    if (!fn) return
    window.clearTimeout(timer.current)
    stopRec.current = null
    const i = epoch.current
    setPhase('decode')
    try {
      const blob = await fn()
      if (!valid(i) || !blob) return
      const res = await api<{ text: string }>('dictate', blob, ctrl.current.signal)
      if (!valid(i)) return
      setText((v) => (v + ' ' + res.text).trim().slice(0, 1800))
    } catch (e) {
      if (valid(i)) err(message(e))
    } finally {
      if (valid(i)) {
        setPhase('question')
        question.current?.focus()
      }
    }
  }
  function toggleMode() {
    const was = playing || phase === 'error'
    cancel()
    silentRef.current = !silentRef.current
    mute(silentRef.current)
    if (was) resume()
  }
  function overlay(x: Panel) {
    if (playing || writing || phase === 'grade') pause()
    setPanel(x)
  }
  function cite(ids: number[]) {
    if (playing || writing || phase === 'grade') pause()
    show(ids)
  }
  function submit() {
    if (!text.trim()) return
    unlock()
    void generate(s.quiz ? 'grade' : 'ask', text.trim())
  }
  useEffect(() => {
    alive.current = true
    if (!initial.ended && !initial.quiz) resume()
    const onFull = () => setFull(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange', onFull)
    return () => {
      alive.current = false
      cancel()
      document.removeEventListener('fullscreenchange', onFull)
      if (document.fullscreenElement) void document.exitFullscreen()
    }
  }, [])
  useEffect(() => {
    if (model.current !== status.connection) {
      model.current = status.connection
      pause()
    }
  }, [status.connection])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (
        document.querySelector('dialog[open]') ||
        s.quiz ||
        s.ended ||
        (e.target instanceof HTMLElement &&
          ['INPUT', 'TEXTAREA', 'BUTTON', 'SELECT'].includes(e.target.tagName))
      )
        return
      if (e.code === 'Space') {
        e.preventDefault()
        if (!e.repeat) {
          if (playing) interrupt()
          else if (phase === 'pause') resume()
        }
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  async function gap(index: number) {
    pause()
    try {
      await pending.current
      await save('send', { index })
    } catch (e) {
      err(message(e))
    }
  }
  const leave = () => {
    cancel()
    back()
  }
  const currentRef = (ids: number[]) =>
    ids.length > 0 ? (
      <button className="link cite" onClick={() => cite(ids)}>
        <FileText />
        Источник {ids.map((x) => '№' + x).join(', ')}
      </button>
    ) : null
  const fullControl = () => {
    if (document.fullscreenElement) void document.exitFullscreen()
    else
      void document.documentElement
        .requestFullscreen()
        .catch(() => err('Полноэкранный режим недоступен.'))
  }
  const buttons = (
    <div className="actions">
      {!s.ended && (
        <button onClick={() => generate('quiz')}>
          <Exam />
          {graded ? 'Ещё задание' : 'Проверить себя'}
        </button>
      )}
      {!s.ended && (
        <button className="primary" onClick={() => move('end')}>
          Завершить занятие
        </button>
      )}
    </div>
  )
  return (
    <div className={'studio phase-' + phase} data-phase={phase}>
      <header className="airHeader">
        <button className="icon" aria-label="В библиотеку" onClick={leave}>
          <ArrowLeft />
        </button>
        <div className="grow">
          <small>
            {s.preview ? 'Предпросмотр' : `Версия ${s.version}`} · {s.course.plan.title}
          </small>
          <strong>{s.ended ? 'Итоги занятия' : here?.title || 'Проверка понимания'}</strong>
        </div>
        <button
          className="plain model"
          aria-label="Настройки AI"
          title="Настройки AI"
          onClick={() => {
            pause()
            settings()
          }}
        >
          <GearSix />
          <span>
            {status.provider === 'chatgpt' ? 'ChatGPT · ' : ''}
            {status.model || 'Подключить AI'}
          </span>
        </button>
        {!s.ended && (
          <button className="plain" aria-label="Завершить" onClick={() => overlay('leave')}>
            <Flag />
            <span>Завершить</span>
          </button>
        )}
        {document.fullscreenEnabled && (
          <button
            className="icon"
            aria-label={full ? 'Выйти из полноэкранного режима' : 'На весь экран'}
            onClick={fullControl}
          >
            {full ? <ArrowsIn /> : <ArrowsOut />}
          </button>
        )}
      </header>
      {!s.ended ? (
        <>
          <div className="airBody">
            <div className="airStatus" role="status">
              {['generate', 'prepare', 'decode', 'permit', 'grade'].includes(phase) ? (
                <Wait>
                  {phase === 'generate' && loadingQuestion ? 'AI обрабатывает вопрос' : captions[phase]}
                </Wait>
              ) : (
                <>
                  <i />
                  {captions[phase]}
                </>
              )}
            </div>
            <Scene phase={phase} line={line} setup={setup} level={level} />
            <div className="caption">
              <ErrorBox text={error} retry={phase === 'error' ? () => retry.current() : undefined} />
              {phase === 'error' ? (
                <div className="actions">
                  <button onClick={settings}>Настройки AI</button>
                  {!silent && s.scene && <button onClick={toggleMode}>Продолжить текстом</button>}
                  {s.quiz && (
                    <button
                      onClick={() => {
                        err('')
                        setPhase('test')
                      }}
                    >
                      К заданию
                    </button>
                  )}
                </div>
              ) : phase === 'complete' ? (
                <>
                  <h2>Конец программы</h2>
                  <p>
                    Прослушано тем: {s.queue.filter((t) => s.done.includes(t.key)).length} из{' '}
                    {s.queue.length}. Проверьте себя на новой ситуации.
                  </p>
                  {buttons}
                </>
              ) : phase === 'feedback' && graded ? (
                <>
                  <h2>{graded.result}</h2>
                  <p>{graded.feedback}</p>
                  <p>{graded.recommendation}</p>
                  <Quote text={graded.quote} />
                  {currentRef(graded.refs)}
                  {buttons}
                  {here && (
                    <button className="link" onClick={resume}>
                      Продолжить занятие
                    </button>
                  )}
                </>
              ) : s.quiz && phase !== 'grade' ? (
                <>
                  <h2>{s.quiz.question}</h2>
                  {currentRef(s.quiz.refs)}
                </>
              ) : writing ? (
                <>
                  <h2>
                    {phase === 'mic' ? 'Говорите, мы слушаем' : 'Уточните или измените ход занятия'}
                  </h2>
                  <p>
                    {phase === 'decode'
                      ? 'После распознавания проверьте текст.'
                      : 'Ведущие остановились. Ответ появится после отправки вопроса.'}
                  </p>
                </>
              ) : phase === 'generate' || phase === 'grade' ? (
                <>
                  <h2>
                    {loadingQuestion
                      ? text || 'Обрабатываем вопрос'
                      : phase === 'grade'
                        ? 'Сверяем ответ с материалами'
                        : here?.title}
                  </h2>
                  <p>
                    {status.model} ·{' '}
                    {status.provider === 'local'
                      ? 'Модель работает на этом Mac'
                      : 'Запрос отправлен в OpenAI'}
                  </p>
                </>
              ) : line && s.scene ? (
                <>
                  <div className={'speaker name' + line.who}>
                    {setup.names[line.who]} <span>· {basis[s.scene.basis]}</span>
                  </div>
                  <p className="speechText" aria-live="polite">
                    {line.text}
                  </p>
                  <div className="attribution">
                    {currentRef(s.scene.refs)}
                    {s.scene.op === 'ask' && s.scene.basis === 'gap' && s.gaps.length > 0 && (
                      <button
                        className="link"
                        disabled={s.gaps.at(-1)?.sent}
                        onClick={() => gap(s.gaps.length - 1)}
                      >
                        {s.gaps.at(-1)?.sent ? 'Отправлено автору' : 'Передать вопрос автору'}
                      </button>
                    )}
                    {s.scene.op === 'ask' && s.scene.route !== 'stay' && lastChange && (
                      <button className="link branch" onClick={() => overlay('program')}>
                        Изменение: {lastChange.title} <ArrowRight />
                      </button>
                    )}
                  </div>
                </>
              ) : (
                <h2>{here?.title || 'Занятие на паузе'}</h2>
              )}
            </div>
          </div>
          <div className="controls">
            {writing || (s.quiz && phase !== 'grade' && phase !== 'error') ? (
              <div className="composer">
                <button
                  className="icon"
                  aria-label="Отмена"
                  onClick={() => {
                    setText('')
                    if (s.quiz) void move('skipQuiz')
                    else resume()
                  }}
                >
                  <X />
                </button>
                <textarea
                  ref={question}
                  aria-label={s.quiz ? 'Ваш ответ' : 'Ваш вопрос'}
                  rows={2}
                  placeholder={
                    s.quiz ? 'Как бы вы поступили?' : 'Например: разберите мой случай подробнее…'
                  }
                  maxLength={1800}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  onKeyDown={(e) => {
                    if (
                      e.key === 'Enter' &&
                      !e.shiftKey &&
                      text.trim() &&
                      ['test', 'question'].includes(phase)
                    ) {
                      e.preventDefault()
                      submit()
                    }
                  }}
                />
                {!s.quiz && status.stt && (
                  <button
                    className={'icon ' + (phase === 'mic' ? 'red' : '')}
                    aria-label={phase === 'mic' ? 'Остановить запись' : 'Записать вопрос'}
                    onClick={phase === 'mic' ? finishMic : startMic}
                    disabled={phase === 'decode' || phase === 'permit'}
                  >
                    {phase === 'mic' ? <Stop weight="fill" /> : <Microphone />}
                  </button>
                )}
                <button
                  className="primary"
                  aria-label={s.quiz ? 'Проверить ответ' : 'Отправить вопрос'}
                  disabled={!text.trim() || !['test', 'question'].includes(phase)}
                  onClick={submit}
                >
                  <ArrowUp />
                  {s.quiz ? 'Ответить' : 'Отправить'}
                </button>
              </div>
            ) : (
              <div className="transport">
                <div className="actions volume">
                  {status.tts && (
                    <>
                      <button
                        className="icon"
                        aria-label="Звук"
                        title="Звук"
                        onClick={() => {
                          audio.current.setVolume(vol ? 0 : 0.8)
                          volume(vol ? 0 : 0.8)
                        }}
                      >
                        {vol ? <SpeakerHigh /> : <SpeakerSlash />}
                      </button>
                      <input
                        type="range"
                        min={0}
                        max={1}
                        step={0.02}
                        aria-label="Громкость"
                        value={vol}
                        onChange={(e) => {
                          volume(+e.target.value)
                          audio.current.setVolume(+e.target.value)
                        }}
                      />
                      <button className="plain" onClick={toggleMode} disabled={phase === 'grade'}>
                        {silent ? (
                          <>
                            <SpeakerHigh />
                            Голос
                          </>
                        ) : (
                          <>
                            <TextT />
                            Текст
                          </>
                        )}
                      </button>
                    </>
                  )}
                </div>
                <div className="actions mainBtns">
                  {phase === 'read' ? (
                    <button className="whitePlay" onClick={() => heard(epoch.current)}>
                      <CaretRight />
                      Дальше
                    </button>
                  ) : (
                    !['complete', 'feedback'].includes(phase) && (
                      <button
                        aria-label={playing || phase === 'grade' ? 'Пауза' : 'Продолжить'}
                        className="whitePlay"
                        onClick={playing || phase === 'grade' ? pause : resume}
                      >
                        {playing || phase === 'grade' ? (
                          <Pause weight="fill" />
                        ) : (
                          <Play weight="fill" />
                        )}
                      </button>
                    )
                  )}
                  <button className="ask" onClick={interrupt} disabled={!!s.quiz}>
                    <HandPalm />
                    Задать вопрос
                  </button>
                  {status.stt && (
                    <button
                      className="icon mic"
                      title="Записать вопрос"
                      aria-label="Записать вопрос"
                      disabled={!!s.quiz}
                      onClick={startMic}
                    >
                      <Microphone />
                    </button>
                  )}
                </div>
                <div className="actions next">
                  {here && (
                    <button
                      className="plain"
                      disabled={!!s.quiz}
                      onClick={() => move('jump', s.pos + 1)}
                    >
                      <SkipForward />
                      Пропустить
                    </button>
                  )}
                </div>
              </div>
            )}
            <div className="airTabs">
              <button onClick={() => overlay('program')}>
                <ListNumbers />
                Программа · {Math.min(s.pos + 1, s.queue.length)}/{s.queue.length}
                {personal && <i />}
              </button>
              <button onClick={() => overlay('log')}>
                <ChatText />
                Текст эфира
              </button>
              <button onClick={() => cite([])}>
                <BookOpen />
                Источники
              </button>
              <button disabled={!!s.quiz || phase === 'grade'} onClick={() => generate('quiz')}>
                <Exam />
                Проверка
              </button>
            </div>
          </div>
        </>
      ) : (
        <main className="report">
          <ErrorBox text={error} />
          <h1>Итоги занятия</h1>
          <p>{s.course.plan.title}</p>
          <h3>Изученные темы</h3>
          {s.queue
            .filter((t) => s.done.includes(t.key))
            .map((t) => (
              <p key={t.key}>
                <Check />
                {t.title}
              </p>
            ))}
          {!s.queue.some((t) => s.done.includes(t.key)) && <p>Пока нет полностью прослушанных тем.</p>}
          <h3>Вопросы слушателя</h3>
          {s.log
            .filter((l) => l.who === 2)
            .map((l, i) => (
              <p key={i}>{l.text}</p>
            ))}
          {!s.log.some((l) => l.who === 2) && <p>Вопросов не было.</p>}
          {s.gaps.map((g, i) => (
            <button key={i} disabled={g.sent} onClick={() => gap(i)}>
              {g.sent ? 'Отправлено' : 'Передать автору'}: {g.text}
            </button>
          ))}
          <h3>Проверка понимания</h3>
          {s.results.length ? (
            s.results.map((r, i) => (
              <section key={i}>
                <strong>{r.question}</strong>
                <p>Ваш ответ: {r.answer}</p>
                <b>{r.result}</b>
                <p>{r.feedback}</p>
                <p>{r.recommendation}</p>
                <Quote text={r.quote} />
                {currentRef(r.refs)}
              </section>
            ))
          ) : (
            <p>Заданий с ответом не было. Оценки нет.</p>
          )}
          <div className="actions">
            <button onClick={() => exportNotes(s)}>
              <DownloadSimple />
              Конспект
            </button>
            <button className="primary" onClick={leave}>
              В библиотеку
            </button>
          </div>
        </main>
      )}
      {panel === 'program' && (
        <Modal title="Программа занятия" close={() => setPanel('')}>
          <p>Изменения видны только вам. Переход к теме начнёт её заново.</p>
          {lastChange && (
            <div className="warning">
              <strong>{lastChange.title}</strong>
              <p>{lastChange.why}</p>
              {personal && (
                <button onClick={() => move('return')}>
                  <ArrowCounterClockwise />К основной программе
                </button>
              )}
            </div>
          )}
          {s.queue.map((t, i) => (
            <button
              key={t.key}
              className={'programRow ' + (i === s.pos ? 'current' : '')}
              onClick={() => move('jump', i)}
            >
              <span>{s.done.includes(t.key) ? <Check /> : i + 1}</span>
              <div className="grow">
                {t.title}
                <small>
                  {t.key < 0 ? 'Личный разбор · ' : ''}
                  {i === s.pos ? 'Сейчас · ' : ''}
                  {t.minutes} мин
                </small>
              </div>
              <Play />
            </button>
          ))}
        </Modal>
      )}
      {panel === 'log' && (
        <Modal title="Текст эфира" close={() => setPanel('')}>
          {[
            ...s.log,
            ...(s.scene
              ? s.scene.lines.slice(0, s.line + 1).map((l) => ({ ...l, refs: s.scene!.refs }))
              : []),
          ].map((l, i) => (
            <article key={i}>
              <strong>
                {setup.names[l.who] || 'Вы'}
                {l.interrupted ? ' · прервано' : ''}
              </strong>
              <p>{l.text}</p>
              {currentRef(l.refs || [])}
            </article>
          ))}
          {!s.log.length && !s.scene && <p>Здесь появятся реплики ведущих и ваши вопросы.</p>}
          <button onClick={() => exportNotes(s)}>
            <DownloadSimple />
            Скачать конспект
          </button>
        </Modal>
      )}
      {panel === 'leave' && (
        <Modal title="Завершить занятие?" close={() => setPanel('')}>
          <p>
            После завершения останется отчёт. Чтобы продолжить позже с этого места, просто вернитесь в
            библиотеку.
          </p>
          <div className="actions">
            <button onClick={leave}>Сохранить и выйти</button>
            <button className="primary" onClick={() => move('end')}>
              Завершить и подвести итог
            </button>
          </div>
        </Modal>
      )}
      {refs && (
        <SourceView
          docs={s.course.docs}
          quote={refs.length && refs === s.scene?.refs ? s.scene.quote : undefined}
          ids={refs}
          close={() => show(undefined)}
        />
      )}
    </div>
  )
}
