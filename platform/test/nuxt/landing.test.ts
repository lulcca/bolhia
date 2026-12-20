import { describe, expect, it } from 'vitest'
import { mockNuxtImport, mountSuspended } from '@nuxt/test-utils/runtime'
import LandingPage from '~/pages/index.vue'

const loggedIn = ref(false)
mockNuxtImport('useUserSession', () => () => ({ loggedIn, user: ref(null) }))

describe('Landing page', () => {
  it('explains the product and sends visitors to sign in', async () => {
    loggedIn.value = false
    const wrapper = await mountSuspended(LandingPage, { route: '/' })

    expect(wrapper.find('h1').text()).toBe('Your docs, answering your customers')
    expect(wrapper.text()).toContain('How it works')
    const signInLinks = wrapper.findAll('a[href="/login"]').map(link => link.text())
    expect(signInLinks).toContain('Get started')
  })

  it('sends signed-in owners to their agents', async () => {
    loggedIn.value = true
    const wrapper = await mountSuspended(LandingPage, { route: '/' })

    expect(wrapper.find('a[href="/login"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('Go to dashboard')
  })
})
