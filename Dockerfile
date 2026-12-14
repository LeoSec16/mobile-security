# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# mobile-security — static-analysis image (Android APK / iOS IPA)
#
# Scope: this image is STATIC analysis only. It ships Python 3.12, a JRE,
# apktool, jadx and the skill's Python dependencies. Dynamic pieces (MobSF,
# Beetle, Frida, adb, a real device/emulator) are intentionally NOT bundled —
# run those on the host. See README "Docker" section.
#
# apktool and jadx are downloaded from their pinned GitHub releases at build
# time, so a plain `git clone` + `docker build` (or the published GHCR image)
# needs no extra artifacts in the repo. If the build network cannot reach
# GitHub, place apktool.jar and jadx.zip under docker-tools/ and they are used
# as a local fallback.
# ---------------------------------------------------------------------------
FROM eclipse-temurin:21-jdk-jammy AS tools

ARG APKTOOL_VERSION=2.9.3
ARG JADX_VERSION=1.5.1

WORKDIR /opt/tools

RUN apt-get update && apt-get install -y --no-install-recommends curl unzip ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Optional local fallback artifacts (ignored if the directory is absent).
COPY docker-tools/ /opt/vendored/

RUN set -e; \
    if [ -f /opt/vendored/apktool.jar ] && [ -f /opt/vendored/jadx.zip ]; then \
        cp /opt/vendored/apktool.jar apktool.jar; \
        cp /opt/vendored/jadx.zip jadx.zip; \
    else \
        curl -fsSL -o apktool.jar \
            "https://github.com/iBotPeaches/Apktool/releases/download/v${APKTOOL_VERSION}/apktool_${APKTOOL_VERSION}.jar"; \
        curl -fsSL -o jadx.zip \
            "https://github.com/skylot/jadx/releases/download/v${JADX_VERSION}/jadx-${JADX_VERSION}.zip"; \
    fi; \
    unzip -q jadx.zip -d jadx; \
    rm -f jadx.zip; \
    chmod +x jadx/bin/jadx

FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.source="https://github.com/LeoSec16/mobile-security" \
      org.opencontainers.image.description="OWASP MASTG-aligned static analysis toolkit for Android/iOS (static scope only)" \
      org.opencontainers.image.licenses="MIT"

# Headless JRE to run apktool / jadx. Debian bookworm ships a maintained
# OpenJDK; both tools run on it. `upgrade` picks up patched OS packages.
RUN apt-get update \
    && apt-get -y upgrade \
    && apt-get install -y --no-install-recommends default-jre-headless \
    && rm -rf /var/lib/apt/lists/*

COPY --from=tools /opt/tools/apktool.jar /opt/tools/apktool.jar
COPY --from=tools /opt/tools/jadx /opt/tools/jadx

RUN printf '#!/bin/bash\nexec java -jar /opt/tools/apktool.jar "$@"\n' > /usr/local/bin/apktool \
    && chmod +x /usr/local/bin/apktool \
    && ln -s /opt/tools/jadx/bin/jadx /usr/local/bin/jadx

WORKDIR /skill
COPY requirements.txt .
# drozer / frida are dynamic-analysis tools; install the static-analysis deps
# explicitly so the image builds even if those optional packages are heavy.
# Python 3.12 (base image) allows pillow 13.0.0, which clears the CRITICAL
# Pillow advisories that apply to older wheels.
RUN pip3 install --no-cache-dir --upgrade "pip>=24.0" "setuptools>=78.1.1" \
    && pip3 install --no-cache-dir \
        "requests>=2.28.0" "openpyxl>=3.1.0" "fpdf2>=2.8.0" "pillow>=13.0.0"

COPY tools/ ./tools/
COPY ref/ ./ref/
COPY PREREQUISITES.md README.md CHANGELOG.md ./

RUN useradd -m -u 1000 scanner
USER scanner

WORKDIR /data
ENTRYPOINT ["python3", "/skill/tools/android_apk_static_scanner.py"]
CMD ["--help"]
