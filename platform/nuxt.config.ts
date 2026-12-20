// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  app: {
    head: {
      title: 'BolhIA',
      htmlAttrs: { lang: 'en' },
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }]
    }
  },
  modules: ['@nuxt/ui', '@nuxt/test-utils/module', 'nuxt-auth-utils'],
  css: ['~/assets/css/main.css'],
  // Our own SVGs as icons: app/assets/icons/logo.svg becomes i-bolhia-logo, like any Lucide icon.
  icon: {
    customCollections: [{ prefix: 'bolhia', dir: './app/assets/icons' }]
  },
  runtimeConfig: {
    // Server-only: the Python agent service and the secret its internal routes require.
    agentServiceUrl: 'http://localhost:8000',
    internalApiSecret: '',
    public: {
      // Where the chat bubble script is served from (NUXT_PUBLIC_WIDGET_URL in production).
      widgetUrl: 'http://localhost:8000',
      // The platform's public address (NUXT_PUBLIC_SITE_URL in production): canonical links and the sitemap.
      siteUrl: 'http://localhost:3000'
    }
  }
})
