# A Minecraft client with no screen: Xvfb (virtual display) + Mesa llvmpipe (software
# OpenGL), ffmpeg to grab the display, xdotool to send keys and mouse input.
# No Minecraft files are in this image; they are mounted from the host cache at /mc.
#   docker build --build-arg JAVA_MAJOR=21 -t mccam-client:java21 docker/
ARG JAVA_MAJOR=21
# Fully qualified: Podman refuses short image names without a registries.conf alias.
FROM docker.io/library/eclipse-temurin:${JAVA_MAJOR}-jre-noble
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      xvfb xauth ffmpeg xdotool x11-utils \
      libgl1 libgl1-mesa-dri libegl1 libglx-mesa0 libgles2 \
      libx11-6 libxext6 libxrandr2 libxcursor1 libxi6 libxxf86vm1 libxinerama1 libxrender1 \
      libxtst6 libxss1 libxfixes3 libxkbcommon0 libxkbcommon-x11-0 libxcb1 \
      libasound2t64 libpulse0 libudev1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix
# The socket directory must exist before Xvfb starts: the client runs as the host user
# (not root), and a non-root Xvfb cannot create it.
LABEL org.opencontainers.image.title="mc-headless-cam client runtime"
WORKDIR /mc
