import { INTENT_LABELS, type TriagedMessage, useTriagedMessages } from './api'

export const TriagedMessageList = () => {
  const messages = useTriagedMessages()

  if (messages.isPending) return <p className='text-sm text-slate-500'>Loading messages…</p>

  if (messages.isError) {
    return (
      <div role='alert' className='flex items-center gap-3 text-sm text-red-700'>
        <span>Could not load messages: {messages.error.message}</span>
        <button type='button' onClick={() => messages.refetch()} className='underline'>
          Try again
        </button>
      </div>
    )
  }

  if (messages.data.length === 0) {
    return <p className='text-sm text-slate-500'>No messages yet. Triage one above to see it here.</p>
  }

  return (
    <ul className='flex flex-col gap-3'>
      {messages.data.map(message => (
        <TriagedMessageCard key={message.id} message={message} />
      ))}
    </ul>
  )
}

interface TriagedMessageCardProps {
  message: TriagedMessage
}

const TriagedMessageCard = ({ message }: TriagedMessageCardProps) => (
  <li className='flex flex-col gap-3 rounded-lg border border-slate-200 p-4'>
    <div className='flex flex-wrap items-center gap-2 text-xs font-medium'>
      <span className='rounded-full bg-slate-100 px-2 py-0.5'>{INTENT_LABELS[message.intent]}</span>
      {message.is_heat_case ? (
        <span className='rounded-full bg-red-100 px-2 py-0.5 text-red-800'>Heat case</span>
      ) : null}
      <span className='text-slate-500'>{message.customer_name ?? 'Unknown customer'}</span>
    </div>
    <p className='text-sm'>{message.message}</p>
    <p className='border-l-2 border-slate-300 pl-3 text-sm text-slate-700'>{message.suggested_reply}</p>
  </li>
)
