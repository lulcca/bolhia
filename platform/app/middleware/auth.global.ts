// The whole platform requires login, except the landing page and the login page.
export default defineNuxtRouteMiddleware((to) => {
  const { loggedIn } = useUserSession()

  if (to.path === '/') return
  if (to.path === '/login') {
    return loggedIn.value ? navigateTo('/agents') : undefined
  }
  if (!loggedIn.value) {
    return navigateTo('/login')
  }
})
