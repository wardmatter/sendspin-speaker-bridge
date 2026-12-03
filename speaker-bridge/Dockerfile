FROM --platform=$BUILDPLATFORM node:22.20.0-slim AS web
ARG BUILD_VERSION=0.2.0
ADD https://github.com/wardmatter/sendspin-speaker-bridge/archive/refs/tags/v${BUILD_VERSION}.tar.gz /tmp/speaker-bridge.tar.gz
WORKDIR /fork
RUN tar -xzf /tmp/speaker-bridge.tar.gz --strip-components=1
WORKDIR /fork/ui
RUN npm ci --no-audit --no-fund && npm run build

FROM ghcr.io/trudenboy/sendspin-bt-bridge:3.2.0-beta.27
LABEL org.opencontainers.image.source="https://github.com/wardmatter/sendspin-speaker-bridge"
LABEL org.opencontainers.image.title="Sendspin Bridge"
RUN rm -rf /usr/local/lib/python3.13/site-packages/sendspin_bridge/spa
COPY --from=web /fork/src/sendspin_bridge/ /usr/local/lib/python3.13/site-packages/sendspin_bridge/
COPY --from=web /fork/ui/dist/ /usr/local/lib/python3.13/site-packages/sendspin_bridge/spa/
COPY --from=web /fork/VERSION /app/VERSION
COPY --from=web /fork/scripts/translate_ha_config.py /app/scripts/translate_ha_config.py
COPY --from=web /fork/entrypoint.sh /app/entrypoint.sh
