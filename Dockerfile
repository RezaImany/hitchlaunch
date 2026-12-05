# HitchLaunch runner with OpenTofu and the CLI dependencies.
#   docker run --rm -it -v "$PWD:/project" ghcr.io/rezaimany/hitchlaunch:0.1.0 <command>
# Release images are built for amd64 and arm64 by .github/workflows/release.yml.
FROM debian:trixie-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2

LABEL org.opencontainers.image.licenses="AGPL-3.0-only"

ARG TOFU_VERSION=1.12.7

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates curl git jq openssh-client unzip \
    && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    zip="tofu_${TOFU_VERSION}_linux_${arch}.zip"; \
    base="https://github.com/opentofu/opentofu/releases/download/v${TOFU_VERSION}"; \
    cd /tmp; \
    curl -fsSLO "${base}/${zip}"; \
    curl -fsSLO "${base}/tofu_${TOFU_VERSION}_SHA256SUMS"; \
    grep " ${zip}\$" "tofu_${TOFU_VERSION}_SHA256SUMS" | sha256sum -c -; \
    unzip -j "${zip}" tofu -d /usr/local/bin; \
    rm -f "${zip}" "tofu_${TOFU_VERSION}_SHA256SUMS"; \
    tofu version

# No plugin cache here on purpose: in a project, providers are installed into
# .hitchlaunch/<stack>/.terraform, which outlives the container.
ENV HITCHLAUNCH_TF=tofu

COPY . /opt/hitchlaunch
# The release's tag, so a project pinned to it runs the code here instead of downloading it
ARG HITCHLAUNCH_VERSION=""
RUN if [ -n "$HITCHLAUNCH_VERSION" ]; then echo "$HITCHLAUNCH_VERSION" > /opt/hitchlaunch/.version; fi

# The project is mounted here; the CLI finds its .hitchlaunch/ folder from the working directory.
WORKDIR /project
ENTRYPOINT ["/opt/hitchlaunch/bin/hitchlaunch"]
CMD ["help"]
