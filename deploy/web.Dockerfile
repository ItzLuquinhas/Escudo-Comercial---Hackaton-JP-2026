# Contexto de build: a raiz do projeto. Gera o site Vue e o serve com o Caddy (HTTPS automático).
FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else \
      npm install vue vue-router pinia @lucide/vue qrcode @fontsource-variable/inter @fontsource-variable/plus-jakarta-sans && \
      npm install -D vite @vitejs/plugin-vue tailwindcss @tailwindcss/vite; fi
COPY frontend/ .
RUN npm run build

FROM caddy:2-alpine
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv/www
