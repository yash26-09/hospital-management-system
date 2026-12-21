# --- dev -------------------------------------------------------------------
FROM node:22-alpine AS dev
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev"]

# --- build -----------------------------------------------------------------
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci || npm install
COPY . .
# NEXT_PUBLIC_* values are inlined into the JS bundle at BUILD time, so they
# must arrive as a build arg - setting them on the running container does
# nothing. The default is same-origin: Caddy serves the app and proxies /api/*
# to FastAPI on one domain, so the browser never needs CORS.
ARG NEXT_PUBLIC_API_URL=/api/v1
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# --- production ------------------------------------------------------------
FROM node:22-alpine AS runner
WORKDIR /app
# Docker sets HOSTNAME to the container id, and the standalone server binds to
# HOSTNAME - so without this it may not accept connections from the proxy.
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
RUN addgroup -g 1001 -S nodejs && adduser -S nextjs -u 1001
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
