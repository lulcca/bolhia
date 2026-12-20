// Production on Railway, as code: what runs, how it's built, and how the pieces find each other.
// Preview with `railway config plan`, apply with `railway config apply` (Railway doesn't read this
// file on deploys; pushing to main only redeploys the code).
//
// Values like '${{agent.RAILWAY_PUBLIC_DOMAIN}}' are Railway references: Railway fills them in when
// the service starts. preserve() marks a secret: the file says it exists, and its value is set in
// Railway's dashboard, so no key is ever written here.
import { defineRailway, github, postgres, preserve, redis, service } from 'railway/iac'

const REPO = 'lulcca/bolhia'

export default defineRailway((_context, project) => {
  // Railway's Postgres image comes with pgvector, which migration 0001 turns on.
  const db = postgres('postgres')
  // The per-visitor message counters (rate limit).
  const cache = redis('redis')

  // Python service: the chat, the widget files and indexing.
  const agent = service('agent', {
    source: github(REPO, { branch: 'main' }),
    rootDirectory: '/agent',
    build: { builder: 'DOCKERFILE', dockerfilePath: 'Dockerfile', watchPatterns: ['/agent/**'] },
    healthcheck: '/health',
    env: {
      PORT: '8000',
      DATABASE_URL: db.env.DATABASE_URL,
      REDIS_URL: cache.env.REDIS_URL,
      // The Playground may always show the chat.
      PLATFORM_URL: 'https://${{platform.RAILWAY_PUBLIC_DOMAIN}}',
      // Railway's proxy puts the visitor's IP here (see client_ip_header in app/config.py).
      CLIENT_IP_HEADER: 'X-Real-IP',
      LANGFUSE_ENVIRONMENT: 'production',
      LANGFUSE_BASE_URL: preserve(),
      OPENAI_API_KEY: preserve(),
      NUXT_INTERNAL_API_SECRET: preserve(),
      LANGFUSE_PUBLIC_KEY: preserve(),
      LANGFUSE_SECRET_KEY: preserve()
    }
  })

  // Nuxt: the landing page, the dashboard and its API. Built from the repo root (pnpm workspace).
  const platform = service('platform', {
    source: github(REPO, { branch: 'main' }),
    build: {
      builder: 'DOCKERFILE',
      dockerfilePath: 'platform/Dockerfile',
      watchPatterns: ['/platform/**', '/pnpm-lock.yaml']
    },
    // Before a new version takes traffic. If a migration fails, the old version keeps running.
    preDeploy: 'node .output/migrate.mjs',
    healthcheck: '/',
    env: {
      PORT: '3000',
      DATABASE_URL: db.env.DATABASE_URL,
      // Server to server, over Railway's private network: never leaves Railway.
      NUXT_AGENT_SERVICE_URL: 'http://${{agent.RAILWAY_PRIVATE_DOMAIN}}:8000',
      NUXT_INTERNAL_API_SECRET: agent.env.NUXT_INTERNAL_API_SECRET,
      NUXT_PUBLIC_WIDGET_URL: 'https://${{agent.RAILWAY_PUBLIC_DOMAIN}}',
      NUXT_PUBLIC_SITE_URL: 'https://${{RAILWAY_PUBLIC_DOMAIN}}',
      NUXT_APP_SECRET: preserve(),
      NUXT_OAUTH_GITHUB_CLIENT_ID: preserve(),
      NUXT_OAUTH_GITHUB_CLIENT_SECRET: preserve()
    }
  })

  return project('bolhia', { resources: [db, cache, agent, platform] })
})
