import { and, eq } from 'drizzle-orm'
import { createError, getRouterParam, type RequestEvent } from 'nuxt/server'
import { z } from 'zod'
import { db } from '../db'
import { agents } from '../db/schema'

/**
 * Finds one of the logged-in user's agents by the `id` in the URL.
 * The owner filter is part of the query itself: someone else's agent is treated as nonexistent (404).
 */
export async function findOwnAgent(event: RequestEvent, ownerId: string) {
  const id = z.uuid().safeParse(getRouterParam(event, 'id'))
  if (!id.success) {
    throw createError({ status: 404, message: 'Agent not found' })
  }

  const agent = await db.query.agents.findFirst({
    where: and(eq(agents.id, id.data), eq(agents.ownerId, ownerId))
  })
  if (!agent) {
    throw createError({ status: 404, message: 'Agent not found' })
  }
  return agent
}
