import { eq } from 'drizzle-orm'
import { defineEventHandler, readValidatedBody } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const agent = await findOwnAgent(event, user.id)
  const data = await readValidatedBody(event, agentSchema)

  const [updated] = await db.update(agents).set(data).where(eq(agents.id, agent.id)).returning()
  // Always re-index, even if the documentation didn't change: if a previous save failed to index,
  // saving again fixes it. Embeddings for a whole documentation cost a fraction of a cent.
  await indexAgentDocumentation(agent.id)
  return updated!
})
