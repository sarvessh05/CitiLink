# Multi-stage production Dockerfile for CitiLink Admin OCC Web Portal
# ====================================================================

# Stage 1: Build & TypeScript compilation
FROM node:20-alpine as builder

WORKDIR /app

# Cache package manifests
COPY package*.json ./
RUN npm ci

# Copy application source code
COPY . .

# Run production build
RUN npm run build

# Stage 2: Ultra-lightweight Nginx runtime
FROM nginx:1.25-alpine as runner

# Remove default nginx html
RUN rm -rf /usr/share/nginx/html/*

# Copy compiled SPA bundle from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
    CMD wget -qO- http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
