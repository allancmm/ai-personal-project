import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createQueryClient } from '../../lib/query-client'
import type { TriagedMessage } from './api'
import { MessageTriagePage } from './MessageTriagePage'

const jsonResponse = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** Stands in for the Flask API: stores what is triaged and reviewed, and lists it back. */
const fakeApi = (triageStatus = 201) => {
  let stored: TriagedMessage[] = []

  return vi.fn(async (path: string, init?: RequestInit) => {
    if (path === '/api/messages') return jsonResponse({ items: stored })
    const reviewPath = path.match(/^\/api\/messages\/(\d+)\/review$/)
    if (init?.method === 'PATCH' && reviewPath) {
      const messageId = Number(reviewPath[1])
      const body = JSON.parse(String(init.body))
      const reviewed = stored.find(message => message.id === messageId)
      if (!reviewed) return jsonResponse({ error: 'Not Found', message: `Message ${messageId} does not exist.` }, 404)
      stored = stored.map(message => {
        if (message.id !== messageId) return message
        return {
          ...message,
          review: {
            intent: body.intent,
            is_heat_case: body.is_heat_case,
            sent_reply: body.sent_reply.trim(),
            reviewed_at: '2026-12-01T12:05:00Z',
            intent_corrected: body.intent !== message.intent,
            heat_case_corrected: body.is_heat_case !== message.is_heat_case,
            reply_edited: body.sent_reply.trim() !== message.suggested_reply.trim(),
          },
        }
      })
      return jsonResponse(stored.find(message => message.id === messageId))
    }
    if (triageStatus !== 201) {
      return jsonResponse({ error: 'llm_not_configured', message: 'ANTHROPIC_API_KEY is not set.' }, triageStatus)
    }
    const body = JSON.parse(String(init?.body))
    const triaged: TriagedMessage = {
      id: stored.length + 1,
      message: body.message,
      customer_name: body.customer_name,
      intent: 'complaint',
      is_heat_case: true,
      suggested_reply: 'I am sorry about this, Dana. I will call you within the hour.',
      created_at: '2026-12-01T12:00:00Z',
      review: null,
    }
    stored.unshift(triaged)
    return jsonResponse(triaged, 201)
  })
}

const renderPage = () =>
  render(
    <QueryClientProvider client={createQueryClient()}>
      <MessageTriagePage />
    </QueryClientProvider>,
  )

describe('MessageTriagePage', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows a triaged message in the list after submitting it', async () => {
    vi.stubGlobal('fetch', fakeApi())
    const user = userEvent.setup()
    renderPage()

    expect(await screen.findByText(/no messages yet/i)).toBeInTheDocument()

    await user.type(screen.getByLabelText('Client name'), 'Dana')
    await user.type(screen.getByLabelText('Message'), 'Third time my brakes squeal. I am done with you.')
    await user.click(screen.getByRole('button', { name: 'Triage message' }))

    expect(await screen.findByText('Third time my brakes squeal. I am done with you.')).toBeInTheDocument()
    expect(screen.getByText('Heat case')).toBeInTheDocument()
    expect(screen.getByText('Complaint', { selector: 'span' })).toBeInTheDocument()
    expect(screen.getByLabelText('Message')).toHaveValue('')
  })

  it('marks a reviewed reply as sent with the advisor corrections', async () => {
    vi.stubGlobal('fetch', fakeApi())
    const user = userEvent.setup()
    renderPage()

    await user.type(await screen.findByLabelText('Message'), 'Is my F-150 ready yet?')
    await user.click(screen.getByRole('button', { name: 'Triage message' }))

    const reply = await screen.findByLabelText('Reply to send')
    expect(screen.getByText('Needs review')).toBeInTheDocument()
    await user.clear(reply)
    await user.type(reply, 'Checking on your truck now, I will text you shortly.')
    await user.selectOptions(screen.getByLabelText('Intent'), 'Service status')
    await user.click(screen.getByLabelText('Flag as heat case'))
    await user.click(screen.getByRole('button', { name: 'Mark as sent' }))

    expect(await screen.findByText('Checking on your truck now, I will text you shortly.')).toBeInTheDocument()
    expect(screen.getByText('You corrected the intent (was Complaint), heat case, reply.')).toBeInTheDocument()
    expect(screen.getByText('Service status')).toBeInTheDocument()
    expect(screen.queryByText('Heat case')).not.toBeInTheDocument()
    expect(screen.queryByText('Needs review')).not.toBeInTheDocument()
  })

  it('shows the API error when triage fails', async () => {
    vi.stubGlobal('fetch', fakeApi(503))
    const user = userEvent.setup()
    renderPage()

    await user.type(screen.getByLabelText('Message'), 'Is my car ready?')
    await user.click(screen.getByRole('button', { name: 'Triage message' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('ANTHROPIC_API_KEY is not set.')
    expect(screen.getByLabelText('Message')).toHaveValue('Is my car ready?')
  })
})
