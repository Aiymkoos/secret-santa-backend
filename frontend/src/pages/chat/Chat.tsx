import { ArrowUp, Check, Checks } from '@phosphor-icons/react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { giftsApi } from '../../api/gifts'
import type { ChatMessage, ChatThread } from '../../api/types'
import { EmptyState, Loader, ScreenHeader, TopBar, Illustration } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { instrumental } from '../../lib/format'
import { useGroup, useGroupId } from '../groups/helpers'

const asUtc = (iso: string) => (/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`)
const time = (iso: string) => new Date(asUtc(iso)).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })

function Bubble({ message, onRetry }: { message: ChatMessage; onRetry: () => void }) {
  const { t } = useI18n()
  const failed = message.status === 'failed'
  return (
    <div className={`bubble-row ${message.mine ? 'bubble-row--mine' : ''}`}>
      <div className={`bubble ${message.mine ? 'bubble--mine' : 'bubble--theirs'} ${failed ? 'bubble--failed' : ''}`}>
        <span className="bubble__text">{message.text}</span>
        <span className="bubble__meta">
          {time(message.sent_at)}
          {message.mine && !failed && (message.status === 'read' ? <Checks size={14} /> : <Check size={14} />)}
        </span>
      </div>
      {failed && (
        <button type="button" className="bubble__retry" onClick={onRetry}>
          {t('chat.failed')}
        </button>
      )}
    </div>
  )
}

function Thread({ thread }: { thread: ChatThread }) {
  const { t, lang } = useI18n()
  const groupId = useGroupId()
  const group = useGroup()
  const { data, loading, error, reload } = useAsync(() => giftsApi.chat(groupId, thread), `${groupId}:${thread}`)
  const [extra, setExtra] = useState<ChatMessage[]>([])
  const [fresh, setFresh] = useState<ChatMessage[] | null>(null)
  const [text, setText] = useState('')
  const endRef = useRef<HTMLDivElement>(null)
  const name = group.data?.recipient?.name ?? ''
  const loaded = fresh ?? data
  const known = new Set((loaded ?? []).map((m) => m.id))
  const messages = [...(loaded ?? []), ...extra.filter((m) => !known.has(m.id))]
  const empty = loaded != null && messages.length === 0

  useEffect(() => {
    const timer = window.setInterval(() => {
      giftsApi.chat(groupId, thread).then(setFresh, () => undefined)
    }, 4000)
    return () => window.clearInterval(timer)
  }, [groupId, thread])
  const giver = thread === 'giver'
  const locked = !giver && empty

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' })
  }, [messages.length])

  async function deliver(draft: ChatMessage) {
    try {
      const sent = await giftsApi.send(groupId, thread, draft.text)
      setExtra((list) => list.map((m) => (m.id === draft.id ? sent : m)))
    } catch {
      setExtra((list) => list.map((m) => (m.id === draft.id ? { ...m, status: 'failed' } : m)))
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const value = text.trim()
    if (!value || locked) return
    const draft: ChatMessage = { id: -Date.now(), mine: true, text: value, sent_at: new Date().toISOString(), status: 'sent' }
    setExtra((list) => [...list, draft])
    setText('')
    void deliver(draft)
  }

  function retry(draft: ChatMessage) {
    const next = { ...draft, status: 'sent' as const }
    setExtra((list) => list.map((m) => (m.id === draft.id ? next : m)))
    void deliver(next)
  }

  const title = giver ? t('chat.withName', { name: instrumental(name, lang) }) : t('chat.withSanta')

  return (
    <main className="screen chat">
      <TopBar fallback={`/groups/${groupId}`} />
      <ScreenHeader title={title} />
      <div className="chat__body">
        {loading && (
          <div className="stack__center">
            <Loader />
          </div>
        )}
        {error != null && (
          <div className="stack__center">
            <button type="button" className="bubble__retry" onClick={reload}>
              {t('common.retry')}
            </button>
          </div>
        )}
        {empty && (
          <div className="stack__center">
            <EmptyState
              art={<Illustration name={giver ? 'chat-empty-giver' : 'chat-empty-recipient'} />}
              title={giver ? t('chat.emptyGiver.title') : t('chat.emptyRecipient.title')}
              text={giver ? t('chat.emptyGiver.text', { name }) : t('chat.emptyRecipient.text')}
            />
          </div>
        )}
        {messages.length > 0 && (
          <div className="chat__list">
            {messages.map((m) => (
              <Bubble key={m.id} message={m} onRetry={() => retry(m)} />
            ))}
            <div ref={endRef} />
          </div>
        )}
      </div>
      <form className={`chat-input ${locked ? 'chat-input--disabled' : ''}`} onSubmit={submit}>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder={locked ? t('chat.disabled') : t('chat.placeholder')} disabled={locked} aria-label={t('chat.placeholder')} />
        <button type="submit" disabled={locked || !text.trim()} aria-label={t('chat.send')}>
          <ArrowUp size={18} weight="bold" />
        </button>
      </form>
    </main>
  )
}

export function ChatGiver() {
  return <Thread thread="giver" />
}

export function ChatRecipient() {
  return <Thread thread="recipient" />
}
