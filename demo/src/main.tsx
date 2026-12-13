import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUp,
  BookOpen,
  Check,
  ChevronDown,
  Expand,
  GitBranch,
  Maximize,
  MessageSquare,
  Mic,
  Minimize,
  Pause,
  Play,
  Radio,
  RotateCcw,
  SkipForward,
  Square,
  StepBack,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react'
import '@fontsource-variable/manrope'
import './studio.css'
import { SessionController } from './session'
import { direct } from './director'
import { typing, type Studio } from './model'
import { Drawer, Timeline } from './Panels'
import { StudioRenderer, type Props, type Panel } from './StudioRenderer'

const c = new SessionController()
function Icon({
  label,
  click,
  children,
  extra = '',
  disabled = false,
}: {
  label: string
  click: () => void
  children: ReactNode
  extra?: string
  disabled?: boolean
}) {
  return (
    <button
      type="button"
      title={label}
      aria-label={label}
      disabled={disabled}
      onClick={click}
      className={'icon ' + extra}
    >
      {children}
    </button>
  )
}
function Header({
  s,
  open,
  full,
  fullscreen,
  toggleMenu,
  menu,
}: Props & { full: boolean; fullscreen: () => void; toggleMenu: () => void; menu: boolean }) {
  const live = s.mode === 'live'
  return (
    <header>
      <div className="brand">
        <img src="/symbol.svg" alt="" />
        Резонанс
      </div>
      <nav aria-label="Эфир">
        <button
          className="selected"
          aria-current="page"
          onClick={() =>
            document.querySelector<HTMLElement>('.program button, .composer input')?.focus()
          }
        >
          <Radio /> <span>Студия</span>
        </button>
        <button onClick={() => open('route')} aria-label="Маршрут">
          <GitBranch /> <span>Маршрут</span>
        </button>
        <button onClick={() => open('source')} aria-label="Источник">
          <BookOpen /> <span>Источник</span>
        </button>
      </nav>
      <div className="utility">
        <button aria-expanded={menu} className={'mode ' + (live ? 'is-live' : '')} onClick={toggleMenu}>
          <i />
          {live ? 'Live' : 'Показ'} <ChevronDown size={15} />
        </button>
        <Icon label="Начать заново" click={c.reset}>
          <RotateCcw />
        </Icon>
        <Icon
          label={full ? 'Выйти из полного экрана' : 'На весь экран'}
          click={fullscreen}
          extra="expand"
        >
          {full ? <Minimize /> : document.fullscreenEnabled ? <Maximize /> : <Expand />}
        </Icon>
        {menu && (
          <>
            <button aria-label="Закрыть меню" className="scrim" onClick={toggleMenu} />
            <section className="modes">
              <p>Режим выпуска</p>
              <button
                onClick={() => {
                  c.mode('presentation')
                  toggleMenu()
                }}
              >
                <b>Показ {!live && <Check size={17} />}</b>Готовые реплики и развилки без интернета.
              </button>
              <button
                onClick={() => {
                  c.mode('live')
                  toggleMenu()
                }}
              >
                <b>Live {live && <Check size={17} />}</b>
                {s.show.provider === 'Сценарий'
                  ? 'Модель отключена. Работает сценарий.'
                  : `${s.show.provider}. Экспериментальный разбор нетипичных просьб.`}
              </button>
              <div className="diagnostic">
                {s.show.mic ? 'Голос · Whisper на устройстве' : 'Доступен только текст'}
                {s.metrics && (
                  <>
                    <br />
                    {s.metrics}
                  </>
                )}
                {s.show.provider.includes('ChatGPT') && (
                  <>
                    <br />
                    Используется план ChatGPT в Live.{' '}
                    <a href="https://chatgpt.com/settings/usage" target="_blank" rel="noreferrer">
                      Manage usage
                    </a>
                  </>
                )}
              </div>
            </section>
          </>
        )}
      </div>
    </header>
  )
}
function Deck({ s, scene }: Props) {
  const editor = typing(s.status),
    recording = s.status === 'recording',
    transcribing = s.status === 'transcribing'
  const busy = s.status === 'thinking',
    field = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (s.status === 'edit') field.current?.focus()
    else field.current?.blur()
  }, [s.status])
  const placeholder = recording
    ? 'Идёт запись…'
    : transcribing
      ? 'Распознаём речь…'
      : scene.choice || scene.answering
        ? 'Ответить своими словами…'
        : editor
          ? 'Введите вопрос или поправку…'
          : 'Перебить ведущих…'
  return (
    <section className="console" aria-label="Пульт эфира">
      <div className="deck">
        <div className="transport">
          <Icon label="Повторить реплику" click={c.repeat} disabled={editor || busy} extra="previous">
            <StepBack fill="currentColor" />
          </Icon>
          <Icon
            label={
              scene.live
                ? 'Пауза'
                : editor || busy
                  ? 'Отменить ввод'
                  : s.status === 'waiting'
                    ? 'Повторить вопрос'
                    : 'Воспроизвести'
            }
            click={c.toggle}
            extra="play-small"
          >
            {scene.live ? (
              <Pause fill="currentColor" />
            ) : editor || busy ? (
              <X />
            ) : (
              <Play fill="currentColor" />
            )}
          </Icon>
          <Icon
            label="Следующая реплика"
            click={c.next}
            disabled={editor || busy || s.status === 'waiting'}
          >
            <SkipForward fill="currentColor" />
          </Icon>
          <Icon label={s.muted ? 'Включить звук' : 'Выключить звук'} click={c.mute}>
            <>{s.muted ? <VolumeX /> : <Volume2 />}</>
          </Icon>
          <Icon label="Скорость речи" click={c.rate} extra="speed">
            {s.speed}×
          </Icon>
        </div>
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault()
            void c.send()
          }}
        >
          <label className="input-box">
            <MessageSquare size={19} aria-hidden />
            <input
              ref={field}
              maxLength={400}
              aria-label="Ваш вопрос или ответ"
              autoComplete="off"
              onFocus={c.edit}
              onClick={c.edit}
              onChange={(e) => c.text(e.target.value)}
              placeholder={busy ? 'Разбираем вопрос…' : placeholder}
              readOnly={recording || transcribing}
              value={recording || transcribing ? '' : s.text}
            />
            {s.text && !busy && !recording && !transcribing ? (
              <button aria-label="Отправить" className="submit">
                <ArrowUp size={19} />
              </button>
            ) : editor || busy ? (
              <Icon label="Закрыть ввод" click={c.cancel}>
                <X size={17} />
              </Icon>
            ) : (
              <kbd>↵</kbd>
            )}
          </label>
          <button
            className={'speak ' + (recording ? 'hot' : '')}
            type="button"
            disabled={transcribing}
            aria-label={recording ? 'Остановить запись' : 'Спросить голосом'}
            onClick={() => void c.record()}
          >
            {recording ? <Square size={17} fill="currentColor" /> : <Mic size={20} />}
            <span>{recording ? 'Остановить' : 'Спросить голосом'}</span>
          </button>
        </form>
      </div>
      <div className="message" role="status">
        {s.error ||
          (!editor && !busy && s.mode === 'live' && (s.metrics || s.show.provider)) ||
          (!busy && !editor && s.status !== 'ready' && !scene.choice && s.rev === 0 && (
            <button onClick={() => c.send('А если доставка быстрая?')}>
              Попробуйте спросить: <span>«А если доставка быстрая?»</span>
            </button>
          ))}
      </div>
    </section>
  )
}
function App({ s }: { s: Studio }) {
  const [panel, setPanel] = useState<Panel | null>(null),
    [menu, setMenu] = useState(false),
    [full, setFull] = useState(false)
  const scene = direct(s)
  const fullscreen = () => {
    if (!document.fullscreenEnabled) {
      setFull(!full)
      return
    }
    if (document.fullscreenElement) void document.exitFullscreen()
    else void document.documentElement.requestFullscreen().catch(() => setFull(true))
  }
  const open = (p: Panel) => {
    if (s.status === 'recording' || s.status === 'transcribing' || s.status === 'thinking') c.edit()
    c.pause()
    setPanel(panel === p ? null : p)
    setMenu(false)
  }
  useEffect(() => {
    const f = () => setFull(Boolean(document.fullscreenElement))
    document.addEventListener('fullscreenchange', f)
    const hide = () => {
      if (document.hidden) {
        c.pause()
        if (c.get()?.status === 'recording') c.edit()
      }
    }
    document.addEventListener('visibilitychange', hide)
    return () => {
      document.removeEventListener('fullscreenchange', f)
      document.removeEventListener('visibilitychange', hide)
    }
  }, [])
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.metaKey || e.altKey || e.ctrlKey || panel || e.repeat) return
      if (menu) {
        if (e.key === 'Escape') setMenu(false)
        return
      }
      if (e.key === 'Escape') {
        if (typing(s.status) || s.status === 'thinking') c.cancel()
        else if (full && !document.fullscreenElement) setFull(false)
        return
      }
      if (e.target instanceof HTMLInputElement) return
      if (e.code === 'Space') {
        e.preventDefault()
        c.toggle()
      }
      if (e.code === 'Enter' && !(e.target instanceof HTMLButtonElement)) {
        e.preventDefault()
        c.edit()
      }
      if (e.code === 'ArrowRight') c.next()
      if (e.code === 'KeyF') fullscreen()
      if (e.code === 'KeyM') void c.record()
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  const props = { s, c, scene, open }
  return (
    <div
      className={`studio ${full ? 'fullscreen' : ''}`}
      data-status={s.status}
      data-ask={s.state.ask}
      data-route={s.state.route}
    >
      <Header
        {...props}
        full={full}
        fullscreen={fullscreen}
        menu={menu}
        toggleMenu={() => setMenu(!menu)}
      />
      <StudioRenderer {...props} />
      <footer>
        <Timeline {...props} />
        <Deck {...props} />
      </footer>
      {panel && <Drawer {...props} panel={panel} close={() => setPanel(null)} />}
    </div>
  )
}
function Root() {
  const data = useSyncExternalStore(c.subscribe, () => c.get() ?? c.error)
  if (typeof data === 'string')
    return (
      <div className="loading">
        <img src="/symbol.svg" alt="" />
        {data || 'Подключаем студию…'}
        {data && (
          <button className="answer" onClick={() => location.reload()}>
            Повторить
          </button>
        )}
      </div>
    )
  return <App s={data} />
}
createRoot(document.getElementById('root')!).render(<Root />)
void c.init()
