FROM ghcr.io/trudenboy/sendspin-bt-bridge:3.2.0-beta.27
LABEL org.opencontainers.image.source="https://github.com/wardmatter/sendspin-speaker-bridge"
LABEL org.opencontainers.image.title="IKEA Speaker Sendspin Bridge"

ARG BUILD_VERSION
RUN rm -rf /usr/local/lib/python3.13/site-packages/sendspin_bridge/spa
# The local archive includes the fork's Python code, compiled UI and startup files.
ADD runtime.tar.gz /
RUN if [ -n "$BUILD_VERSION" ]; then test "$BUILD_VERSION" = "$(cat /app/VERSION)"; fi
