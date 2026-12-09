import { type FormEvent, useId, useState } from 'react'
import { useTriageMessage } from './api'

const fieldClassName =
  'w-full rounded-sm border border-rule bg-white px-3 py-2 text-[0.95rem] text-ink placeholder:text-graphite/70 focus:border-ink focus:outline-2 focus:outline-offset-1 focus:outline-ink'

export const TriageForm = () => {
  const messageId = useId()
  const customerNameId = useId()
  const [message, setMessage] = useState('')
  const [customerName, setCustomerName] = useState('')
  const triage = useTriageMessage()

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!message.trim()) return
    triage.mutate({ message, customerName }, { onSuccess: () => setMessage('') })
  }

  return (
    <form onSubmit={handleSubmit} className='flex flex-col gap-5 border-t-2 border-ink pt-5'>
      <h2 className='font-display text-lg font-semibold'>New text from a client</h2>
      <div className='flex flex-col gap-1.5'>
        <label htmlFor={customerNameId} className='text-sm font-semibold'>
          Client name
        </label>
        <input
          id={customerNameId}
          value={customerName}
          onChange={event => setCustomerName(event.target.value)}
          placeholder='Optional'
          className={fieldClassName}
        />
      </div>
      <div className='flex flex-col gap-1.5'>
        <label htmlFor={messageId} className='text-sm font-semibold'>
          Message
        </label>
        <textarea
          id={messageId}
          value={message}
          onChange={event => setMessage(event.target.value)}
          rows={6}
          placeholder='Hi, my check engine light came back on again after last week’s visit…'
          className={`${fieldClassName} resize-y leading-relaxed`}
        />
      </div>
      {triage.isError ? (
        <p role='alert' className='border-l-4 border-safety bg-safety-wash px-3 py-2 text-sm text-ink'>
          {triage.error.message}
        </p>
      ) : null}
      <button
        type='submit'
        disabled={triage.isPending || !message.trim()}
        className='rounded-sm bg-ink px-4 py-2.5 font-display text-base font-semibold text-white transition-colors hover:bg-ink/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:bg-graphite/50'
      >
        {triage.isPending ? 'Triaging…' : 'Triage message'}
      </button>
    </form>
  )
}
