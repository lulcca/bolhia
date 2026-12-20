import { defineEventHandler } from 'nuxt/server'

// The list of public pages for search engines. Today that's only the landing page.
export default defineEventHandler((event) => {
  const { siteUrl } = useRuntimeConfig(event).public
  const body = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>${siteUrl}/</loc></url>
</urlset>
`
  return new Response(body, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } })
})
