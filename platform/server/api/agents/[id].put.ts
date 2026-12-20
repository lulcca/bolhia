import { eq } from 'drizzle-orm'
import { defineEventHandler, readValidatedBody } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const agent = await findOwnAgent(event, user.id)
  const data = await readValidatedBody(event, agentSchema)

  const [updated] = await db.update(agents).set(data).where(eq(agents.id, agent.id)).returning()
  return updated!
})
