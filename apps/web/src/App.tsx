import { QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { MessageTriagePage } from './features/message-triage/MessageTriagePage'
import { createQueryClient } from './lib/query-client'

export const App = () => {
  const [queryClient] = useState(createQueryClient)

  return (
    <QueryClientProvider client={queryClient}>
      <MessageTriagePage />
    </QueryClientProvider>
  )
}
