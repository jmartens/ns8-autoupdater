FROM rockylinux:9
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN --mount=type=cache,target=/var/cache/dnf,sharing=locked \
    dnf module enable -y nodejs:22 && \
    dnf install -y --setopt=keepcache=1 buildah podman git nodejs npm && \
    npm install -g corepack && \
    corepack enable && \
    corepack prepare yarn@4.19.0 --activate
WORKDIR /src
