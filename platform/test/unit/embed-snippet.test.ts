import { describe, expect, it } from 'vitest'
import { buildEmbedSnippet } from '../../app/utils/embed-snippet'

describe('buildEmbedSnippet', () => {
  it('builds the script tag with the agent public ID', () => {
    const snippet = buildEmbedSnippet('agt_123', 'https://widget.agent-bubble.dev')

    expect(snippet).toBe(
      '<script src="https://widget.agent-bubble.dev/widget.js" data-agent-id="agt_123" async></script>'
    )
  })

  it('does not double the slash when the base URL ends with /', () => {
    const snippet = buildEmbedSnippet('agt_123', 'http://localhost:8000/')

    expect(snippet).toContain('src="http://localhost:8000/widget.js"')
  })
})
