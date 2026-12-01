import { z } from 'zod'

const ErrorBodySchema = z.object({ error: z.string(), message: z.string().optional() })

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

/** Calls the Flask API (proxied under `/api` in dev) and parses the response with `schema`. */
export const apiRequest = async <Schema extends z.ZodType>(
  path: string,
  schema: Schema,
  init?: RequestInit,
): Promise<z.output<Schema>> => {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  const body: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    const parsed = ErrorBodySchema.safeParse(body)
    const code = parsed.data?.error ?? 'unknown_error'
    const message = parsed.data?.message ?? `Request failed with status ${response.status}`
    throw new ApiError(response.status, code, message)
  }

  return schema.parse(body)
}
