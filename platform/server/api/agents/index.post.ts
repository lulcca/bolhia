import { eq } from 'drizzle-orm'
import { createError, defineEventHandler, readValidatedBody, setResponseStatus } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const data = await readValidatedBody(event, agentSchema)

  // The owner comes from the session, never from the request body.
  const [agent] = await db.insert(agents).values({ ...data, ownerId: user.id }).returning()

  try {
    await indexAgentDocumentation(agent!.id)
  } catch {
    // Creating is all or nothing: an agent without chunks would answer "I don't know" to everything,
    // and the owner, still on the form, would create a duplicate by trying again.
    await db.delete(agents).where(eq(agents.id, agent!.id))
    throw createError({
      status: 502,
      message: "The documentation couldn't be indexed, so the agent wasn't created. Please try again."
    })
  }

  setResponseStatus(event, 201)
  return agent!
})
