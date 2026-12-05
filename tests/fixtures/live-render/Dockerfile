FROM debian:trixie-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY server.py /app/
ARG MARKER
RUN printf '%s\n' "$MARKER" > /app/marker
USER 65534:65534
EXPOSE 8080
CMD ["python3", "/app/server.py"]
