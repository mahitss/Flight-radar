# --- Build Stage ---
FROM node:18-alpine AS builder

WORKDIR /app

COPY apps/frontend/package*.json ./
RUN npm install --legacy-peer-deps

COPY apps/frontend ./
RUN npm run build

# --- Production Runner ---
FROM node:18-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production

COPY --from=builder /app/package*.json ./
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/next.config.ts ./

EXPOSE 3000

ENTRYPOINT ["npm", "start"]
