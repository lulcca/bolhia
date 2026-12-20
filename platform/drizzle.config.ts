import { defineConfig } from 'drizzle-kit'

// The .env lives at the monorepo root, shared with the Python service.
process.loadEnvFile('../.env')

export default defineConfig({
  dialect: 'postgresql',
  schema: './server/db/schema.ts',
  out: './server/db/migrations',
  dbCredentials: { url: process.env.DATABASE_URL! }
})
