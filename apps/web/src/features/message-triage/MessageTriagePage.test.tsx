import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createQueryClient } from '../../lib/query-client'
import type { TriagedMessage } from './api'
import { MessageTriagePage } from './MessageTriagePage'

const jsonResponse = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** Stands in for the Flask API: stores what is triaged and lists it back. */
const fakeApi = (triageStatus = 201) => {
  const stored: TriagedMessage[] = []

  return vi.fn(async (path: string, init?: RequestInit) => {
    if (path === '/api/messages') return jsonResponse({ items: stored })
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

    await user.type(screen.getByLabelText('Customer name'), 'Dana')
    await user.type(screen.getByLabelText('Message'), 'Third time my brakes squeal. I am done with you.')
    await user.click(screen.getByRole('button', { name: 'Triage message' }))

    expect(await screen.findByText('Third time my brakes squeal. I am done with you.')).toBeInTheDocument()
    expect(screen.getByText('Heat case')).toBeInTheDocument()
    expect(screen.getByText('Complaint')).toBeInTheDocument()
    expect(screen.getByLabelText('Message')).toHaveValue('')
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
