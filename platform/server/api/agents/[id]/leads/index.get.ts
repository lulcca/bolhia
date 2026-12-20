import { desc, eq } from 'drizzle-orm'
import { defineEventHandler } from 'nuxt/server'
import { db } from '../../../../db'
import { leads } from '../../../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)
  // Checks the agent belongs to the logged-in user (404 otherwise) before reading its leads.
  const agent = await findOwnAgent(event, user.id)

  return db
    .select({
      id: leads.id,
      name: leads.name,
      contact: leads.contact,
      question: leads.question,
      createdAt: leads.createdAt
    })
    .from(leads)
    .where(eq(leads.agentId, agent.id))
    .orderBy(desc(leads.createdAt))
})
