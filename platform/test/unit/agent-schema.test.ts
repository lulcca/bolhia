import { describe, expect, it } from 'vitest'
import { agentSchema } from '../../shared/utils/agent'

const valid = {
  name: 'Support',
  modelProvider: 'openai',
  modelName: 'gpt-6.2-sol',
  monthlyTokenLimit: 1_000_000,
  visitorMessagesPerMinute: 10
}

describe('agentSchema', () => {
  it('keeps only the host of allowed domains', () => {
    const result = agentSchema.parse({
      ...valid,
      allowedDomains: ['https://www.Store.com/contact', 'store.co.uk', 'localhost:3000']
    })

    expect(result.allowedDomains).toEqual(['www.store.com', 'store.co.uk', 'localhost:3000'])
  })

  it('rejects invalid domains', () => {
    expect(agentSchema.safeParse({ ...valid, allowedDomains: ['not a domain'] }).success).toBe(false)
  })

  it('rejects providers that are still "coming soon"', () => {
    expect(agentSchema.safeParse({ ...valid, modelProvider: 'anthropic' }).success).toBe(false)
  })

  it('defaults instructions, documentation and domains to empty', () => {
    const result = agentSchema.parse(valid)

    expect(result).toMatchObject({ instructions: '', documentation: '', allowedDomains: [] })
  })
})
