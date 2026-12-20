# Production image (Railway). Built from the repo root: docker build -f platform/Dockerfile .
# Two stages: the first installs everything and builds; the second keeps only the built server,
# so the final image has no source, no dev tools and no node_modules folder.
FROM node:26.15.1-slim AS build
RUN npm install --global pnpm@12.30.1
WORKDIR /repo
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY platform platform
RUN pnpm install --frozen-lockfile --filter platform
WORKDIR /repo/platform
# `nuxt build` writes .output/: the server with the only dependencies it uses, already bundled.
# The migration script is bundled the same way, so it runs without drizzle-kit.
RUN pnpm build \
 && pnpm exec rolldown server/db/migrate.ts --platform node --format esm --file .output/migrate.mjs

FROM node:26.15.1-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build /repo/platform/.output .output
COPY --from=build /repo/platform/server/db/migrations server/db/migrations
# The node image's unprivileged user, not root.
USER node
# Nitro listens on $PORT, which Railway sets.
CMD ["node", ".output/server/index.mjs"]
