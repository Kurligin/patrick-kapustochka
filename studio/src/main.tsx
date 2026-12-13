import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  GearSix,
  ArrowRight,
  Plus,
  TrashSimple,
  NotePencil,
  Play,
  FileText,
  Clock,
  ArrowUpRight,
  ChatsCircle,
  Check,
  Waveform,
  BookOpen,
} from '@phosphor-icons/react'
import '@fontsource-variable/manrope'
import './style.css'
import { Status, Library, Course, Session, api, message, label, Common, provider } from './types'
import { Modal, Connection, ErrorBox, Wait, SourceView } from './shared'
import { Editor } from './editor'
import { Studio } from './studio'
import { unlock } from './media'

function Brand() {
  return (
    <span className="brand">
      <img src="/mark.svg" alt="" width={37} />
      Перекличка
    </span>
  )
}
function Header({
  s,
  settings,
  author,
  role,
}: {
  s: Status
  settings: () => void
  author: boolean
  role?: (v: boolean) => void
}) {
  return (
    <div className="top">
      <header className="wrap">
        <Brand />
        {role && (
          <div className="switcher roles" aria-label="Локальная роль">
            <button aria-pressed={author} onClick={() => role(true)}>
              Автор
            </button>
            <button aria-pressed={!author} onClick={() => role(false)}>
              Слушатель
            </button>
          </div>
        )}
        <div className="headend">
          <button className="plain aiStatus" onClick={settings} title={label(s)}>
            <i className={'dot ' + (s.verified ? 'ok' : s.error ? 'bad' : '')} />
            {s.verified ? (s.provider === 'chatgpt' ? 'ChatGPT · ' : '') + s.model : label(s)}
          </button>
          <button
            className="icon"
            aria-label="Настройки"
            title="Настройки → Искусственный интеллект"
            onClick={settings}
          >
            <GearSix />
          </button>
        </div>
      </header>
    </div>
  )
}
function Hero({ s, settings, create }: { s: Status; settings: () => void; create: () => void }) {
  return (
    <>
      <section className="hero">
        <div className="art" aria-hidden>
          <img src="/hosts/lera61.webp" />
          <img src="/hosts/max61.webp" />
          <div className="signal">
            {Array.from({ length: 29 }, (_, i) => (
              <i
                key={i}
                style={{
                  height:
                    3 + Math.pow(Math.sin((i * Math.PI) / 28), 3) * (12 + 30 * Math.cos(i * 1.16) ** 2),
                }}
              />
            ))}
          </div>
        </div>
        <div className="pitch">
          <div className="eyebrow">
            <Waveform />
            Учебная AI-студия
          </div>
          <h1>
            Из документов —<br />в живой разговор
          </h1>
          <p>Два ведущих объяснят материал и изменят ход занятия, если вы зададите вопрос.</p>
          <div className="actions">
            <button className="light" onClick={create}>
              <Plus />
              Создать курс
            </button>
            {!s.verified && (
              <button className="ghost" onClick={settings}>
                Подключить AI <ArrowUpRight />
              </button>
            )}
          </div>
        </div>
      </section>
      <section className="onboard">
        <h2>Первый курс</h2>
        <ol>
          {[
            {
              title: s.verified ? 'Модель готова' : 'Подключите AI',
              text: s.verified
                ? `${provider(s.provider)} · ${s.model}`
                : 'На этом Mac без ключа, через ChatGPT или OpenAI API.',
              click: settings,
            },
            {
              title: 'Добавьте материалы',
              text: 'Загрузите документы или вставьте текст. Проверьте программу и опубликуйте курс.',
              click: create,
            },
            {
              title: 'Начните занятие',
              text: 'В роли слушателя можно перебить ведущих и разобрать свой случай.',
            },
          ].map((x, i) => (
            <li key={i}>
              <span className="ordinal">{!i && s.verified ? <Check /> : `0${i + 1}`}</span>
              <div>
                {x.click ? (
                  <button className="link" onClick={x.click}>
                    {x.title} <ArrowRight />
                  </button>
                ) : (
                  <strong>{x.title}</strong>
                )}
                <p>{x.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </>
  )
}

type View =
  | { page: 'library' }
  | { page: 'editor'; course?: Course }
  | { page: 'studio'; session: Session }
function App() {
  const [s, setS] = useState<Status>(),
    [view, setView] = useState<View>({ page: 'library' }),
    [library, setLibrary] = useState<Library>(),
    [author, setAuthor] = useState(true),
    [config, setConfig] = useState(location.hash === '#settings'),
    [error, setError] = useState(''),
    [notice, notify] = useState(''),
    [remove, setRemove] = useState(''),
    [detail, setDetail] = useState<Course>(),
    [sources, setSources] = useState(false),
    [loading, setLoading] = useState(false)
  const timer = useRef(0)
  async function refresh() {
    try {
      setS(await api<Status>('status'))
    } catch (e) {
      setError(message(e))
    }
  }
  async function load() {
    setError('')
    try {
      setLibrary(await api<Library>('library'))
      await refresh()
    } catch (e) {
      setError(message(e))
    }
  }
  const back = () => {
    setView({ page: 'library' })
    setDetail(undefined)
    void load()
  }
  useEffect(() => {
    void load()
    if (location.hash) history.replaceState({}, '', '/')
  }, [])
  useEffect(() => {
    window.scrollTo(0, 0)
    setError('')
  }, [view])
  useEffect(() => {
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => notify(''), 3600)
  }, [notice])
  const settings = () => {
    void refresh()
    setConfig(true)
  }
  const create = () => {
    setAuthor(true)
    setView({ page: 'editor' })
  }
  async function action(fn: () => Promise<void>) {
    if (loading) return
    setLoading(true)
    setError('')
    try {
      await fn()
    } catch (e) {
      setError(message(e))
    } finally {
      setLoading(false)
    }
  }
  const open = (id: string, edit = false) =>
    action(async () => {
      const course = await api<Course>('courses/' + id)
      if (edit) {
        setDetail(undefined)
        setView({ page: 'editor', course })
      } else setDetail(course)
    })
  const enter = (session: Session) => {
    setDetail(undefined)
    setView({ page: 'studio', session })
  }
  function start(id: string, resume = false, ended = false) {
    if (!ended && !s?.configured) {
      settings()
      return
    }
    if (!ended) unlock()
    void action(async () =>
      enter(
        await api<Session>(resume ? 'sessions/' + id : `courses/${id}/start`, resume ? undefined : {}),
      ),
    )
  }
  if (!s || !library)
    return (
      <main className="wrap">
        {error ? <ErrorBox text={error} retry={load} /> : <Wait>Открываем библиотеку</Wait>}
      </main>
    )
  const common: Common = { status: s, refresh, settings, back, notify }
  const visible = library.courses.filter((c) => author || c.published)
  const current = detail?.published
  return (
    <>
      {view.page !== 'studio' && (
        <Header
          s={s}
          settings={settings}
          author={author}
          role={view.page === 'library' ? setAuthor : undefined}
        />
      )}
      {view.page === 'editor' ? (
        <Editor {...common} course={view.course} enter={enter} />
      ) : view.page === 'studio' ? (
        <Studio {...common} session={view.session} />
      ) : (
        <main className="wrap home">
          <ErrorBox text={error} retry={load} />
          {visible.length === 0 && author ? (
            <Hero s={s} create={create} settings={settings} />
          ) : (
            <>
              <div className="pageTitle">
                <div>
                  <h1>{author ? 'Библиотека курсов' : 'Моё обучение'}</h1>
                  <p>
                    {author
                      ? 'Черновики и опубликованные версии на этом Mac.'
                      : 'Выберите занятие или вернитесь к своей программе.'}
                  </p>
                </div>
                {author && (
                  <button className="primary" onClick={create}>
                    <Plus />
                    Создать курс
                  </button>
                )}
              </div>
              {!visible.length && (
                <div className="empty">
                  <BookOpen size={42} />
                  <h2>Пока нет опубликованных курсов</h2>
                  <p>Создайте первый курс в роли автора и опубликуйте его на этом Mac.</p>
                  <button className="primary" onClick={create}>
                    Создать курс
                  </button>
                </div>
              )}
              {visible.map((c) => {
                const d = author ? c.draft : c.published!
                const sessions = library.sessions.filter(
                  (x) => x.cid === c.id && (author || !x.preview),
                )
                const last = sessions.find((x) => !x.ended && !x.preview)
                return (
                  <article key={c.id} className="course">
                    <div className="courseMain">
                      <div className="cover">
                        <img src="/hosts/lera61.webp" />
                        <img src="/hosts/max61.webp" />
                      </div>
                      <div className="grow">
                        <div className="eyebrow">
                          {c.version ? `Версия ${c.version}` : 'Черновик'}
                          {c.version > 0 && author && c.changed ? ' · Есть правки' : ''}
                        </div>
                        <h2>{d.title}</h2>
                        <p>
                          {d.topics > 0 && (
                            <>
                              <Clock />
                              {d.minutes} мин · Тем: {d.topics} ·{' '}
                            </>
                          )}{' '}
                          Источников: {d.docs}
                        </p>
                        {author && c.inbox.length > 0 && (
                          <button className="link" onClick={() => open(c.id, true)}>
                            <ChatsCircle />
                            Вопросы автору: {c.inbox.length}
                          </button>
                        )}
                      </div>
                      <div className="actions">
                        {author && (
                          <>
                            <button
                              className="icon danger"
                              title="Удалить курс"
                              aria-label="Удалить курс"
                              onClick={() => setRemove(c.id)}
                            >
                              <TrashSimple />
                            </button>
                            <button onClick={() => open(c.id, true)}>
                              <NotePencil />
                              Редактировать
                            </button>
                          </>
                        )}
                        {c.published && (
                          <button className="primary" onClick={() => open(c.id)}>
                            Открыть <ArrowRight />
                          </button>
                        )}
                      </div>
                    </div>
                    {last && (
                      <div className="progressRow">
                        <span>
                          Изучено тем: {last.done} из {last.count} · Версия {last.version}
                        </span>
                        <progress value={last.done} max={last.count} />
                        <button className="link" onClick={() => start(last.id, true)}>
                          <Play />
                          Продолжить
                        </button>
                      </div>
                    )}
                    {sessions.length > 0 && (
                      <details>
                        <summary>История занятий · {sessions.length}</summary>
                        {sessions.map((x) => (
                          <div key={x.id} className="historyRow">
                            <span>
                              {x.preview ? 'Предпросмотр' : `Версия ${x.version}`} ·{' '}
                              {new Date(x.updated * 1000).toLocaleString('ru-RU')} · {x.done}/{x.count}
                            </span>
                            <button className="link" onClick={() => start(x.id, true, x.ended)}>
                              {x.ended ? 'Результат' : 'Продолжить'} <ArrowUpRight />
                            </button>
                          </div>
                        ))}
                      </details>
                    )}
                  </article>
                )
              })}
            </>
          )}
          <footer>
            Локальная студия <span /> Роль «{author ? 'Автор' : 'Слушатель'}» · Без корпоративной
            авторизации
          </footer>
        </main>
      )}
      {config && (
        <Connection
          s={s}
          refresh={refresh}
          close={() => {
            setConfig(false)
            void refresh()
          }}
        />
      )}
      {remove && (
        <Modal title="Удалить курс?" close={() => setRemove('')}>
          <p>Удалятся также источники, все занятия и результаты. Это нельзя отменить.</p>
          <div className="actions">
            <button onClick={() => setRemove('')}>Отмена</button>
            <button
              className="red"
              onClick={() =>
                action(async () => {
                  await api('courses/' + remove, undefined, undefined, 'DELETE')
                  setRemove('')
                  await load()
                })
              }
            >
              Удалить
            </button>
          </div>
        </Modal>
      )}
      {detail && current?.plan && (
        <Modal title={current.plan.title} close={() => setDetail(undefined)} wide>
          <p>{current.plan.summary}</p>
          <ol className="detail">
            {current.plan.topics.map((t, i) => (
              <li key={i}>
                {t.title} · {t.minutes} мин
              </li>
            ))}
          </ol>
          <p>
            Ведущие: {current.settings.names.join(' и ')} · Версия {detail.version}
          </p>
          <div className="actions">
            <button onClick={() => setSources(true)}>
              <FileText />
              Материалы
            </button>
            <button className="primary" disabled={loading} onClick={() => start(detail.id)}>
              <Play weight="fill" />
              Начать занятие
            </button>
          </div>
          {!s.configured && <p>Перед началом подключите AI в настройках.</p>}
          <ErrorBox text={error} />
          {sources && <SourceView docs={current.docs} close={() => setSources(false)} />}
        </Modal>
      )}
      {notice && (
        <div role="status" className="toast">
          {notice}
        </div>
      )}
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
