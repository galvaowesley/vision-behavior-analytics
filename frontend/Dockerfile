# Frontend image (Vite dev server with backend proxy). Build context is the repo root:
#   docker build -f frontend/Dockerfile -t vba-frontend .
FROM node:22-slim

WORKDIR /app
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]
