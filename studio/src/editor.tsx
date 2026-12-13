import { useEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  ArrowLeft,
  ArrowUp,
  ArrowDown,
  UploadSimple,
  TextT,
  Plus,
  TrashSimple,
  FileText,
  Check,
  FloppyDisk,
  MagicWand,
  Play,
  ArrowCounterClockwise,
  SpeakerHigh,
  X,
  WarningCircle,
  Books,
} from '@phosphor-icons/react'
import {
  api,
  message,
  Doc,
  Setup,
  Draft,
  Course,
  Common,
  Session,
  Issue,
  Plan,
  Analysis,
  Topic,
} from './types'
import { ErrorBox, Modal, Wait, SourceView } from './shared'
import { AudioDirector, unlock } from './media'
const roles = [
  ['Эксперт', 'Практик'],
  ['Преподаватель', 'Новичок'],
  ['Аналитик', 'Скептик'],
  ['Руководитель', 'Сотрудник'],
]
const defaultSetup: Setup = {
  title: '',
  team: '',
  audience: '',
  level: 'На выбор AI',
  goal: '',
  minutes: 5,
  style: 'Разговорный',
  depth: 'На выбор AI',
  wishes: '',
  names: ['Мира', 'Лев'],
  roles: roles[0],
  voices: ['kseniya', 'aidar'],
}
const sample =
  'Правила выдачи книг в читальном зале.\nКнигу с синей меткой можно взять домой на пять дней. Для продления нужно позвонить библиотекарю до закрытия зала на пятый день. Книги с серой меткой читают только в зале. Все книги возвращают на стойку администратора.'
function total(plan: Plan) {
  return plan.topics.reduce((n, t) => n + t.minutes, 0)
}
type ViewDocs = { docs: Doc[]; ids?: number[] }
export function Editor({
  course,
  back,
  settings,
  status,
  refresh,
  notify,
  enter,
}: Common & { course?: Course; enter: (s: Session) => void }) {
  const [row, setRow] = useState(course),
    [data, setData] = useState<Draft>(
      course?.draft || { docs: [], plan: null, settings: defaultSetup, analysis: null },
    )
  const { docs, plan, settings: conf, analysis } = data
  const [step, go] = useState(plan ? 3 : 0),
    [viewer, view] = useState<ViewDocs>(),
    [dirty, setDirty] = useState(false),
    [busy, setBusy] = useState(''),
    [error, err] = useState(''),
    [working, fileWork] = useState<string[]>([]),
    [failures, fail] = useState<{ file: File; text: string }[]>([]),
    [drag, setDrag] = useState(false)
  const [pasting, paste] = useState(false),
    [name, setName] = useState(''),
    [text, setText] = useState(''),
    [showInbox, inbox] = useState(false)
  const [command, setCommand] = useState(''),
    [focus, setFocus] = useState(-1),
    [before, remember] = useState<Plan>(),
    [review, compare] = useState<Plan>(),
    [coverage, showCoverage] = useState(''),
    [confirm, ask] = useState('')
  const picker = useRef<HTMLInputElement>(null),
    abort = useRef<AbortController | null>(null),
    speaker = useRef(new AudioDirector()),
    retry = useRef<(() => void) | undefined>(undefined)
  const locked = !!busy || !!working.length
  function patch(p: Partial<Draft>) {
    retry.current = undefined
    err('')
    setData((d) => ({ ...d, ...p }))
    setDirty(true)
  }
  function config(p: Partial<Setup>) {
    patch({ settings: { ...conf, ...p } })
  }
  function change(p: Partial<Plan>) {
    patch({ plan: { ...plan!, ...p } })
  }
  function update(i: number, p: Partial<Topic>) {
    change({ topics: plan!.topics.map((t, j) => (i === j ? { ...t, ...p } : t)) })
  }
  function switchStep(n: number) {
    if (locked) return
    speaker.current.stop()
    retry.current = undefined
    go(n)
    err('')
    window.scrollTo(0, 0)
  }
  useEffect(() => {
    const leave = (e: BeforeUnloadEvent) => {
      if (dirty) {
        e.preventDefault()
        e.returnValue = true
      }
    }
    window.addEventListener('beforeunload', leave)
    return () => window.removeEventListener('beforeunload', leave)
  }, [dirty])
  useEffect(
    () => () => {
      abort.current?.abort()
      speaker.current.stop()
    },
    [],
  )
  useEffect(() => {
    if (error) document.querySelector('[role=alert]')?.scrollIntoView({ block: 'center' })
  }, [error])
  async function files(items: File[]) {
    if (locked) return
    err('')
    if (items.length + docs.length > 20) {
      err('Можно добавить не более 20 файлов.')
      return
    }
    fileWork(items.map((f) => f.name))
    let id = Math.max(0, ...docs.flatMap((d) => d.parts.map((p) => p.id)))
    for (const f of items) {
      const body = new FormData()
      body.append('file', f)
      try {
        const source = await api<Doc>('extract', body)
        source.parts.forEach((p) => (p.id = ++id))
        setData((prev) => ({ ...prev, docs: [...prev.docs, source], analysis: null }))
        setDirty(true)
        showCoverage('')
      } catch (e) {
        fail((prev) => [...prev, { file: f, text: message(e) }])
      } finally {
        fileWork((a) => a.slice(1))
      }
    }
  }
  function insert(text: string, name: string) {
    void files([new File([text], (name.trim() || 'Заметка') + '.txt')])
    paste(false)
    setText('')
    setName('')
  }
  function remove(i: number) {
    const gone = new Set(docs[i].parts.map((p) => p.id))
    const referenced =
      plan && [...plan.topics, ...plan.issues].some((t) => t.refs.some((r) => gone.has(r)))
    if (
      referenced &&
      !window.confirm('На этот источник ссылается программа. Удалить вместе с ней из черновика?')
    )
      return
    patch({
      docs: docs.filter((_, idx) => idx !== i),
      analysis: null,
      ...(referenced ? { plan: null } : {}),
    })
    showCoverage('')
    remember(undefined)
  }
  async function design(op: 'generate' | 'rewrite' | 'analyze') {
    if (!status.configured) {
      settings()
      return
    }
    if (
      op === 'generate' &&
      plan &&
      !window.confirm('Получить новую программу? Можно будет сравнить её с текущей.')
    )
      return
    speaker.current.stop()
    const ctrl = (abort.current = new AbortController())
    err('')
    retry.current = () => void design(op)
    setBusy(
      op === 'analyze'
        ? 'AI анализирует фрагменты'
        : op === 'rewrite'
          ? 'AI перерабатывает программу'
          : 'AI составляет программу по источникам',
    )
    try {
      const payload = await api<{ result: Plan | Analysis; used: number; total: number }>(
        'design',
        { ...data, command, focus, op, connection: status.connection },
        ctrl.signal,
      )
      if (ctrl.signal.aborted) return
      showCoverage(`AI получил фрагментов: ${payload.used} из ${payload.total}.`)
      if (op === 'analyze') patch({ analysis: payload.result as Analysis })
      else {
        const next = payload.result as Plan
        if (plan) compare(next)
        else {
          patch({ plan: next })
          go(3)
          window.scrollTo(0, 0)
        }
      }
    } catch (e) {
      if (!ctrl.signal.aborted) err(message(e))
    } finally {
      setBusy('')
      abort.current = null
      void refresh()
    }
  }
  async function save(op: 'draft' | 'publish' | 'preview') {
    if (op === 'preview') {
      if (!status.configured) {
        settings()
        return
      }
      unlock()
    }
    retry.current = () => void save(op)
    err('')
    setBusy('Сохраняем на этом Mac')
    try {
      let c = await api<Course>(
        row ? 'courses/' + row.id : 'courses',
        { ...data, rev: row?.rev || 0 },
        undefined,
        row ? 'PUT' : 'POST',
      )
      setRow(c)
      setDirty(false)
      if (op === 'publish') {
        c = await api<Course>('courses/' + c.id + '/publish', { rev: c.rev })
        setRow(c)
        ask('published')
        return
      }
      if (op === 'preview') {
        enter(await api<Session>(`courses/${c.id}/start`, { preview: true }))
        return
      }
      notify('Черновик сохранён')
    } catch (e) {
      err(message(e))
    } finally {
      setBusy('')
    }
  }
  const issues = (list: Issue[]) => (
    <>
      {list.map((i, n) => (
        <div className="warning" key={n}>
          <strong>
            <WarningCircle />
            {i.kind}
          </strong>
          <p>{i.text}</p>
          <button className="link" onClick={() => view({ docs, ids: i.refs })}>
            Сверить фрагменты
          </button>
        </div>
      ))}
    </>
  )
  const field = (key: keyof Setup, label: string, example: string) => (
    <label>
      {label}
      <input
        value={String(conf[key])}
        onChange={(e) => config({ [key]: e.target.value })}
        placeholder={example}
        maxLength={240}
      />
    </label>
  )
  const select = (key: keyof Setup, label: string, options: string[]) => (
    <label>
      {label}
      <select value={String(conf[key])} onChange={(e) => config({ [key]: e.target.value })}>
        {options.map((option) => (
          <option key={option}>{option}</option>
        ))}
      </select>
    </label>
  )
  const openInbox = () => inbox(true)
  const canProceed =
    docs.length > 0 && conf.minutes >= 1 && conf.minutes <= 45 && conf.names.every((x) => x.trim())
  return (
    <main className="wrap editor">
      <div className="editHeader">
        <button className="plain" onClick={() => (dirty ? ask('exit') : back())} disabled={locked}>
          <ArrowLeft />
          Библиотека
        </button>
        <div className="actions">
          {!!row?.inbox.length && (
            <button onClick={openInbox} disabled={locked}>
              Вопросы автору · {row.inbox.length}
            </button>
          )}
          <button disabled={!docs.length || locked || (!!row && !dirty)} onClick={() => save('draft')}>
            <FloppyDisk />
            {dirty || !row ? 'Сохранить черновик' : 'Сохранено'}
          </button>
        </div>
      </div>
      <div className="editorBody">
        <aside>
          <h2>{row ? 'Редактор курса' : 'Новый курс'}</h2>
          <nav>
            {['Материалы', 'Настройки курса', 'Ведущие', 'Программа'].map((x, i) => (
              <button
                key={x}
                className={i === step ? 'selected' : ''}
                aria-current={i === step ? 'step' : undefined}
                disabled={locked || (i > 0 && !docs.length) || (i === 3 && !plan)}
                onClick={() => switchStep(i)}
              >
                <span>0{i + 1}</span>
                {x}
              </button>
            ))}
          </nav>
          <div className="asideStatus">
            {status.configured ? (
              <>
                <strong>{status.model}</strong>
                <p>
                  {status.provider === 'local'
                    ? 'Текст остаётся на Mac.'
                    : 'При генерации фрагменты и настройки уйдут в OpenAI.'}
                </p>
              </>
            ) : (
              <p>Для генерации подключите AI. Загрузить материалы можно уже сейчас.</p>
            )}
            <button className="link" onClick={settings} disabled={locked}>
              {status.configured ? 'Настройки AI' : 'Подключить AI'}
            </button>
          </div>
        </aside>
        <section className="workspace">
          <ErrorBox text={error} retry={retry.current} />
          <fieldset disabled={locked}>
            {step === 0 && (
              <>
                <h1>Материалы</h1>
                <p>Загрузите один или несколько источников. Текст извлекается на этом компьютере.</p>
                <input
                  hidden
                  type="file"
                  ref={picker}
                  multiple
                  accept=".pdf,.docx,.pptx,.md,.txt,.markdown"
                  onChange={(e) => {
                    void files(Array.from(e.target.files || []))
                    e.target.value = ''
                  }}
                />
                <div
                  className={'drop ' + (drag ? 'drag' : '')}
                  onDragOver={(e) => {
                    e.preventDefault()
                    setDrag(true)
                  }}
                  onDragLeave={() => setDrag(false)}
                  onDrop={(e) => {
                    e.preventDefault()
                    setDrag(false)
                    void files(Array.from(e.dataTransfer.files))
                  }}
                >
                  <UploadSimple size={34} />
                  <h3>Перетащите файлы сюда</h3>
                  <span>PDF, DOCX, PPTX, TXT, Markdown · до 16 МБ каждый</span>
                  <div className="actions">
                    <button className="primary" onClick={() => picker.current?.click()}>
                      Выбрать файлы
                    </button>
                    <button onClick={() => paste(true)}>
                      <TextT />
                      Вставить текст
                    </button>
                  </div>
                </div>
                {docs.length === 0 && (
                  <button
                    className="link example"
                    onClick={() => insert(sample, 'Пример — читальный зал')}
                  >
                    <Books />
                    Взять пример документа о библиотеке
                  </button>
                )}
                {docs.map((d, i) => (
                  <div className="file" key={i}>
                    <FileText />
                    <div className="grow">
                      <strong>{d.name}</strong>
                      <small>
                        Извлечено · {d.parts.length} фрагм. {d.warning}
                      </small>
                    </div>
                    <button className="link" onClick={() => view({ docs: [d] })}>
                      Читать
                    </button>
                    <button className="icon" aria-label={'Удалить ' + d.name} onClick={() => remove(i)}>
                      <TrashSimple />
                    </button>
                  </div>
                ))}
                {working.map((name, i) => (
                  <Wait key={i}>
                    {i ? 'В очереди' : 'Извлекаем текст'} · {name}
                  </Wait>
                ))}
                {failures.map((f, i) => (
                  <div key={i} className="file">
                    <ErrorBox
                      text={f.file.name + ' · ' + f.text}
                      retry={() => {
                        fail(failures.filter((v) => v !== f))
                        void files([f.file])
                      }}
                    />
                    <button
                      className="icon"
                      aria-label="Скрыть ошибку"
                      onClick={() => fail(failures.filter((v) => v !== f))}
                    >
                      <X />
                    </button>
                  </div>
                ))}
                {docs.length > 0 && (
                  <section className="analysis">
                    <div className="between">
                      <div>
                        <h3>Что в материалах?</h3>
                        <p>Темы, пробелы, повторы и противоречия</p>
                      </div>
                      <button onClick={() => design('analyze')}>
                        <MagicWand />
                        Анализ AI
                      </button>
                    </div>
                    {analysis && (
                      <>
                        <p>{analysis.summary}</p>
                        <ul>
                          {analysis.knowledge.map((k, i) => (
                            <li key={i}>{k}</li>
                          ))}
                        </ul>
                        <p>
                          <strong>Предложенный план:</strong> {analysis.outline.join(' → ')}
                        </p>
                        {issues(analysis.issues)}
                        <p>
                          Для кого: {analysis.audience}
                          <br />
                          Цель: {analysis.goal}
                        </p>
                        <button
                          onClick={() => {
                            config({ audience: analysis.audience, goal: analysis.goal })
                            switchStep(1)
                          }}
                        >
                          Применить цель и аудиторию
                        </button>
                      </>
                    )}
                  </section>
                )}
              </>
            )}
            {step === 1 && (
              <>
                <h1>Настройки курса</h1>
                <p>Заполните только важное. Остальное предложит модель.</p>
                <div className="form">
                  {field('title', 'Название', 'На выбор AI')}
                  <div className="fields">
                    {field('team', 'Подразделение', 'Например, клиентский сервис')}
                    {field('audience', 'Для кого', 'Новые сотрудники')}
                  </div>
                  {field('goal', 'Чему научить', 'Какое действие сотрудник должен освоить?')}
                  <div className="fields">
                    <label>
                      Длительность, мин · ориентир
                      <input
                        type="number"
                        min="1"
                        max="45"
                        value={conf.minutes || ''}
                        onChange={(e) => config({ minutes: +e.target.value })}
                      />
                    </label>
                    {select('level', 'Уровень', ['На выбор AI', 'Начальный', 'Средний', 'Продвинутый'])}
                    {select('style', 'Подача', [
                      'Разговорный',
                      'Деловой',
                      'Сократический диалог',
                      'Дискуссия',
                      'Практикум',
                    ])}
                    {select('depth', 'Глубина', [
                      'На выбор AI',
                      'Только главное',
                      'С примерами',
                      'Детально с исключениями',
                    ])}
                  </div>
                  <label>
                    Пожелания
                    <textarea
                      placeholder="На какие ситуации обратить внимание?"
                      value={conf.wishes}
                      onChange={(e) => config({ wishes: e.target.value })}
                      maxLength={1200}
                    />
                  </label>
                </div>
              </>
            )}
            {step === 2 && (
              <>
                <h1>Ведущие</h1>
                <p>Роли задают логику разговора. Выберите пару для своего занятия.</p>
                <div className="pair">
                  {roles.map((r) => (
                    <button
                      key={r[0]}
                      aria-pressed={conf.roles[0] === r[0]}
                      onClick={() => config({ roles: r })}
                    >
                      {r
                        .join(' и ')
                        .toLowerCase()
                        .replace(/^./, (x) => x.toUpperCase())}
                    </button>
                  ))}
                </div>
                <div className="fields cast">
                  {conf.names.map((n, i) => (
                    <div key={i}>
                      <div className="portrait">
                        <img src={`/hosts/${i ? 'max' : 'lera'}22.webp`} alt="" />
                      </div>
                      <h3>{conf.roles[i]}</h3>
                      <label>
                        Имя
                        <input
                          value={n}
                          maxLength={32}
                          onChange={(e) =>
                            config({ names: conf.names.map((v, j) => (i === j ? e.target.value : v)) })
                          }
                        />
                      </label>
                      <label>
                        Синтез речи
                        <select
                          value={conf.voices[i]}
                          onChange={(e) =>
                            config({
                              voices: conf.voices.map((v, j) => (i === j ? e.target.value : v)),
                            })
                          }
                        >
                          {(i ? ['aidar'] : ['kseniya', 'baya', 'xenia']).map((x) => (
                            <option key={x} value={x}>
                              Silero · {x}
                            </option>
                          ))}
                        </select>
                      </label>
                      {status.tts && (
                        <button
                          className="link"
                          onClick={() => {
                            unlock()
                            speaker.current.stop()
                            void speaker.current
                              .play(
                                'Проверка голоса. Меня зовут ' + n,
                                conf.voices[i],
                                () => {},
                                () => {},
                                () => {},
                              )
                              .catch((e) => err(message(e)))
                          }}
                        >
                          <SpeakerHigh />
                          Проверить голос
                        </button>
                      )}
                    </div>
                  ))}
                </div>
                <p>
                  Курс создаст {status.model || 'выбранная модель'}. Проверьте формулировки и источники
                  до публикации.
                </p>
              </>
            )}
            {step === 3 && plan && (
              <>
                <div className="between">
                  <h1>Программа</h1>
                  <strong>
                    {plan.topics.length} тем · {total(plan)} мин
                  </strong>
                </div>
                <div className="form">
                  <label>
                    Название
                    <input value={plan.title} onChange={(e) => change({ title: e.target.value })} />
                  </label>
                  <label>
                    Описание
                    <textarea
                      value={plan.summary}
                      onChange={(e) => change({ summary: e.target.value })}
                    />
                  </label>
                  <label>
                    Цели · по одной на строку
                    <textarea
                      value={plan.goals.join('\n')}
                      onChange={(e) => change({ goals: e.target.value.split('\n') })}
                    />
                  </label>
                </div>
                {issues(plan.issues)}
                <section className="writer">
                  <h3>Правка с AI</h3>
                  <textarea
                    value={command}
                    onChange={(e) => setCommand(e.target.value)}
                    placeholder="Например: сократи введение и добавь разбор ошибки"
                    maxLength={1300}
                  />
                  <div className="actions">
                    <select
                      value={focus}
                      aria-label="Область правки"
                      onChange={(e) => setFocus(+e.target.value)}
                    >
                      <option value={-1}>Весь курс</option>
                      {plan.topics.map((_, i) => (
                        <option key={i} value={i}>
                          Только тема {i + 1}
                        </option>
                      ))}
                    </select>
                    <button disabled={!command.trim()} onClick={() => design('rewrite')}>
                      <MagicWand />
                      Переработать
                    </button>
                    {before && (
                      <button
                        onClick={() => {
                          patch({ plan: before })
                          remember(undefined)
                        }}
                      >
                        <ArrowCounterClockwise />
                        Отменить правку
                      </button>
                    )}
                  </div>
                </section>
                {plan.topics.map((t, i) => (
                  <details className="topic" key={i}>
                    <summary>
                      {i + 1}. {t.title} <small>{t.minutes} мин</small>
                    </summary>
                    <div className="form">
                      <div className="topicTop">
                        <label>
                          Тема
                          <input
                            value={t.title}
                            onChange={(e) => update(i, { title: e.target.value })}
                          />
                        </label>
                        <label>
                          Минут
                          <input
                            type="number"
                            min="1"
                            max="45"
                            value={t.minutes || ''}
                            onChange={(e) => update(i, { minutes: +e.target.value })}
                          />
                        </label>
                      </div>
                      {(['detail', 'example', 'task'] as const).map((k) => (
                        <label key={k}>
                          {{ detail: 'Ключевое знание', example: 'Ситуация', task: 'Задание' }[k]}
                          <textarea value={t[k]} onChange={(e) => update(i, { [k]: e.target.value })} />
                        </label>
                      ))}
                      <div className="refs">
                        <button className="link" onClick={() => view({ docs, ids: t.refs })}>
                          <FileText />
                          Проверить источники · {t.refs.join(', ')}
                        </button>
                        <details>
                          <summary>Изменить ссылки</summary>
                          {docs.flatMap((d) =>
                            d.parts.map((p) => (
                              <label key={p.id}>
                                <input
                                  type="checkbox"
                                  checked={t.refs.includes(p.id)}
                                  onChange={(e) =>
                                    update(i, {
                                      refs: e.target.checked
                                        ? [...t.refs, p.id]
                                        : t.refs.filter((x) => x !== p.id),
                                    })
                                  }
                                />
                                №{p.id} · {d.name} · {p.text.slice(0, 76)}
                              </label>
                            )),
                          )}
                        </details>
                      </div>
                      <div className="actions">
                        {[-1, 1].map((n) => (
                          <button
                            key={n}
                            disabled={!plan.topics[i + n]}
                            onClick={() => {
                              const topics = [...plan.topics]
                              ;[topics[i], topics[i + n]] = [topics[i + n], topics[i]]
                              change({ topics })
                            }}
                          >
                            {n < 0 ? (
                              <>
                                <ArrowUp />
                                Выше
                              </>
                            ) : (
                              <>
                                <ArrowDown />
                                Ниже
                              </>
                            )}
                          </button>
                        ))}
                        <button
                          className="plain danger"
                          disabled={plan.topics.length === 1}
                          onClick={() => {
                            remember(plan)
                            change({ topics: plan.topics.filter((_, j) => j !== i) })
                            setFocus(-1)
                          }}
                        >
                          <TrashSimple />
                          Удалить тему
                        </button>
                      </div>
                    </div>
                  </details>
                ))}
                <button
                  className="link example"
                  onClick={() =>
                    change({
                      topics: [
                        ...plan.topics,
                        {
                          title: 'Новая тема',
                          detail: '',
                          minutes: 1,
                          task: '',
                          example: '',
                          refs: [],
                        },
                      ],
                    })
                  }
                >
                  <Plus />
                  Добавить тему
                </button>
                <p>Публикация доступна только на этом Mac. Начатые занятия сохранят свою версию.</p>
              </>
            )}
            {coverage && <small>{coverage}</small>}
            <div className="stepActions">
              {step > 0 && (
                <button className="plain" onClick={() => switchStep(step - 1)}>
                  <ArrowLeft />
                  Назад
                </button>
              )}
              {step < 2 ? (
                <button
                  disabled={!docs.length || (step === 1 && (conf.minutes < 1 || conf.minutes > 45))}
                  className="primary"
                  onClick={() => switchStep(step + 1)}
                >
                  Далее <ArrowRight />
                </button>
              ) : step === 2 ? (
                <button className="primary" disabled={!canProceed} onClick={() => design('generate')}>
                  <MagicWand />
                  Сгенерировать курс
                </button>
              ) : (
                <>
                  <button onClick={() => save('preview')}>
                    <Play />
                    Предпросмотр
                  </button>
                  <button className="primary" onClick={() => save('publish')}>
                    Опубликовать
                  </button>
                </>
              )}
            </div>
          </fieldset>
          {busy && (
            <div className="busy">
              <Wait>{busy}</Wait>
              {abort.current && <button onClick={() => abort.current?.abort()}>Отменить</button>}
            </div>
          )}
        </section>
      </div>
      {pasting && (
        <Modal title="Вставить текст" close={() => paste(false)}>
          <div className="form">
            <label>
              Название источника
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Заметка" />
            </label>
            <label>
              Содержимое
              <textarea rows={8} value={text} onChange={(e) => setText(e.target.value)} autoFocus />
            </label>
            <button className="primary" disabled={!text.trim()} onClick={() => insert(text, name)}>
              Добавить материал
            </button>
          </div>
        </Modal>
      )}
      {viewer && <SourceView {...viewer} close={() => view(undefined)} />}
      {review && plan && (
        <Modal title="Сравните программы" wide close={() => compare(undefined)}>
          <div className="diff">
            {[plan, review].map((p, i) => (
              <div key={i}>
                <span className="eyebrow">
                  {i ? 'Предложение AI' : 'Было'} · {total(p)} мин
                </span>
                <h3>{p.title}</h3>
                <p>{p.summary}</p>
                <p>{p.goals.join(' · ')}</p>
                {p.topics.map((t, j) => (
                  <div
                    key={j}
                    className={JSON.stringify(plan.topics[j]) !== JSON.stringify(t) ? 'addition' : ''}
                  >
                    <strong>
                      {t.title} · {t.minutes} мин
                    </strong>
                    <p>{t.detail}</p>
                    <small>
                      {t.example} {t.task}
                      <br />
                      Источники: {t.refs.join(', ')}
                    </small>
                  </div>
                ))}
              </div>
            ))}
          </div>
          <div className="actions">
            <button onClick={() => compare(undefined)}>Оставить как было</button>
            <button
              className="primary"
              onClick={() => {
                remember(plan)
                patch({ plan: review })
                compare(undefined)
                go(3)
                setFocus(-1)
                setCommand('')
              }}
            >
              <Check />
              Применить
            </button>
          </div>
        </Modal>
      )}
      {confirm === 'exit' && (
        <Modal title="Выйти без сохранения?" close={() => ask('')}>
          <p>Несохранённые изменения пропадут.</p>
          <div className="actions">
            <button onClick={() => ask('')}>Остаться</button>
            <button className="red" onClick={back}>
              Выйти
            </button>
          </div>
        </Modal>
      )}
      {confirm === 'published' && (
        <Modal title="Курс опубликован" close={back}>
          <p>Версия {row?.version} доступна слушателю. Можно начать занятие сейчас.</p>
          <div className="actions">
            <button onClick={back}>В библиотеку</button>
            <button
              className="primary"
              onClick={() => {
                if (!status.configured) {
                  ask('')
                  settings()
                  return
                }
                unlock()
                void api<Session>(`courses/${row!.id}/start`, {})
                  .then(enter)
                  .catch((e) => {
                    ask('')
                    err(message(e))
                  })
              }}
            >
              Начать занятие
            </button>
          </div>
        </Modal>
      )}
      {showInbox && (
        <Modal title="Вопросы автору" close={() => inbox(false)}>
          {row!.inbox.map((x, i) => (
            <article key={i}>
              <small>Версия {x.version}</small>
              <p>{x.text}</p>
              <button
                onClick={() => {
                  inbox(false)
                  switchStep(0)
                  setName('Ответ автора ' + (i + 1))
                  setText(x.text + '\n')
                  paste(true)
                }}
              >
                Дополнить материалы
              </button>
            </article>
          ))}
        </Modal>
      )}
    </main>
  )
}
