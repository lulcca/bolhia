import { and, eq } from 'drizzle-orm'
import { createError, defineEventHandler, getRouterParam, setResponseStatus } from 'nuxt/server'
import { z } from 'zod'
import { db } from '../../../../db'
import { leads } from '../../../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  const agent = await findOwnAgent(event, user.id)

  const leadId = z.uuid().safeParse(getRouterParam(event, 'leadId'))
  if (!leadId.success) {
    throw createError({ status: 404, message: 'Lead not found' })
  }

  // Filtering by agent too means a lead from another agent can't be deleted through this URL.
  const deleted = await db
    .delete(leads)
    .where(and(eq(leads.id, leadId.data), eq(leads.agentId, agent.id)))
    .returning({ id: leads.id })
  if (!deleted.length) {
    throw createError({ status: 404, message: 'Lead not found' })
  }

  setResponseStatus(event, 204)
})
