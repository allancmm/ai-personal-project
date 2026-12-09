import { useEffect, useState } from 'react'
import { INTENT_LABELS, type Intent, type TriagedMessage, useTriagedMessages } from './api'

const INTENT_TAG_CLASSES: Record<Intent, string> = {
  book_service: 'bg-tag-yellow text-ink',
  service_status: 'bg-tag-blue text-white',
  pricing_question: 'bg-tag-green text-white',
  complaint: 'bg-tag-orange text-ink',
  sales_inquiry: 'bg-tag-violet text-white',
  other: 'bg-rule text-ink',
}

const receivedAtFormat = new Intl.DateTimeFormat(undefined, {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

const byHeatThenNewest = (a: TriagedMessage, b: TriagedMessage) => {
  if (a.is_heat_case !== b.is_heat_case) return a.is_heat_case ? -1 : 1
  return b.created_at.localeCompare(a.created_at)
}

export const TriagedMessageList = () => {
  const messages = useTriagedMessages()

  if (messages.isPending) return <p className='py-6 text-sm text-graphite'>Loading messages…</p>

  if (messages.isError) {
    return (
      <div
        role='alert'
        className='flex flex-wrap items-center gap-3 border-l-4 border-safety bg-safety-wash px-3 py-2 text-sm'
      >
        <span>Could not load messages: {messages.error.message}</span>
        <button type='button' onClick={() => messages.refetch()} className='font-semibold underline underline-offset-2'>
          Try again
        </button>
      </div>
    )
  }

  if (messages.data.length === 0) {
    return <p className='py-6 text-[0.95rem] text-graphite'>No messages yet. Triage one to see it here.</p>
  }

  return (
    <ul className='flex flex-col divide-y divide-rule'>
      {messages.data.toSorted(byHeatThenNewest).map(message => (
        <TriagedMessageRow key={message.id} message={message} />
      ))}
    </ul>
  )
}

interface KeyTagProps {
  label: string
  className: string
}

const KeyTag = ({ label, className }: KeyTagProps) => (
  <span className={`key-tag inline-block py-0.5 pr-2.5 pl-5 font-display text-sm font-semibold ${className}`}>
    {label}
  </span>
)

interface TriagedMessageRowProps {
  message: TriagedMessage
}

const TriagedMessageRow = ({ message }: TriagedMessageRowProps) => (
  <li className={`flex flex-col gap-4 py-5 ${message.is_heat_case ? 'border-l-4 border-l-safety pl-4' : ''}`}>
    <div className='flex flex-wrap items-center gap-x-3 gap-y-2'>
      {message.is_heat_case ? <KeyTag label='Heat case' className='bg-safety text-white' /> : null}
      <KeyTag label={INTENT_LABELS[message.intent]} className={INTENT_TAG_CLASSES[message.intent]} />
      <span className='font-display text-lg font-semibold'>{message.customer_name ?? 'Unknown client'}</span>
      <time dateTime={message.created_at} className='ml-auto text-sm text-graphite tabular-nums'>
        {receivedAtFormat.format(new Date(message.created_at))}
      </time>
    </div>
    <div className='grid gap-4 md:grid-cols-2 md:gap-6'>
      <p className='max-w-prose leading-relaxed'>{message.message}</p>
      <SuggestedReply reply={message.suggested_reply} />
    </div>
  </li>
)

interface SuggestedReplyProps {
  reply: string
}

const SuggestedReply = ({ reply }: SuggestedReplyProps) => {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'failed'>('idle')

  useEffect(() => {
    if (copyState === 'idle') return
    const timeout = setTimeout(() => setCopyState('idle'), 2000)
    return () => clearTimeout(timeout)
  }, [copyState])

  const copyReply = async () => {
    try {
      await navigator.clipboard.writeText(reply)
      setCopyState('copied')
    } catch {
      setCopyState('failed')
    }
  }

  return (
    <div className='flex flex-col gap-3 rounded-sm bg-white p-4'>
      <p className='text-sm font-semibold text-graphite'>Suggested reply</p>
      <p className='leading-relaxed'>{reply}</p>
      <div className='flex items-center gap-3'>
        <button
          type='button'
          onClick={copyReply}
          className='rounded-sm border border-ink px-3 py-1 font-display text-sm font-semibold hover:bg-ink hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink'
        >
          Copy reply
        </button>
        <span role='status' className='text-sm text-graphite'>
          {copyState === 'copied' ? 'Copied' : null}
          {copyState === 'failed' ? 'Could not copy. Select the text instead.' : null}
        </span>
      </div>
    </div>
  )
}
