import { describe, expect, it } from 'vitest'
import { flushPromises } from '@vue/test-utils'
import { mountSuspended } from '@nuxt/test-utils/runtime'
import AgentForm from '~/components/AgentForm.vue'

describe('AgentForm', () => {
  it('submits validated data with cleaned domains', async () => {
    const wrapper = await mountSuspended(AgentForm, {
      props: {
        submitLabel: 'Create agent',
        initial: { name: 'Support', allowedDomains: ['https://www.store.com/'] }
      }
    })

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const [[data]] = wrapper.emitted('submit') as [[AgentData]]
    expect(data).toMatchObject({
      name: 'Support',
      modelProvider: 'openai',
      allowedDomains: ['www.store.com'],
      monthlyTokenLimit: 1_000_000
    })
  })

  it('pauses the agent only when the form is saved', async () => {
    const wrapper = await mountSuspended(AgentForm, {
      props: { submitLabel: 'Save changes', initial: { name: 'Support', status: 'active' } }
    })

    await wrapper.find('[role="switch"]').trigger('click')
    expect(wrapper.text()).toContain('Paused')
    expect(wrapper.emitted('submit')).toBeUndefined()

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const [[data]] = wrapper.emitted('submit') as [[AgentData]]
    expect(data.status).toBe('paused')
  })

  it('does not submit without a name and shows the error', async () => {
    const wrapper = await mountSuspended(AgentForm, { props: { submitLabel: 'Create agent' } })

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.emitted('submit')).toBeUndefined()
    expect(wrapper.text()).toContain('Give your agent a name')
  })


  it('keeps a typed domain even without pressing Enter', async () => {
    const wrapper = await mountSuspended(AgentForm, {
      props: { submitLabel: 'Create agent', initial: { name: 'Support' } }
    })
    const input = wrapper.find('input[placeholder="mystore.com"]')

    await input.setValue('localhost')
    await input.trigger('blur')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    const [[data]] = wrapper.emitted('submit') as [[AgentData]]
    expect(data.allowedDomains).toEqual(['localhost'])
  })
})
