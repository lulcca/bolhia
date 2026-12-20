import { describe, expect, it, vi } from 'vitest'
import { mountSuspended, registerEndpoint } from '@nuxt/test-utils/runtime'
import { defineComponent, h } from 'vue'
import { UApp } from '#components'
import AgentLeads from '~/components/AgentLeads.vue'

// Wrapped in UApp, like in app.vue: it provides what tooltips and toasts need.
const mountLeads = (agentId: string) =>
  mountSuspended(defineComponent({ render: () => h(UApp, null, () => h(AgentLeads, { agentId })) }))

const withLeads = '11111111-1111-4111-8111-111111111111'
const withManyLeads = '33333333-3333-4333-8333-333333333333'
const withoutLeads = '22222222-2222-4222-8222-222222222222'
// Its own agent: components mounted by other tests share useFetch's cache for the same URL.
const forDone = '44444444-4444-4444-8444-444444444444'

const lead = (n: number, contact = `visitor${n}@example.com`) => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  name: `Visitor ${n}`,
  contact,
  question: `Question number ${n}?`,
  createdAt: '2026-12-20T07:40:00.000Z'
})

registerEndpoint(`/api/agents/${withLeads}/leads`, () => [
  { ...lead(1, 'ana@example.com'), name: 'Ana', question: 'Do you sell birthday cakes with my photo printed on them?' },
  { ...lead(2, '+1 555 123 4567'), name: null }
])
registerEndpoint(`/api/agents/${withManyLeads}/leads`, () => Array.from({ length: 13 }, (_, i) => lead(i + 1)))
registerEndpoint(`/api/agents/${withoutLeads}/leads`, () => [])
registerEndpoint(`/api/agents/${forDone}/leads`, () => [{ ...lead(1, 'ana@example.com'), name: 'Ana' }, lead(2)])

const deleted: string[] = []
registerEndpoint(`/api/agents/${forDone}/leads/${lead(1).id}`, {
  method: 'DELETE',
  handler: () => {
    deleted.push(lead(1).id)
    return null
  }
})

const rows = (wrapper: Awaited<ReturnType<typeof mountLeads>>) => wrapper.findAll('tbody tr')

describe('AgentLeads', () => {
  it('lists each lead with its contact and question', async () => {
    const wrapper = await mountLeads(withLeads)

    await vi.waitFor(() => expect(wrapper.text()).toContain('ana@example.com'))
    expect(wrapper.text()).toContain('Do you sell birthday cakes with my photo printed on them?')
    // Emails become a link to write to the visitor; phone numbers stay plain text.
    expect(wrapper.find('a[href="mailto:ana@example.com"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('+1 555 123 4567')
  })

  it('shows 10 leads per page', async () => {
    const wrapper = await mountLeads(withManyLeads)

    await vi.waitFor(() => expect(rows(wrapper)).toHaveLength(10))
    expect(wrapper.text()).toContain('visitor10@example.com')
    expect(wrapper.text()).not.toContain('visitor11@example.com')

    await wrapper.find('button[aria-label="Page 2"]').trigger('click')

    await vi.waitFor(() => expect(rows(wrapper)).toHaveLength(3))
    expect(wrapper.text()).toContain('visitor13@example.com')
  })

  it('removes a lead marked as done, after confirming', async () => {
    const wrapper = await mountLeads(forDone)
    await vi.waitFor(() => expect(rows(wrapper)).toHaveLength(2))

    await wrapper.find('button[aria-label="Mark lead ana@example.com as done"]').trigger('click')
    // The confirmation modal is rendered outside the component, at the end of <body>.
    const confirm = await vi.waitFor(() => {
      const button = [...document.body.querySelectorAll('button')].find(b => b.textContent?.trim() === 'Mark as done')
      if (!button) throw new Error('confirmation not open yet')
      return button
    })
    confirm.click()

    await vi.waitFor(() => expect(rows(wrapper)).toHaveLength(1))
    expect(deleted).toEqual([lead(1).id])
    expect(wrapper.text()).not.toContain('ana@example.com')
  })

  it('explains where leads come from when there are none', async () => {
    const wrapper = await mountLeads(withoutLeads)

    await vi.waitFor(() => expect(wrapper.text()).toContain('No leads yet'))
  })
})
