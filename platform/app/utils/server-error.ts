/** The `message` a server route sent with its error (e.g. createError({ message })), if any. */
export function serverErrorMessage(error: unknown): string | undefined {
  return (error as { data?: { message?: string } })?.data?.message
}
