FROM ubuntu:24.04 AS lab

LABEL org.opencontainers.image.source="https://github.com/Shashkist/Learning_factory" \
      org.opencontainers.image.description="Learning Factory Java lab image (JDK 21, Maven, offline repository)" \
      lf="1"

# Space-separated Ubuntu mirrors tried before archive.ubuntu.com; empty keeps the stock apt sources (#545).
ARG APT_MIRRORS=""
ARG TTYD_VERSION=1.7.7
ARG TTYD_SHA256=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55

RUN printf 'Acquire::Retries "3";\nAcquire::http::Timeout "30";\n' > /etc/apt/apt.conf.d/80-lf-retries \
 && if [ -n "$APT_MIRRORS" ]; then \
      cp /etc/apt/sources.list.d/ubuntu.sources /etc/apt/ubuntu.sources.lf-orig \
      && ( \
        set -f; \
        for m in $APT_MIRRORS; do \
          printf '%s\tpriority:1\n' "$m"; \
        done \
      ) > /etc/apt/lf-mirrors.txt \
      && echo http://archive.ubuntu.com/ubuntu/ >> /etc/apt/lf-mirrors.txt \
      && sed -i 's|^URIs:.*|URIs: mirror+file:/etc/apt/lf-mirrors.txt|' /etc/apt/sources.list.d/ubuntu.sources; \
    fi \
 && apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl tini nano less procps openjdk-21-jdk-headless maven \
 && if [ -f /etc/apt/ubuntu.sources.lf-orig ]; then \
      mv /etc/apt/ubuntu.sources.lf-orig /etc/apt/sources.list.d/ubuntu.sources; \
    fi \
 && rm -f /etc/apt/lf-mirrors.txt \
 && rm -rf /var/lib/apt/lists/* \
 && curl -fsSL --retry 5 --retry-delay 5 --retry-all-errors --max-time 120 -o /usr/local/bin/ttyd \
      "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/ttyd.x86_64" \
 && echo "${TTYD_SHA256}  /usr/local/bin/ttyd" | sha256sum -c - \
 && chmod 0755 /usr/local/bin/ttyd \
 && useradd --uid 1001 --create-home --home-dir /home/student --shell /bin/bash student \
 && groupadd team \
 && usermod -aG team student \
 && mkdir -p /var/log/lf \
 && chown root:root /var/log/lf \
 && chmod 0700 /var/log/lf

# Fill /opt/m2 once at build time, then make it read-only: labs have no network.
# The seed builds the real sample (JUnit test, H2 + Hibernate entity) through `package`, so the
# clean, resources, compiler, surefire and jar plugins are cached. `mvn install` cannot work: it
# needs to write to the read-only repository. Downloads are bounded (connect/request timeouts).
# Maven Central rate-limits shared CI addresses (HTTP 429, cached as a failure), so each source is
# tried in turn from an empty /opt/m2: the mirrors in MAVEN_MIRRORS, then Maven Central itself. The
# throwaway settings name the source as repository id `central`, so the offline student build keeps
# resolving. Every attempt is bounded: QUIT prints a thread dump, KILL follows 10 s later (D252).
ARG MAVEN_MIRRORS="https://maven-central.storage-download.googleapis.com/maven2/"
COPY m2-seed/pom.xml /tmp/seed/pom.xml
COPY sample/src /tmp/seed/src
RUN set -e; \
    cd /tmp/seed; \
    ok=0; \
    set -f; \
    for u in $MAVEN_MIRRORS https://repo.maven.apache.org/maven2/; do \
      echo "maven seed: trying $u"; \
      rm -rf /opt/m2; \
      mkdir -p /opt/m2; \
      printf '<settings><mirrors><mirror><id>central</id><mirrorOf>central</mirrorOf><url>%s</url></mirror></mirrors></settings>\n' "$u" > /tmp/seed/settings-seed.xml; \
      if timeout -k 10 -s QUIT 240 mvn -B -ntp -s /tmp/seed/settings-seed.xml package dependency:go-offline -Dmaven.repo.local=/opt/m2 -Daether.connector.connectTimeout=30000 -Daether.connector.requestTimeout=60000 -Dmaven.wagon.http.retryHandler.count=3; then \
        ok=1; \
        break; \
      fi; \
      echo "maven seed: failed with $u"; \
    done; \
    set +f; \
    [ "$ok" = 1 ]; \
    chmod -R a-w /opt/m2; \
    rm -rf /tmp/seed

# Maven honours <offline> only in user settings: install the file for the student too (the entrypoint
# copies /etc/skel into the tmpfs home that hides /home/student).
COPY settings.xml /etc/maven/settings.xml
COPY --chown=student:student settings.xml /home/student/.m2/settings.xml
COPY settings.xml /etc/skel/.m2/settings.xml

# Serial GC, small heap, class-data sharing, C1 only: fits a 384 MB lab and starts fast.
# `su - student` clears the environment, so the same options go to /etc/environment (pam_env, read by su).
ENV JAVA_TOOL_OPTIONS="-XX:+UseSerialGC -Xmx256m -Xshare:auto -XX:TieredStopAtLevel=1"
RUN echo 'JAVA_TOOL_OPTIONS="-XX:+UseSerialGC -Xmx256m -Xshare:auto -XX:TieredStopAtLevel=1"' >> /etc/environment

# The one-JVM checker for Java tasks (#836), compiled in a throwaway stage so the sources leave no layer in
# the image. The sample for the CI capacity step is mounted by that step, not shipped.
FROM lab AS checker-build
COPY checker /tmp/checker
RUN mkdir -p /opt/lf /tmp/checker-out \
 && javac -encoding UTF-8 -d /tmp/checker-out /tmp/checker/JavaCheck.java \
 && jar cf /opt/lf/javacheck.jar -C /tmp/checker-out .

FROM lab
COPY --from=checker-build /opt/lf/javacheck.jar /opt/lf/javacheck.jar
COPY --from=checker-build --chmod=0755 /tmp/checker/lf-javacheck /usr/local/bin/lf-javacheck

COPY entrypoint.sh /usr/local/bin/lf-entrypoint
RUN chmod 0755 /usr/local/bin/lf-entrypoint

ENV LF_BASE_PATH=/
EXPOSE 7681
# Same terminal layer as the term image: ttyd runs as root, `su - student` drops to the student.
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/lf-entrypoint"]
