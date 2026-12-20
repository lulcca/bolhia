# BolhIA

_bolha_ (Portuguese for "bubble") + _IA_ (Portuguese for "AI").

A platform to create AI agents, paste their documentation, and get a script that
shows a chat bubble on any website.

## Structure

```
platform          Nuxt + Vue + TS: where agents are created and configured
agent             Python (FastAPI + Pydantic AI): answers the chat bubble
docker-compose    Postgres (with pgvector), shared by both, and Redis for the rate limit
```

## Decisions so far

- The chat bubble talks **directly to the Python service**; Nuxt is only the creation platform.
- **One Postgres**: Nuxt owns the schema and migrations (Drizzle, in `platform/server/db`);
  Python reads the configuration and only writes to `chunks`, `usage_events` and `leads`.
- **Three security layers**: the agent's public ID in the script (never a secret key),
  allowed domains (the widget's iframe sends them as CSP `frame-ancestors`, so browsers only show
  the bubble on those sites), and usage limits:
  - **Per visitor**: messages per minute per IP, counted in Redis. Over it, `/chat` returns 429.
  - **Per agent**: tokens per calendar month (UTC), summed from `usage_events`. Over it, the agent
    replies with a fixed "unavailable" message and doesn't call the LLM.
- **Tracing with Langfuse** (optional: on when the `LANGFUSE_*` keys are in `.env`). One trace per
  visitor message: question rewrite, RAG search (`retrieve`), model calls and tools. Emails and
  phone numbers are masked before leaving the server. Only `agent/app/tracing.py` knows Langfuse;
  the rest is standard OpenTelemetry emitted by Pydantic AI.
- **Evals** (`pnpm eval`): 14 questions in `agent/evals/cases.py`, run against the real agent with a
  fixed copy of the bakery docs. Scores: `retrieval_hit` (rule: the right section was found),
  `answer_correct` (LLM judge with the docs) and `contact_request` (asks for a contact only when it
  doesn't know). Each run is a Langfuse experiment, so runs can be compared side by side.
- **Chat bubble** (served by the agent service): `widget.js` draws the bubble on the owner's site and
  opens our chat page (`/frame/<public id>`) in an iframe. The page's CSP `frame-ancestors` lists the
  agent's allowed domains, so browsers refuse to show it anywhere else (a domain without a port: any
  port). The platform is always allowed, for the agent's **Playground** page (a blank page with the
  bubble, to test the agent right away), so an agent with no domains only shows up there. The conversation stays in the visitor's browser (`localStorage`, reset
  after a day idle) and its ID groups the messages into one Langfuse session.
- **Public landing page** at `/` (the app itself lives under `/agents`, behind login). Rendered on the
  server with meta tags, Open Graph, a canonical link and JSON-LD; `/robots.txt` and `/sitemap.xml`
  are routes that use `NUXT_PUBLIC_SITE_URL`, the platform's public address.
- **Model configurable per agent** (provider + model in the table). Only OpenAI is enabled;
  the others show as "coming soon".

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
