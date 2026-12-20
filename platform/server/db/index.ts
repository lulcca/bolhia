import { drizzle } from 'drizzle-orm/postgres-js'
import postgres from 'postgres'
import * as schema from './schema'

// One connection pool for the whole server, created once when Nuxt starts.
const client = postgres(process.env.DATABASE_URL!)

/** The database client for server routes and utils. `schema` gives queries their types. */
export const db = drizzle(client, { schema })
