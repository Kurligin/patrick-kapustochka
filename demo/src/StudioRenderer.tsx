import { useEffect, useMemo, useRef } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  ChevronRight,
  GitBranch,
  Mic,
  Play,
  RotateCcw,
  Square,
  X,
} from 'lucide-react'
import { hosts, type Host, type Studio } from './model'
import { lightSculptures, type Scene, type VisualAssetProvider } from './director'
import type { SessionController } from './session'
import { Signal } from './Signal'

export type Panel = 'route' | 'source' | 'notes' | 'recap'
export type Props = { s: Studio; c: SessionController; scene: Scene; open: (panel: Panel) => void }

function Meter() {
  return (
    <span aria-hidden className="meter">
      {[0, 1, 2, 3, 4].map((i) => (
        <i key={i} />
      ))}
    </span>
  )
}

function VirtualHost({
  host,
  scene,
  assets,
}: {
  host: Host
  scene: Scene
  assets: VisualAssetProvider
}) {
  const on = scene.speaker === host
  const frames = useMemo(() => assets.turn(host), [host, assets])
  const image = useRef<HTMLImageElement>(null),
    index = useRef(0)
  useEffect(() => {
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    const cache = frames.map((url) => {
      const img = new Image()
      if (!reduced || url === frames.at(-1)) img.src = url
      return img
    })
    return () => {
      cache.length = 0
    }
  }, [frames])
  useEffect(() => {
    const target = scene.facing === 'you' ? frames.length - 1 : 0
    const node = image.current!
    if (target === index.current) return
    const start = index.current
    let frame = 0
    const t = performance.now(),
      duration = matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 0
        : 44 * Math.abs(start - target)
    function move(now: number) {
      const p = duration ? Math.min(1, Math.max(0, (now - t) / duration)) : 1
      const next = Math.round(start + (target - start) * p * p * (3 - 2 * p))
      if (index.current !== next) {
        index.current = next
        node.src = frames[next]
      }
      if (p < 1) frame = requestAnimationFrame(move)
    }
    move(t)
    return () => cancelAnimationFrame(frame)
  }, [scene.facing, frames])
  return (
    <div className={`host ${host} ${on ? 'on' : ''} ${!on && scene.speaker ? 'other' : ''}`}>
      <div className="sculpture">
        <img className="portrait" draggable={false} ref={image} src={frames[0]} alt="" />
      </div>
      <div className="name">
        <strong>
          <Meter />
          {hosts[host].name}
        </strong>
        <span>{hosts[host].role}</span>
      </div>
    </div>
  )
}

function Standby({ c }: Props) {
  return (
    <button className="play-start" onClick={c.toggle} aria-label="Начать эфир">
      <span className="disc">
        <Play size={32} strokeWidth={1.6} fill="currentColor" />
      </span>
      <span className="start-label">Начать эфир</span>
    </button>
  )
}

function Rule({ s, scene, open }: Props) {
  const { source } = scene.clip
  if (!source) return null
  return (
    <button className="rule" onClick={() => open('source')}>
      <span>
        <BookOpen size={16} /> Справка Маркета <ChevronRight size={14} />
      </span>
      <span>
        {s.show.source.quotes[source].replace(
          'Дату можно изменить только для курьерской доставки. ',
          '',
        )}
      </span>
    </button>
  )
}

function Question({ s, c, open, scene }: Props) {
  const { state, show } = s
  const [title, options] = show.prompts[state.ask]
  if (state.ask === 'done')
    return (
      <div className="finish">
        <span className="cue">
          <Check size={17} /> Задача решена
        </span>
        <h2>Сначала услуга, потом дата</h2>
        <button className="answer primary" onClick={() => open('recap')}>
          Мой итог <ArrowRight size={17} />
        </button>
        <button className="link" onClick={c.reset}>
          <RotateCcw size={15} /> Ещё раз
        </button>
      </div>
    )
  const what = state.pending || state.branch
  return (
    <div className="quiz">
      <div className="cue">
        {what ? (
          <>
            <GitBranch size={16} /> {show.facts[what]}
          </>
        ) : state.ask === 'clarify' ? (
          'Уточните условие'
        ) : state.ask.endsWith('Why') ? (
          'Объясните Максу'
        ) : (
          'Новый заказ'
        )}
      </div>
      <h2>{title}</h2>
      <div className="answers">
        {options.map(([key, label]) => (
          <button key={key} className="answer" onClick={() => c.send(label)}>
            {label}
            <ChevronRight size={15} />
          </button>
        ))}
      </div>
      {scene.live && <span className={`visually-hidden ${scene.clip.host}`}>{scene.clip.text}</span>}
    </div>
  )
}

function Listening({ s, c, scene }: Props) {
  const prompt = scene.answering ? s.show.prompts[s.state.ask] : null
  const thinking = s.status === 'thinking',
    record = s.status === 'recording',
    waiting = s.status === 'transcribing'
  return (
    <div className="listening">
      <div className="cue">
        {thinking
          ? 'Разбираем вопрос'
          : record
            ? 'Микрофон включён'
            : waiting
              ? 'Whisper · на устройстве'
              : prompt
                ? 'Ваш ответ'
                : 'Слово вам'}
      </div>
      <h2>
        {thinking
          ? s.text
          : prompt
            ? prompt[0]
            : waiting
              ? 'Распознаём речь…'
              : record
                ? 'Слушаем вас'
                : 'Что хотите изменить?'}
      </h2>
      {record ? (
        <button className="answer primary" onClick={() => c.record()}>
          <Square size={15} fill="currentColor" /> Закончить запись
        </button>
      ) : !thinking && !waiting ? (
        <div className="answers">
          {(prompt
            ? prompt[1].map(([, label]) => label)
            : ['А если доставка быстрая?', 'Объясните проще', 'А если кнопки нет?']
          ).map((q) => (
            <button key={q} className="answer" onClick={() => c.send(q)}>
              {q}
              <ArrowRight size={15} />
            </button>
          ))}
        </div>
      ) : (
        <span className="pulse-line" />
      )}
      <button onClick={c.cancel} className="link">
        <X size={15} />
        {thinking || waiting ? 'Отменить' : 'Вернуться в эфир'}
      </button>
    </div>
  )
}

function Caption(p: Props) {
  const { scene, s } = p
  const { clip } = scene
  const key = s.state.lines[s.line]
  return (
    <div className={`speech ${clip.host}`}>
      <span className="cue">
        <Meter /> {hosts[clip.host].name}
        {s.status === 'paused' ? ' · Пауза' : ''}
      </span>
      <h2>{clip.text}</h2>
      {scene.insert ? (
        <Rule {...p} />
      ) : key === 'retract' ? (
        <div className="delta">
          <s>Ищем кнопку</s>
          <ArrowRight size={16} /> Проверяем услугу
        </div>
      ) : clip.source ? (
        <button className="link" onClick={() => p.open('source')}>
          <BookOpen size={15} /> Открыть правило
        </button>
      ) : null}
    </div>
  )
}

export function StudioRenderer(p: Props & { assets?: VisualAssetProvider }) {
  const { scene, s, c, assets = lightSculptures } = p
  const last = s.state.history.at(-1),
    quote = last && !scene.awaiting && !scene.ready && s.line === 0
  const name = scene.awaiting ? 'input' : `${s.rev}-${s.line}-${scene.shot}`
  return (
    <>
      <div className={`episode ${quote ? 'quoted' : ''}`} key={quote ? last : 'episode'}>
        <div className="eyebrow">
          {quote ? (
            'Ваша реплика'
          ) : (
            <>
              Выпуск 01 <i /> Служба поддержки
            </>
          )}
        </div>
        <h1>{quote ? `«${last}»` : 'Можно на день позже?'}</h1>
      </div>
      <main className="stage" data-shot={scene.shot} data-speaker={scene.speaker}>
        <Signal scene={scene} controller={c} />
        <VirtualHost host="lera" scene={scene} assets={assets} />
        <VirtualHost host="max" scene={scene} assets={assets} />
        <div className="program" aria-live="polite" aria-atomic="true" key={name}>
          {scene.ready ? (
            <Standby {...p} />
          ) : scene.awaiting ? (
            <Listening {...p} />
          ) : scene.choice ? (
            <Question {...p} />
          ) : (
            <Caption {...p} />
          )}
        </div>
        {scene.ready && (
          <div className="invitation">
            <Mic size={16} /> Перебивайте ведущих в любой момент
          </div>
        )}
      </main>
    </>
  )
}
