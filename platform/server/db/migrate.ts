// Applies pending migrations in production: Railway runs it before each new version starts (its
// "pre-deploy command"). The Dockerfile bundles it into a single file, so the production image
// doesn't need drizzle-kit, a development tool. In development, `pnpm db:migrate` does this job.
import { drizzle } from 'drizzle-orm/postgres-js'
import { migrate } from 'drizzle-orm/postgres-js/migrator'
import postgres from 'postgres'

const client = postgres(process.env.DATABASE_URL!, { max: 1 })
await migrate(drizzle(client), { migrationsFolder: './server/db/migrations' })
await client.end()
console.log('Migrations applied')
