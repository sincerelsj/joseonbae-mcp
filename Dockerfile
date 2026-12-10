FROM node:22-bookworm-slim AS ui
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --include=dev --no-audit --no-fund
COPY ui/ ./ui/
RUN npm run build

# Pin the verified runtime with Debian's fixes for CVE-2023-45853 and CVE-2025-7458.
FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    JOSEONBAE_DB=/var/lib/joseonbae/projects.sqlite3
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip==26.3 && python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 joseonbae \
    && useradd --uid 10001 --gid 10001 --no-create-home joseonbae \
    && install -d -o joseonbae -g joseonbae /var/lib/joseonbae
COPY joseonbae/*.py ./joseonbae/
COPY miniapp/ ./miniapp/
COPY joseonbae/project_views.sql ./joseonbae/
COPY joseonbae/supabase-root.crt ./joseonbae/
COPY builder-instructions.md ./
COPY builder/knowledge/*.md ./builder/knowledge/
COPY ["조선배-시작폴더/시작하기.md", "./조선배-시작폴더/"]
COPY --from=ui /src/build/ ./build/
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "joseonbae.server"]

FROM runtime AS submission
ENV JOSEONBAE_DB=/tmp/joseonbae/projects.sqlite3
CMD ["python", "-m", "joseonbae.submission"]
