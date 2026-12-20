import { defineEventHandler, readValidatedBody, setResponseStatus } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const data = await readValidatedBody(event, agentSchema)

  // The owner comes from the session, never from the request body.
  const [agent] = await db.insert(agents).values({ ...data, ownerId: user.id }).returning()

  setResponseStatus(event, 201)
  return agent!
})
