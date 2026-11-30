import { ApiError } from './client'

/** One readable line for an error shown to the user. */
export function errorText(e: unknown): string {
  if (e instanceof ApiError) {
    return e.details.length > 0 ? `${e.message}: ${e.details.join('; ')}` : e.message
  }
  return 'Something went wrong'
}