FROM node:22.14.0-alpine@sha256:9bef0ef1e268f60627da9ba7d7605e8831d5b56ad07487d24d1aa386336d1944 AS web
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund --cache /build/.cache/npm
COPY src ./src
COPY scripts/build.mjs ./scripts/build.mjs
RUN mkdir -p .cache && node scripts/build.mjs

FROM python:3.12.9-slim-bookworm@sha256:48a11b7ba705fd53bf15248d1f94d36c39549903c5d59edcfa2f3f84126e7b44
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.lock ./
RUN pip install --no-cache-dir --no-deps -r requirements.lock
COPY backend ./backend
COPY --from=web /build/dist ./dist
EXPOSE 8187
USER 65534:65534
CMD ["python","-B","-m","uvicorn","backend.app:app","--host","0.0.0.0","--port","8187","--no-access-log"]
