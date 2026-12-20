import { describe, expect, it } from 'vitest'
import { generatePublicId } from '../../shared/utils/public-id'

describe('generatePublicId', () => {
  it('generates IDs as agt_ + 16 hex characters', () => {
    expect(generatePublicId()).toMatch(/^agt_[0-9a-f]{16}$/)
  })

  it('does not repeat IDs', () => {
    const ids = new Set(Array.from({ length: 1000 }, generatePublicId))

    expect(ids.size).toBe(1000)
  })
})
