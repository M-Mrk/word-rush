# frontend/Dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
COPY .npmrc ./
# The committed lockfile has an upstream peer conflict between
# openapi-typescript (typescript ^5) and SvelteKit 3 / typescript 6.
RUN npm ci --legacy-peer-deps
COPY . .
RUN npm run build

# Copy static output into a shared volume on startup
FROM alpine:3.20
WORKDIR /out
COPY --from=build /app/build /out/build
CMD ["sh", "-c", "rm -rf /shared/* && cp -a /out/build/. /shared/"]
