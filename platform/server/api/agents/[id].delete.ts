import { eq } from 'drizzle-orm'
import { defineEventHandler, setResponseStatus } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const agent = await findOwnAgent(event, user.id)

  // Deleting the agent also deletes its usage and leads (on delete cascade).
  await db.delete(agents).where(eq(agents.id, agent.id))
  setResponseStatus(event, 204)
  return null
})
