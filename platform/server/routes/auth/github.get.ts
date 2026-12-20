import { sendRedirect } from 'nuxt/server'

// GitHub callback: http://localhost:3000/auth/github
export default defineOAuthGitHubEventHandler({
  config: { emailRequired: true },
  async onSuccess(event, { user: profile }) {
    const user = await upsertGitHubUser(profile)

    await setUserSession(event, {
      user: { id: user.id, name: user.name, email: user.email, avatarUrl: user.avatarUrl }
    })
    return sendRedirect(event, '/agents')
  },
  onError(event, error) {
    console.error('GitHub login failed:', error)
    return sendRedirect(event, '/login?error=github')
  }
})
