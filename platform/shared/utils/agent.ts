import { z } from 'zod'

export const MODEL_PROVIDERS = [
  { value: 'openai', label: 'OpenAI', available: true },
  { value: 'anthropic', label: 'Anthropic (coming soon)', available: false },
  { value: 'google', label: 'Google (coming soon)', available: false }
] as const

// OpenAI chat models known to Pydantic AI (see pydantic_ai.models.KnownModelName).
export const OPENAI_MODELS = [
  'gpt-6.3-astra',
  'gpt-6.2-astra',
  'gpt-6.2-sol',
  'gpt-6.1-sol',
  'gpt-6.1-terra',
  'gpt-6-astra',
  'gpt-6-luna'
] as const

// Accepts "https://www.store.com/", "store.com" or "localhost:3000" and keeps only the host: "www.store.com".
const domain = z
  .string()
  .trim()
  .toLowerCase()
  .transform(value => value.replace(/^https?:\/\//, '').replace(/\/.*$/, ''))
  .pipe(z.string().regex(/^(localhost|[a-z0-9-]+(\.[a-z0-9-]+)+)(:\d+)?$/, 'Invalid domain'))

/** Validation used by the form (client) and the API (server): one rule, both sides. */
export const agentSchema = z.object({
  name: z.string().trim().min(1, 'Give your agent a name').max(80),
  instructions: z.string().max(4_000).default(''),
  documentation: z.string().max(500_000).default(''),
  allowedDomains: z.array(domain).max(20).default([]),
  // Only enabled providers pass: "coming soon" ones are rejected here too.
  modelProvider: z.literal('openai'),
  modelName: z.enum(OPENAI_MODELS, 'Choose a model'),
  monthlyTokenLimit: z.number().int().min(1_000).max(100_000_000),
  visitorMessagesPerMinute: z.number().int().min(1).max(120),
  // Paused: the agent service hides the bubble and refuses chats.
  status: z.enum(['active', 'paused']).default('active'),
  // Only #rrggbb: it goes into the chat page's CSS, so nothing else may get through.
  color: z.string().trim().toLowerCase().regex(/^#[0-9a-f]{6}$/, 'Use a color like #ec4899').default('#ec4899')
})

export type AgentInput = z.input<typeof agentSchema>
export type AgentData = z.output<typeof agentSchema>
