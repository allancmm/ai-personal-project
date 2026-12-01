import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import { apiRequest } from '../../lib/api-client'

export const IntentSchema = z.enum([
  'book_service',
  'service_status',
  'pricing_question',
  'complaint',
  'sales_inquiry',
  'other',
])

export type Intent = z.infer<typeof IntentSchema>

export const INTENT_LABELS: Record<Intent, string> = {
  book_service: 'Book service',
  service_status: 'Service status',
  pricing_question: 'Pricing question',
  complaint: 'Complaint',
  sales_inquiry: 'Sales inquiry',
  other: 'Other',
}

export const TriagedMessageSchema = z.object({
  id: z.number(),
  message: z.string(),
  customer_name: z.string().nullable(),
  intent: IntentSchema,
  is_heat_case: z.boolean(),
  suggested_reply: z.string(),
  created_at: z.string(),
})

export interface TriagedMessage extends z.infer<typeof TriagedMessageSchema> {}

const TriagedMessageListSchema = z.object({ items: z.array(TriagedMessageSchema) })

export interface TriageInput {
  message: string
  customerName: string
}

export const messageTriageKeys = {
  all: ['messages'] as const,
  list: () => [...messageTriageKeys.all, 'list'] as const,
}

export const useTriagedMessages = () =>
  useQuery({
    queryKey: messageTriageKeys.list(),
    queryFn: () => apiRequest('/api/messages', TriagedMessageListSchema),
    select: data => data.items,
  })

export const useTriageMessage = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ message, customerName }: TriageInput) =>
      apiRequest('/api/messages/triage', TriagedMessageSchema, {
        method: 'POST',
        body: JSON.stringify({ message, customer_name: customerName.trim() || null }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: messageTriageKeys.list() }),
  })
}
