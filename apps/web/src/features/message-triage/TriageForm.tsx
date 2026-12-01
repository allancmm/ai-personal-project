import { type FormEvent, useId, useState } from 'react'
import { useTriageMessage } from './api'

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
    <form onSubmit={handleSubmit} className='flex flex-col gap-4 rounded-lg border border-slate-200 p-5'>
      <div className='flex flex-col gap-1.5'>
        <label htmlFor={customerNameId} className='text-sm font-medium'>
          Customer name
        </label>
        <input
          id={customerNameId}
          value={customerName}
          onChange={event => setCustomerName(event.target.value)}
          placeholder='Optional'
          className='rounded-md border border-slate-300 px-3 py-2 text-sm'
        />
      </div>
      <div className='flex flex-col gap-1.5'>
        <label htmlFor={messageId} className='text-sm font-medium'>
          Message
        </label>
        <textarea
          id={messageId}
          value={message}
          onChange={event => setMessage(event.target.value)}
          rows={4}
          placeholder='Hi, my check engine light came back on again after last week’s visit…'
          className='rounded-md border border-slate-300 px-3 py-2 text-sm'
        />
      </div>
      {triage.isError ? (
        <p role='alert' className='text-sm text-red-700'>
          {triage.error.message}
        </p>
      ) : null}
      <button
        type='submit'
        disabled={triage.isPending || !message.trim()}
        className='self-start rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50'
      >
        {triage.isPending ? 'Triaging…' : 'Triage message'}
      </button>
    </form>
  )
}
