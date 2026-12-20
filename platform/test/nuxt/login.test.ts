import { describe, expect, it } from 'vitest'
import { mountSuspended } from '@nuxt/test-utils/runtime'
import LoginPage from '~/pages/login.vue'

describe('Login page', () => {
  it('links to the GitHub login route', async () => {
    const wrapper = await mountSuspended(LoginPage)
    const button = wrapper.find('a[href="/auth/github"]')

    expect(button.exists()).toBe(true)
    expect(button.text()).toContain('Continue with GitHub')
  })

  it('shows a warning when login fails', async () => {
    const wrapper = await mountSuspended(LoginPage, { route: '/login?error=github' })

    expect(wrapper.text()).toContain("Couldn't sign in with GitHub")
  })
})
