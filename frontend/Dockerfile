# frontend/Dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Copy static output into a shared volume on startup
FROM alpine:3.20
WORKDIR /out
COPY --from=build /app/build /out/build
CMD ["sh", "-c", "rm -rf /shared/* && cp -r /out/build/* /shared/"]
