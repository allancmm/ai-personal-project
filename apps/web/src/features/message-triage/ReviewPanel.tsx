import { type FormEvent, useEffect, useId, useState } from 'react'
import { INTENT_LABELS, IntentSchema, type Review, type TriagedMessage, useReviewMessage } from './api'

const fieldClassName =
  'rounded-sm border border-rule bg-white px-3 py-2 text-[0.95rem] text-ink focus:border-ink focus:outline-2 focus:outline-offset-1 focus:outline-ink'

const secondaryButtonClassName =
  'rounded-sm border border-ink px-3 py-1 font-display text-sm font-semibold hover:bg-ink hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink'

const sentAtFormat = new Intl.DateTimeFormat(undefined, {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

interface ReviewPanelProps {
  message: TriagedMessage
}

export const ReviewPanel = ({ message }: ReviewPanelProps) => {
  const [isEditing, setIsEditing] = useState(false)

  if (message.review && !isEditing) {
    return <SentReply message={message} review={message.review} onEdit={() => setIsEditing(true)} />
  }

  return (
    <ReviewForm
      message={message}
      onSaved={() => setIsEditing(false)}
      onCancel={message.review ? () => setIsEditing(false) : undefined}
    />
  )
}

interface ReviewFormProps {
  message: TriagedMessage
  onSaved: () => void
  onCancel?: () => void
}

const ReviewForm = ({ message, onSaved, onCancel }: ReviewFormProps) => {
  const replyId = useId()
  const intentId = useId()
  const current = message.review ?? message
  const [reply, setReply] = useState(message.review?.sent_reply ?? message.suggested_reply)
  const [intent, setIntent] = useState(current.intent)
  const [isHeatCase, setIsHeatCase] = useState(current.is_heat_case)
  const review = useReviewMessage()

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!reply.trim()) return
    review.mutate({ messageId: message.id, intent, isHeatCase, sentReply: reply }, { onSuccess: onSaved })
  }

  return (
    <form onSubmit={handleSubmit} className='flex flex-col gap-3 rounded-sm bg-white p-4'>
      <label htmlFor={replyId} className='text-sm font-semibold text-graphite'>
        Reply to send
      </label>
      <textarea
        id={replyId}
        value={reply}
        onChange={event => setReply(event.target.value)}
        rows={4}
        className={`${fieldClassName} w-full resize-y leading-relaxed`}
      />
      <div className='flex flex-wrap items-center gap-x-5 gap-y-2'>
        <div className='flex items-center gap-2'>
          <label htmlFor={intentId} className='text-sm font-semibold text-graphite'>
            Intent
          </label>
          <select
            id={intentId}
            value={intent}
            onChange={event => setIntent(IntentSchema.parse(event.target.value))}
            className={`${fieldClassName} py-1`}
          >
            {IntentSchema.options.map(option => (
              <option key={option} value={option}>
                {INTENT_LABELS[option]}
              </option>
            ))}
          </select>
        </div>
        <label className='flex items-center gap-2 text-sm font-semibold text-graphite'>
          <input
            type='checkbox'
            checked={isHeatCase}
            onChange={event => setIsHeatCase(event.target.checked)}
            className='size-4 accent-safety'
          />
          Flag as heat case
        </label>
      </div>
      {review.isError ? (
        <p role='alert' className='border-l-4 border-safety bg-safety-wash px-3 py-2 text-sm text-ink'>
          Could not save the review: {review.error.message}
        </p>
      ) : null}
      <div className='flex flex-wrap items-center gap-3'>
        <button
          type='submit'
          disabled={review.isPending || !reply.trim()}
          className='rounded-sm bg-ink px-3 py-1 font-display text-sm font-semibold text-white hover:bg-ink/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:bg-graphite/50'
        >
          {review.isPending ? 'Saving…' : 'Mark as sent'}
        </button>
        <CopyReplyButton reply={reply} />
        {onCancel ? (
          <button type='button' onClick={onCancel} className='text-sm font-semibold underline underline-offset-2'>
            Cancel
          </button>
        ) : null}
      </div>
    </form>
  )
}

interface SentReplyProps {
  message: TriagedMessage
  review: Review
  onEdit: () => void
}

const SentReply = ({ message, review, onEdit }: SentReplyProps) => {
  const corrections = [
    review.intent_corrected ? `intent (was ${INTENT_LABELS[message.intent]})` : null,
    review.heat_case_corrected ? 'heat case' : null,
    review.reply_edited ? 'reply' : null,
  ].filter(correction => correction !== null)

  return (
    <div className='flex flex-col gap-3 rounded-sm bg-white p-4'>
      <p className='flex flex-wrap items-baseline gap-x-2 text-sm font-semibold text-graphite'>
        Sent
        <time dateTime={review.reviewed_at} className='font-normal tabular-nums'>
          {sentAtFormat.format(new Date(review.reviewed_at))}
        </time>
      </p>
      <p className='leading-relaxed'>{review.sent_reply}</p>
      <p className='text-sm text-graphite'>
        {corrections.length > 0 ? `You corrected the ${corrections.join(', ')}.` : 'Sent as suggested.'}
      </p>
      <div className='flex flex-wrap items-center gap-3'>
        <CopyReplyButton reply={review.sent_reply} />
        <button type='button' onClick={onEdit} className='text-sm font-semibold underline underline-offset-2'>
          Edit review
        </button>
      </div>
    </div>
  )
}

interface CopyReplyButtonProps {
  reply: string
}

const CopyReplyButton = ({ reply }: CopyReplyButtonProps) => {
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
    <>
      <button type='button' onClick={copyReply} className={secondaryButtonClassName}>
        Copy reply
      </button>
      <span role='status' className='text-sm text-graphite'>
        {copyState === 'copied' ? 'Copied' : null}
        {copyState === 'failed' ? 'Could not copy. Select the text instead.' : null}
      </span>
    </>
  )
}
