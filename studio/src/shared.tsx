import { useEffect, useRef, useState, ReactNode } from 'react'
import {
  X,
  ArrowRight,
  CheckCircle,
  ArrowSquareOut,
  WarningCircle,
  SpinnerGap,
  FileText,
  Plug,
  Waveform,
  ShieldCheck,
} from '@phosphor-icons/react'
import { api, Doc, label, message, Status, provider } from './types'
export function Modal({
  title,
  children,
  close,
  wide = false,
}: {
  title: string
  children: ReactNode
  close: () => void
  wide?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current!
    d.showModal()
    return () => d.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={title}
      className={wide ? 'wide' : ''}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="modalbody">
        <header>
          <h2>{title}</h2>
          <button className="icon" aria-label="Закрыть" onClick={close}>
            <X />
          </button>
        </header>
        {children}
      </div>
    </dialog>
  )
}
export const Wait = ({ children }: { children: ReactNode }) => (
  <span className="wait" role="status">
    <SpinnerGap className="spin" />
    {children}
  </span>
)
export const ErrorBox = ({ text, retry }: { text: string; retry?: () => void }) =>
  !text ? null : (
    <div role="alert" className="error">
      <WarningCircle />
      <span>{text}</span>
      {retry && <button onClick={retry}>Повторить</button>}
    </div>
  )
export function SourceView({
  docs,
  ids = [],
  quote,
  close,
}: {
  quote?: string
  docs: Doc[]
  ids?: number[]
  close: () => void
}) {
  const [all, setAll] = useState(false)
  const [q, setQ] = useState('')
  const [limit, setLimit] = useState(35)
  let n = 0
  const parts = docs
    .flatMap((d) => d.parts.map((p) => ({ ...p, name: d.name })))
    .filter(
      (p) =>
        (all || !ids.length || ids.includes(p.id)) && p.text.toLowerCase().includes(q.toLowerCase()),
    )
  return (
    <Modal title="Материалы курса" close={close} wide>
      {quote && (
        <blockquote>
          <span>Ключевая цитата</span>«{quote}»
        </blockquote>
      )}
      <div className="sourceTools">
        <input
          placeholder="Найти в тексте"
          aria-label="Найти в тексте"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        {ids.length > 0 && (
          <button onClick={() => setAll(!all)}>{all ? 'Только ссылки' : 'Весь текст'}</button>
        )}
      </div>
      <div className="sources">
        {!parts.length && <p>Совпадений нет.</p>}
        {parts.slice(0, limit).map((p) => (
          <article key={n++} className={ids.includes(p.id) ? 'cited' : ''}>
            <strong>
              <FileText /> {p.name} · {p.label} · №{p.id}
            </strong>
            <p>{p.text}</p>
          </article>
        ))}
        {parts.length > limit && <button onClick={() => setLimit(limit + 35)}>Ещё фрагменты</button>}
      </div>
    </Modal>
  )
}
export function Connection({
  s,
  refresh,
  close,
}: {
  s: Status
  refresh: () => Promise<void>
  close: () => void
}) {
  const [p, setP] = useState<Status['provider']>(s.provider === 'off' ? 'chatgpt' : s.provider)
  const [key, setKey] = useState(''),
    [model, setModel] = useState(s.model),
    [limit, setLimit] = useState(s.limit),
    [loading, setLoading] = useState(''),
    [error, setError] = useState(''),
    [ok, setOk] = useState('')
  const active = s.provider === p
  const connect = async (test = false, off = false) => {
    setLoading(off ? 'Отключаем' : test ? 'Проверяем ответ модели' : 'Запрашиваем список моделей')
    setError('')
    setOk('')
    try {
      const response = await api<Status>('connect', {
        provider: off ? 'off' : p,
        model,
        key,
        env: p === 'api' && !key && s.env && !active,
        limit,
        test,
      })
      setKey('')
      setModel(response.model)
      pending(false)
      setOk(
        off
          ? 'Отключено'
          : test
            ? 'Проверка пройдена: получен корректный ответ.'
            : 'Подключение настроено. Модели загружены.',
      )
    } catch (e) {
      setError(message(e))
    } finally {
      await refresh()
      setLoading('')
    }
  }
  const [waiting, pending] = useState(false)
  useEffect(() => {
    if (!waiting) return
    if (s.provider === 'chatgpt' && (s.model || s.error) && s.connection !== attempt.current) {
      pending(false)
      setModel(s.model)
      setOk('Вход выполнен. Выберите модель и проверьте подключение.')
      return
    }
    const timer = window.setInterval(() => void refresh(), 2000)
    return () => window.clearInterval(timer)
  }, [waiting, s])
  const attempt = useRef('')
  const login = async (fresh: boolean) => {
    const tab = window.open('about:blank', '_blank')
    if (!tab) {
      setError('Разрешите открыть вкладку для входа в ChatGPT.')
      return
    }
    try {
      tab.opener = null
      attempt.current = s.connection
      setError('')
      setOk('')
      const { url } = await api<{ url: string }>('login', { fresh })
      tab.location.replace(url)
      pending(true)
    } catch (e) {
      tab.close()
      setError(message(e))
    }
  }
  return (
    <Modal title="Настройки" close={() => !loading && close()} wide>
      <div className="connect">
        <h3>Искусственный интеллект</h3>
        <div className="state">
          <i className={'dot ' + (s.verified ? 'ok' : s.error ? 'bad' : '')} />
          <strong>{label(s)}</strong>
          {s.configured && (
            <span>
              {provider(s.provider)} · {s.model}
            </span>
          )}
        </div>
        <div className="switcher">
          {(['chatgpt', 'api', 'local'] as const).map((x) => (
            <button
              key={x}
              aria-pressed={x === p}
              disabled={!!loading}
              onClick={() => {
                pending(false)
                setP(x)
                setKey('')
                setError('')
                setOk('')
                setModel(x === s.provider ? s.model : x === 'api' ? s.defaultModel : '')
              }}
            >
              {provider(x)}
            </button>
          ))}
        </div>
        {p === 'chatgpt' && (
          <>
            <p>
              Используйте лимит вашего плана ChatGPT, если доступ разрешён для аккаунта. Это отдельный
              вход для локального приложения, не доступ к чатам и не баланс API.
            </p>
            {active && (
              <p>
                <b>Using ChatGPT plan</b> ·{' '}
                <a target="_blank" rel="noreferrer" href="https://chatgpt.com/settings/usage">
                  Управление лимитом <ArrowSquareOut />
                </a>
              </p>
            )}
            <div className="actions">
              <button className="chatgpt" disabled={!!loading} onClick={() => login(false)}>
                Continue with ChatGPT
              </button>
              {waiting && <span role="status">Завершите вход в соседней вкладке.</span>}
              {s.registered && (
                <button className="plain" onClick={() => login(true)}>
                  Другой аккаунт
                </button>
              )}
            </div>
          </>
        )}
        {p === 'api' && (
          <>
            <p>
              Отдельный баланс OpenAI API. Подписка ChatGPT его не пополняет.{' '}
              <a href="https://platform.openai.com/api-keys" rel="noreferrer" target="_blank">
                Создать ключ <ArrowSquareOut />
              </a>
            </p>
            <label>
              Ключ API
              <input
                autoComplete="off"
                type="password"
                placeholder={
                  active
                    ? 'Оставьте пустым, чтобы сохранить текущий ключ'
                    : s.env
                      ? 'Задан в серверном .env'
                      : 'sk-…'
                }
                value={key}
                onChange={(e) => setKey(e.target.value)}
              />
            </label>
            <small>
              Введённый ключ живёт в памяти локального сервера до отключения или перезапуска.
            </small>
          </>
        )}
        {p === 'local' && (
          <>
            <p>
              <strong>Qwen3.5 4B</strong> ·{' '}
              {s.local ? 'Файл и движок найдены' : 'Модель или llama-server не найдены'}
            </p>
            <p>
              Без подписки и интернета. Подходит для знакомства. Небольшая модель может ошибаться:
              проверяйте правила по источникам.
            </p>
          </>
        )}
        {p !== 'local' && (
          <div className="disclosure">
            <ShieldCheck />
            <span>
              При создании курса и обучении в OpenAI уйдут выбранные фрагменты, имена файлов, настройки,
              программа и недавние реплики. Отправляйте только разрешённые данные. Микрофон
              обрабатывается на Mac.
            </span>
          </div>
        )}
        {(p !== 'chatgpt' || active) && (
          <>
            <div className="fields">
              {p !== 'local' && (
                <label>
                  Модель
                  {active && s.models.length ? (
                    <select
                      value={s.models.some((m) => m.id === model) ? model : ''}
                      onChange={(e) => {
                        setModel(e.target.value)
                        setOk('')
                      }}
                    >
                      {!s.models.some((m) => m.id === model) && (
                        <option value="">Выберите модель</option>
                      )}
                      {s.models.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.name}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      value={model}
                      onChange={(e) => {
                        setModel(e.target.value)
                        setOk('')
                      }}
                      placeholder="Сначала загрузите модели"
                    />
                  )}
                </label>
              )}
              <label>
                Лимит запросов на подключение
                <input
                  type="number"
                  min="1"
                  max="500"
                  value={limit || ''}
                  onChange={(e) => setLimit(+e.target.value)}
                />
              </label>
            </div>
            <div className="actions">
              {p !== 'local' && (
                <button disabled={!!loading} onClick={() => connect()}>
                  Загрузить модели
                </button>
              )}
              <button
                className="primary"
                disabled={!!loading || (p === 'local' && !s.local)}
                onClick={() => connect(true)}
              >
                <Plug />
                Подключить и проверить
              </button>
            </div>
            <small>
              {p === 'local'
                ? 'Проверка запустит локальный движок.'
                : 'Проверка отправит один короткий запрос без документов. Расходуется лимит или баланс.'}
            </small>
          </>
        )}
        {loading && <Wait>{loading}</Wait>}
        {ok && (
          <div className="success">
            <CheckCircle />
            {ok}
          </div>
        )}
        <ErrorBox text={error || (active ? s.error : '')} />
        {active && model && model !== s.model && (
          <p>Для смены активной модели нажмите «Подключить и проверить».</p>
        )}
        {s.configured && (
          <div className="meter">
            <div>
              Запросы {s.calls} из {s.limit} · {s.tokens} токенов
              {s.ms > 0 && ` · последний ${(s.ms / 1000).toFixed(1)} с`}
            </div>
            <button className="plain danger" disabled={!!loading} onClick={() => connect(false, true)}>
              Отключить
            </button>
          </div>
        )}
        <div className="meter">
          <span>
            <Waveform /> {s.tts ? 'Silero · локально' : 'Без озвучки'} ·{' '}
            {s.stt ? 'Whisper · локально' : 'Без диктовки'}
          </span>
          <button onClick={close} disabled={!!loading}>
            Готово <ArrowRight />
          </button>
        </div>
      </div>
    </Modal>
  )
}
