
# Build stage
FROM node:26-alpine AS builder

WORKDIR /app

RUN apk upgrade --no-cache

# Update npm to receive patched bundled dependencies
RUN npm install --global npm@latest

COPY package.json package-lock.json ./

RUN npm ci

COPY . .

RUN npm run build


# Production stage
FROM nginx:1.31.11-trixie AS production

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
