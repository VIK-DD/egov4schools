# Site public + panou admin (VITE_ADMIN=1), servite de nginx.
FROM node:22-alpine AS build
WORKDIR /src
COPY package.json package-lock.json ./
COPY scripts/sync-mud.mjs scripts/
RUN npm ci
COPY . .
ENV VITE_ADMIN=1
RUN npm run build

FROM nginx:1.29-alpine
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/dist /usr/share/nginx/html
