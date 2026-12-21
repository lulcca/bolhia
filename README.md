# Bolhia

Create an AI support agent from your own documentation and add it to any website as a chat
bubble, with one line of code. The agent answers only from your docs, and when it can't help,
it asks the visitor for a contact and saves it as a lead.

**Live:** https://bolhia.up.railway.app

## How it works

1. **Create an agent** with a name, instructions and your documentation. The docs are split by
   their headings and indexed for hybrid search (meaning + keywords, Postgres with pgvector).
2. **Test it in the Playground**, a page with the chat bubble that's always allowed.
3. **Paste the script** on your site and list its domain. The bubble only shows on allowed
   domains, in the color you picked.

Each agent has a monthly token limit and a per-visitor message limit, and can be paused.

## Structure

```
platform    Nuxt + Vue + TypeScript: landing page, dashboard and its API (owns the database schema)
agent       Python (FastAPI + Pydantic AI): the chat, the chat bubble script and indexing
.railway    Production infrastructure as code
```

Node 26 (`.nvmrc`), pnpm 12, Python 3.15 (managed by uv), Postgres + pgvector.

## Local development

Everything (Postgres, the platform and the agent service) runs in Docker:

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

For tests, migrations and the editor's TypeScript, install the dependencies on your machine too:
`nvm use && pnpm install` and `cd agent && uv sync`.

### GitHub login

The dashboard only opens after login. Create an **OAuth App** at
https://github.com/settings/developers for your machine:

- Homepage URL: `http://localhost:3000`
- Authorization callback URL: `http://localhost:3000/auth/github`

Then put its Client ID and a Client Secret in `NUXT_OAUTH_GITHUB_CLIENT_ID` and
`NUXT_OAUTH_GITHUB_CLIENT_SECRET` in `.env`, and restart `pnpm dev`.

### Database changes

1. Edit `platform/server/db/schema.ts`
2. `pnpm db:generate --name what-changed` writes the SQL to `platform/server/db/migrations`
3. `pnpm db:migrate` applies it

### Tests, evals and tracing

```bash
pnpm test:platform       # Vitest (unit + Nuxt components)
pnpm test:agent          # pytest
pnpm eval                # runs the real agent against agent/evals/cases.py (calls OpenAI)
```

With the `LANGFUSE_*` keys in `.env`, every chat message is traced in
[Langfuse](https://langfuse.com), and each eval run becomes an experiment you can compare.

## Production (Railway)

Production runs on [Railway](https://railway.com): Postgres, the agent service and the platform,
described in [`.railway/railway.ts`](.railway/railway.ts).

- **Deploys:** pushing to `main` redeploys the services whose folders changed. Before each platform
  deploy, Railway applies pending migrations (`platform/server/db/migrate.ts`).
- **Images:** `agent/Dockerfile` and `platform/Dockerfile` (the `Dockerfile.dev` files are for local
  development). The platform image is built from the repo root, and `.dockerignore` keeps `.env` out.
- **Secrets** are never in Git: `railway.ts` marks them with `preserve()`, and their values are set
  in Railway (the dashboard's Variables tab, or `railway variables --set`):
  - agent: `OPENAI_API_KEY`, `NUXT_INTERNAL_API_SECRET`, `LANGFUSE_PUBLIC_KEY`,
    `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`
  - platform: `NUXT_APP_SECRET`, `NUXT_OAUTH_GITHUB_CLIENT_ID`, `NUXT_OAUTH_GITHUB_CLIENT_SECRET`
    (from a second OAuth App, with `https://bolhia.up.railway.app/auth/github` as its callback)

To change the infrastructure, edit `railway.ts` and apply it with the
[Railway CLI](https://docs.railway.com/cli):

```bash
npm install --global @railway/cli   # once
railway login && railway link       # once, picks the project
railway config plan                 # preview what would change
railway config apply                # apply it
```
