# Bolhia

A platform to create AI agents, paste their documentation, and get a script that
shows a chat bubble on any website.

## Structure

```
platform          Nuxt + Vue + TS: where agents are created and configured
agent             Python (FastAPI + Pydantic AI): answers the chat bubble
docker-compose    Postgres (with pgvector), shared by both, and Redis for the rate limit
```

## Versions

Node 26 (`.nvmrc`), pnpm 12, Python 3.15 (managed by uv), Postgres 19 + pgvector.

## Running

Everything (Postgres, Redis, the Nuxt platform and the Python agent service) runs in Docker:

```bash
cp .env.example .env     # then fill in the keys (see below)
pnpm dev                 # builds and starts everything; Ctrl+C stops it
```

- Platform: http://localhost:3000
- Agent service: http://localhost:8000/health
- Database (Drizzle Studio): https://local.drizzle.studio
- Your code is mounted into the containers: saving a file reloads the service.
- On every start, new dependencies are installed and pending migrations are applied.
- After changing `.env` or adding a dependency, stop and run `pnpm dev` again.
- `pnpm dev:down` removes the containers (the database data stays in a Docker volume).

For tests, migrations and the editor's TypeScript, install the dependencies on your Mac too:
`nvm use && pnpm install` and `cd agent && uv sync`.

## Login (GitHub)

The platform only opens after login. To run it locally:

1. At https://github.com/settings/developers, create an **OAuth App**:
   - Homepage URL: `http://localhost:3000`
   - Authorization callback URL: `http://localhost:3000/auth/github`
2. Copy the Client ID and generate a Client Secret
3. Fill in `NUXT_OAUTH_GITHUB_CLIENT_ID` and `NUXT_OAUTH_GITHUB_CLIENT_SECRET` in `.env`
4. Restart `pnpm dev`

## Database

1. Edit `platform/server/db/schema.ts`
2. `pnpm db:generate --name what-changed` generates the SQL in `platform/server/db/migrations`
3. `pnpm db:migrate` applies it to the database
4. Drizzle Studio starts with `pnpm dev`: https://local.drizzle.studio

## Tests

```bash
pnpm test:platform       # Vitest (unit + Nuxt components)
pnpm test:agent          # pytest
```

## Deploy (Railway)

Production runs on [Railway](https://railway.com): Postgres, Redis, the agent service and the
platform, described in [`.railway/railway.ts`](.railway/railway.ts) (Infrastructure as Code).

- **Images:** `agent/Dockerfile` and `platform/Dockerfile` (the `Dockerfile.dev` files are for
  Docker Compose). The platform image is built from the repo root, so the root `.dockerignore`
  keeps `.env` out of it.
- **Migrations:** before each platform deploy, Railway runs `node .output/migrate.mjs`
  (`platform/server/db/migrate.ts`, bundled at build time).
- **Secrets** are marked `preserve()` in `railway.ts` and set in Railway's dashboard, never in Git.

```bash
npm install --global @railway/cli   # once
railway login && railway link       # once, picks the project
railway config plan                 # preview what would change
railway config apply                # apply it
```

Pushing to `main` redeploys the services whose folders changed. Changes to `railway.ts` need
`railway config apply`.
