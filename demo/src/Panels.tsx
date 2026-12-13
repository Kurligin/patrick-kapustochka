import { useEffect, useRef } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  ChevronRight,
  ExternalLink,
  GitBranch,
  ListMusic,
  RotateCcw,
  X,
} from 'lucide-react'
import { hosts, type Quote } from './model'
import type { Panel, Props } from './StudioRenderer'

export function Timeline({ s, scene, open }: Props) {
  const { state } = s
  const steps = ['Заказ', scene.detour || 'Разбор', scene.route, 'Итог']
  return (
    <button className="timeline" aria-label="Показать маршрут выпуска" onClick={() => open('route')}>
      {steps.map((label, i) => (
        <span className={`stop ${scene.step === i ? 'current' : scene.step > i ? 'past' : ''}`} key={i}>
          <span className="station">{scene.step > i ? <Check strokeWidth={3} size={11} /> : null}</span>
          <span className="step-title">
            {i === 2 && state.route !== 'button' && <s>Где кнопка?</s>}
            {i === 1 && scene.detour && <GitBranch size={14} />}
            <span key={label}>{label}</span>
          </span>
        </span>
      ))}
    </button>
  )
}

function Route({ scene, s, c, open }: Props) {
  const { state, show } = s
  return (
    <>
      <div className="subhead">Заказ клиента</div>
      <h3>{show.facts[state.fact]}</h3>
      <p>Просьба: привезти на день позже.</p>
      {state.changes.map(([from, to], i) => (
        <p key={i} className="change">
          <s>{show.facts[from]}</s> <ArrowRight size={14} /> {show.facts[to]}
        </p>
      ))}
      {state.branch && (
        <p className="accent">
          Для сравнения: {show.facts[state.branch]}. В исходном заказе ничего не изменилось.
        </p>
      )}
      {state.pending && <p className="accent">Ждём подтверждения: {show.facts[state.pending]}.</p>}
      <div className="subhead">Маршрут</div>
      <ol className="track-list">
        <li>
          <b>Разобрать обращение</b>
          <p>Что можно пообещать клиенту?</p>
        </li>
        <li>
          <b>{scene.detour || 'Свериться со справкой'}</b>
          <p>
            {state.fact === 'regular'
              ? 'Проверить даты, не обещая конкретный день.'
              : 'Совет искать кнопку отозван. Это исключение из правила.'}
          </p>
        </li>
        <li>
          <b>
            {state.route !== 'button' && <s>Где кнопка?</s>} {scene.route}
          </b>
          <p>
            {state.route === 'missing'
              ? 'Как поступить, если в заказе нет кнопки?'
              : state.route === 'contrast'
                ? 'Сравнить название услуги и скорость курьера.'
                : 'Найти дату в заказе и проверить случай с другой услугой.'}
          </p>
        </li>
        <li>
          <b>Объяснить решение Максу</b>
          <p>
            {state.ask === 'done'
              ? 'Вы назвали действие и его причину.'
              : 'Задачу завершает ответ с причиной.'}
          </p>
        </li>
      </ol>
      <button className="row-button" onClick={() => open('notes')}>
        <ListMusic size={19} /> Реплики ведущих <ChevronRight size={16} />
      </button>
      {!!state.history.length && (
        <button className="row-button" onClick={() => open('recap')}>
          <BookOpen size={19} /> Моя памятка <ChevronRight size={16} />
        </button>
      )}
      <button
        className="link"
        onClick={() => {
          void c.reset()
          open('route')
        }}
      >
        <RotateCcw size={15} /> Сбросить выпуск
      </button>
    </>
  )
}

function Source({ s, scene }: Props) {
  const { source } = s.show
  const { ask, branch, fact, route } = s.state
  const focus =
    branch || (ask.startsWith('fast') ? 'fast' : ask.startsWith('regular') ? 'regular' : fact)
  const active =
    scene.clip.source ||
    (focus !== 'regular' ? 'exception' : route === 'missing' && !branch ? 'missing' : 'button')
  return (
    <>
      <div className="subhead">Справка Яндекс Маркета</div>
      <h3>{source.title}</h3>
      <p>Публичная инструкция для покупателя. Проверена {source.date}.</p>
      {(Object.keys(source.quotes) as Quote[]).map((k) => (
        <blockquote key={k} className={k === active ? 'highlight' : ''}>
          <strong>
            {
              {
                button: 'Перенос на более позднюю дату',
                exception: 'Исключения',
                missing: 'Если кнопки нет',
              }[k]
            }
          </strong>
          «{source.quotes[k]}»
        </blockquote>
      ))}
      <a className="answer primary" href={source.url} target="_blank" rel="noreferrer">
        Открыть справку <ExternalLink size={16} />
      </a>
      <p>
        Выпуск — независимый учебный пример. Это не внутренний регламент и не обещание конкретной даты.
      </p>
    </>
  )
}

function Recap({ s }: Props) {
  const { state, show } = s
  return (
    <>
      <div className="subhead">{state.ask === 'done' ? 'Практика пройдена' : 'Выпуск ещё идёт'}</div>
      <h3>Сначала проверьте тип услуги</h3>
      <p>
        Для обычной доставки проверьте доступные даты. Для «Быстрой доставки» и «Доставки по клику»
        перенос невозможен.
      </p>
      <h4>Ваш заказ</h4>
      <p>
        {show.facts[state.fact]}.{' '}
        {state.changes.length
          ? `Поправок в эфире: ${state.changes.length}.`
          : 'Исходное условие осталось в силе.'}
      </p>
      <h4>Что повторить</h4>
      {state.errors.length ? (
        Array.from(new Set(state.errors)).map((key) => <p key={key}>{show.clips[key].text}</p>)
      ) : (
        <p>
          {state.ask === 'done'
            ? 'В этой попытке обошлось без неверных ответов.'
            : 'Пока нет завершённой проверки.'}{' '}
          Заранее не гарантируйте конкретный день.
        </p>
      )}
      {!!state.history.length && (
        <>
          <h4>Ваши реплики</h4>
          {state.history.map((line, i) => (
            <p key={i}>«{line}»</p>
          ))}
        </>
      )}
    </>
  )
}

function Notes({ s }: Props) {
  return (
    <>
      <p>Здесь только реплики, дошедшие до конца.</p>
      {!s.heard.length && <h4>Послушайте первую реплику</h4>}
      {s.heard.map((key, i) => {
        const clip = s.show.clips[key],
          obsolete =
            (['button', 'dates', 'propose', 'missing'].includes(key) && s.state.fact !== 'regular') ||
            (['fast', 'click'].includes(key) && s.state.fact === 'regular')
        return (
          <div key={i} className={`note ${clip.host}`}>
            <b>
              {hosts[clip.host].name}
              {obsolete ? ' · Не для текущего заказа' : ''}
            </b>
            <p>{obsolete ? <s>{clip.text}</s> : clip.text}</p>
          </div>
        )
      })}
    </>
  )
}

const titles = { source: 'Источник', route: 'Маршрут', recap: 'Моя памятка', notes: 'Реплики' }
export function Drawer(p: Props & { panel: Panel; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = dialog.current!
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      className="drawer"
      ref={dialog}
      onCancel={p.close}
      aria-label={titles[p.panel]}
      onClick={(e) => {
        if (e.target === dialog.current) p.close()
      }}
    >
      <div className="drawer-body" key={p.panel}>
        <div className="drawer-head">
          <h2>{titles[p.panel]}</h2>
          <button className="icon" aria-label="Закрыть" onClick={p.close}>
            <X />
          </button>
        </div>
        {p.panel === 'route' ? (
          <Route {...p} />
        ) : p.panel === 'source' ? (
          <Source {...p} />
        ) : p.panel === 'notes' ? (
          <Notes {...p} />
        ) : (
          <Recap {...p} />
        )}
      </div>
    </dialog>
  )
}
