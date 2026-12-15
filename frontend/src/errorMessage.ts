/** What to show for something thrown: JavaScript lets code throw any value, not only an Error. */
export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}
