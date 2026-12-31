# Browser grader runtime: Node 24 (same digest as Dockerfile.node) + Chromium headless-shell + Svelte compiler.
# Pinned: base image digest, npm lockfile, Chromium zip sha256 per arch; Debian package versions are recorded.
# Built for linux/amd64 and linux/arm64; the resulting image IDs are recorded in browser-image.lock.json.
FROM node:24-slim@sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530
ARG TARGETARCH
USER root
# Debian packages come from the base image's bookworm sources (snapshot.debian.org is unreachable from the
# build host); the exact installed versions are recorded per arch in browser-image.lock.json (dpkg list).
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 ca-certificates curl unzip fontconfig fonts-liberation \
   libasound2 libatk-bridge2.0-0 libatk1.0-0 libatspi2.0-0 libcairo2 libcups2 libdbus-1-3 libdrm2 libgbm1 \
   libglib2.0-0 libnspr4 libnss3 libpango-1.0-0 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 \
   libxfixes3 libxkbcommon0 libxrandr2
COPY runtime/package.json runtime/package-lock.json /opt/mbb/
RUN cd /opt/mbb && npm ci --omit=dev --ignore-scripts --no-audit --no-fund && rm -rf /root/.npm \
 && ln -s /opt/mbb/node_modules /node_modules
RUN case "$TARGETARCH" in \
   amd64) Z=chromium-headless-shell-linux.zip; S=a9a525cb3832d59a810f78f8ba6c5ed3592a6a488984627f5d827c2a365c8a5a; \
          B=chrome-headless-shell-linux64/chrome-headless-shell ;; \
   arm64) Z=chromium-headless-shell-linux-arm64.zip; S=2321e3d1d497b21b79aa822d6c9e13c5b155249a9df7cf028f009f1159907c75; \
          B=chrome-linux/headless_shell ;; \
   *) echo "unsupported arch $TARGETARCH" >&2; exit 1 ;; esac \
 && curl -fsSL -o /tmp/hs.zip "https://cdn.playwright.dev/dbazure/download/playwright/builds/chromium/1200/$Z" \
 && echo "$S  /tmp/hs.zip" | sha256sum -c - \
 && mkdir -p /opt/chromium && unzip -q /tmp/hs.zip -d /opt/chromium && rm /tmp/hs.zip \
 && ln -s "/opt/chromium/$B" /opt/chromium/headless-shell \
 && apt-get purge -y curl unzip && apt-get autoremove -y && rm -rf /var/lib/apt/lists/* \
 && dpkg-query -W -f='${Package}=${Version}\n' | sort > /opt/mbb/dpkg.lock \
 && chmod -R a+rX /opt && fc-cache -f
COPY . /tests/
RUN chmod -R go-rwx /tests/private && chmod 755 /tests /tests/sandbox && chmod -R a+rX /tests/sandbox
WORKDIR /tests
