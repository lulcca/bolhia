import { desc, eq } from 'drizzle-orm'
import { defineEventHandler } from 'nuxt/server'
import { db } from '../../db'
import { agents } from '../../db/schema'

export default defineEventHandler(async (event) => {
  const { user } = await requireUserSession(event)

  return db
    .select({
      id: agents.id,
      name: agents.name,
      status: agents.status,
      modelName: agents.modelName,
      updatedAt: agents.updatedAt
    })
    .from(agents)
    .where(eq(agents.ownerId, user.id))
    .orderBy(desc(agents.updatedAt))
})
