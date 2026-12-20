import { defineEventHandler } from 'nuxt/server'

// Tells search engines what to crawl: the landing page yes, the logged-in app no.
// A route (not a file in public/) because the sitemap line needs the real site address.
export default defineEventHandler((event) => {
  const { siteUrl } = useRuntimeConfig(event).public
  const body = [
    'User-agent: *',
    'Disallow: /agents',
    'Disallow: /login',
    'Disallow: /auth/',
    'Disallow: /api/',
    '',
    `Sitemap: ${siteUrl}/sitemap.xml`,
    ''
  ].join('\n')
  // A standard Web Response: the body plus its content type.
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } })
})
