// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  app: {
    head: { title: 'agent-bubble', htmlAttrs: { lang: 'en' } }
  },
  modules: ['@nuxt/ui', '@nuxt/test-utils/module', 'nuxt-auth-utils'],
  css: ['~/assets/css/main.css'],
  runtimeConfig: {
    // Server-only: the Python agent service and the secret its internal routes require.
    agentServiceUrl: 'http://localhost:8000',
    internalApiSecret: '',
    public: {
      // Where the chat bubble script is served from (NUXT_PUBLIC_WIDGET_URL in production).
      widgetUrl: 'http://localhost:8000'
    }
  }
})
