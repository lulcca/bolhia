import { describe, expect, it } from 'vitest'
import { mockNuxtImport, mountSuspended, registerEndpoint } from '@nuxt/test-utils/runtime'
import AgentPage from '~/pages/agents/[id]/index.vue'

const agent = {
  id: '6f1c3a52-1111-4f3e-9b55-1c2d3e4f5a6b',
  publicId: 'agt_0123456789abcdef',
  name: 'Store support',
  instructions: '',
  documentation: 'We deliver Monday through Saturday.',
  allowedDomains: ['store.com'],
  modelProvider: 'openai',
  modelName: 'gpt-6.2-sol',
  status: 'active',
  monthlyTokenLimit: 1_000_000,
  visitorMessagesPerMinute: 10
}

registerEndpoint(`/api/agents/${agent.id}`, () => agent)
registerEndpoint(`/api/agents/${agent.id}/leads`, () => [])

// Fake a logged-in user, otherwise the auth middleware redirects to /login.
mockNuxtImport('useUserSession', () => () => ({ loggedIn: ref(true), user: ref({ name: 'Lucca' }) }))

describe('Agent page', () => {
  it('shows the install script with the public ID', async () => {
    const wrapper = await mountSuspended(AgentPage, { route: `/agents/${agent.id}` })

    expect(wrapper.text()).toContain('Store support')
    expect(wrapper.text()).toContain('data-agent-id="agt_0123456789abcdef"')
  })

  it('has a Settings tab and a Leads tab', async () => {
    const wrapper = await mountSuspended(AgentPage, { route: `/agents/${agent.id}` })

    const tabs = wrapper.findAll('[role="tab"]').map(tab => tab.text())
    expect(tabs).toEqual(['Settings', 'Leads'])
  })

  it('opens the Playground in a new tab', async () => {
    const wrapper = await mountSuspended(AgentPage, { route: `/agents/${agent.id}` })

    const playground = wrapper.find(`a[href="/agents/${agent.id}/playground"]`)
    expect(playground.text()).toBe('Playground')
    expect(playground.attributes('target')).toBe('_blank')
  })
})
