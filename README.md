# agent-bubble

A platform to create AI agents, paste their documentation, and get a script that
shows a chat bubble on any website.

## Structure

```
platform          Nuxt + Vue + TS: where agents are created and configured
agent             Python (FastAPI + Pydantic AI): answers the chat bubble
docker-compose    Postgres (with pgvector), shared by both
```

## Decisions so far

- The chat bubble talks **directly to the Python service**; Nuxt is only the creation platform.
- **One Postgres**: Nuxt owns the schema and migrations (Drizzle, in `platform/server/db`);
  Python reads the configuration and only writes to `usage_events` and `leads`.
- **Three security layers**: the agent's public ID in the script (never a secret key),
  allowed domains checked via `Origin`, and usage limits (per visitor, per agent, monthly quota).
- **Model configurable per agent** (provider + model in the table). Only OpenAI is enabled;
  the others show as "coming soon".

## Versions

Node 26 (`.nvmrc`), pnpm 12, Python 3.15 (managed by uv), Postgres 19 + pgvector.

## Running

```bash
nvm use
cp .env.example .env
pnpm install
pnpm db:up
pnpm db:migrate          # creates/updates the tables
pnpm dev:platform        # http://localhost:3000
pnpm dev:agent           # http://localhost:8000/health
```

## Login (GitHub)

The platform only opens after login. To run it locally:

1. At https://github.com/settings/developers, create an **OAuth App**:
   - Homepage URL: `http://localhost:3000`
   - Authorization callback URL: `http://localhost:3000/auth/github`
2. Copy the Client ID and generate a Client Secret
3. Fill in `NUXT_OAUTH_GITHUB_CLIENT_ID` and `NUXT_OAUTH_GITHUB_CLIENT_SECRET` in `.env`
4. Restart `pnpm dev:platform`

## Database

1. Edit `platform/server/db/schema.ts`
2. `pnpm db:generate --name what-changed` generates the SQL in `platform/server/db/migrations`
3. `pnpm db:migrate` applies it to the database
4. `pnpm db:studio` opens a UI to browse the data

## Tests

```bash
pnpm test:platform       # Vitest (unit + Nuxt components)
pnpm test:agent          # pytest
```
