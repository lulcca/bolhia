import { bigint, index, integer, pgEnum, pgTable, text, timestamp, uuid } from 'drizzle-orm/pg-core'
import { generatePublicId } from '../../shared/utils/public-id'

// Only 'openai' is enabled on the platform; the others show as "coming soon".
export const modelProvider = pgEnum('model_provider', ['openai', 'anthropic', 'google'])
export const agentStatus = pgEnum('agent_status', ['active', 'paused'])

const timestamps = {
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  updatedAt: timestamp('updated_at', { withTimezone: true })
    .notNull()
    .defaultNow()
    .$onUpdate(() => new Date())
}

// Platform users. Login is GitHub-only, so we never store passwords.
export const users = pgTable('users', {
  id: uuid('id').primaryKey().defaultRandom(),
  // GitHub's numeric ID never changes (username and email can).
  githubId: bigint('github_id', { mode: 'number' }).notNull().unique(),
  email: text('email'),
  name: text('name'),
  avatarUrl: text('avatar_url'),
  ...timestamps
})

// Agent configuration: changes rarely.
export const agents = pgTable(
  'agents',
  {
    id: uuid('id').primaryKey().defaultRandom(),
    ownerId: uuid('owner_id')
      .notNull()
      .references(() => users.id, { onDelete: 'cascade' }),
    // Goes in the site script. Public on purpose: never expose the internal `id`.
    publicId: text('public_id').notNull().unique().$defaultFn(generatePublicId),
    name: text('name').notNull(),
    // The bot's personality and tone.
    instructions: text('instructions').notNull().default(''),
    // Documentation pasted by the owner. RAG chunks will live in their own table.
    documentation: text('documentation').notNull().default(''),
    // Sites where the chat bubble may appear (becomes the iframe's frame-ancestors).
    allowedDomains: text('allowed_domains').array().notNull().default([]),
    modelProvider: modelProvider('model_provider').notNull().default('openai'),
    modelName: text('model_name').notNull(),
    status: agentStatus('status').notNull().default('active'),
    // Usage limits: the layer that actually caps the bill.
    monthlyTokenLimit: integer('monthly_token_limit').notNull().default(1_000_000),
    visitorMessagesPerMinute: integer('visitor_messages_per_minute').notNull().default(10),
    ...timestamps
  },
  // Postgres doesn't index foreign keys automatically; the platform lists agents by owner.
  table => [index('agents_owner_id_idx').on(table.ownerId)]
)

// One row per agent reply: append-only (written by the Python service).
// Monthly usage is a date-filtered sum, and the index keeps that sum fast.
export const usageEvents = pgTable(
  'usage_events',
  {
    id: bigint('id', { mode: 'number' }).primaryKey().generatedAlwaysAsIdentity(),
    agentId: uuid('agent_id')
      .notNull()
      .references(() => agents.id, { onDelete: 'cascade' }),
    // The agent's model can change, so we store which one actually answered.
    modelName: text('model_name').notNull(),
    inputTokens: integer('input_tokens').notNull(),
    outputTokens: integer('output_tokens').notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow()
  },
  table => [index('usage_events_agent_id_created_at_idx').on(table.agentId, table.createdAt)]
)

// A visitor who left their contact when the agent couldn't answer (written by the Python service).
export const leads = pgTable(
  'leads',
  {
    id: uuid('id').primaryKey().defaultRandom(),
    agentId: uuid('agent_id')
      .notNull()
      .references(() => agents.id, { onDelete: 'cascade' }),
    name: text('name'),
    contact: text('contact').notNull(),
    // The unanswered question: shows the owner what's missing from the docs.
    question: text('question').notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow()
  },
  table => [index('leads_agent_id_created_at_idx').on(table.agentId, table.createdAt)]
)
