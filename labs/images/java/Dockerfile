FROM ubuntu:24.04

LABEL org.opencontainers.image.source="https://github.com/Shashkist/Learning_factory" \
      org.opencontainers.image.description="Learning Factory Java lab image (JDK 21, Maven, offline repository)" \
      lf="1"

# Space-separated Ubuntu mirrors tried before archive.ubuntu.com; empty keeps the stock apt sources (#545).
ARG APT_MIRRORS=""

RUN printf 'Acquire::Retries "3";\nAcquire::http::Timeout "30";\n' > /etc/apt/apt.conf.d/80-lf-retries \
 && if [ -n "$APT_MIRRORS" ]; then \
      ( \
        set -f; \
        for m in $APT_MIRRORS; do \
          printf '%s\tpriority:1\n' "$m"; \
        done \
      ) > /etc/apt/lf-mirrors.txt \
      && echo http://archive.ubuntu.com/ubuntu/ >> /etc/apt/lf-mirrors.txt \
      && sed -i 's|^URIs:.*|URIs: mirror+file:/etc/apt/lf-mirrors.txt|' /etc/apt/sources.list.d/ubuntu.sources; \
    fi \
 && apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates openjdk-21-jdk-headless maven \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --uid 1001 --create-home --home-dir /home/student --shell /bin/bash student

# Fill /opt/m2 once at build time, then make it read-only: labs have no network.
# The seed runs a real *Test so surefire's JUnit platform provider is cached too.
COPY m2-seed/pom.xml /tmp/seed/pom.xml
RUN mkdir -p /opt/m2 /tmp/seed/src/test/java/s \
 && printf 'package s;\nimport org.junit.jupiter.api.Test;\nclass SeedTest{@Test void t(){}}\n' > /tmp/seed/src/test/java/s/SeedTest.java \
 && cd /tmp/seed \
 && mvn -q -B test dependency:go-offline -Dmaven.repo.local=/opt/m2 \
 && chmod -R a-w /opt/m2 \
 && rm -rf /tmp/seed

COPY settings.xml /etc/maven/settings.xml

# Serial GC, small heap, class-data sharing, C1 only: fits a 384 MB lab and starts fast.
ENV JAVA_TOOL_OPTIONS="-XX:+UseSerialGC -Xmx256m -Xshare:auto -XX:TieredStopAtLevel=1"
