FROM debian:trixie-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config libcups2-dev libcupsimage2-dev libjbig-dev cups-ppdc
WORKDIR /src
COPY splix-source.tar.gz m262x.ppd ./
RUN echo 'a811e06151a852965c5adeb7e8d5c3f7c2f4cdeac3e65db920d146bc250f0936  splix-source.tar.gz' | sha256sum -c - && \
    tar xzf splix-source.tar.gz --strip-components=1 && \
    sed -i 's/-ljbig85/-ljbig/g' module.mk && \
    make -j2 CUPSFILTER=/usr/lib/cups/filter CUPSPPD=/usr/share/cups/model CUPSPROFILE=/usr/share/cups/profiles && \
    cd ppd && sh compile.sh samsung.drv.in drv && ppdc -d /generated samsung.drv && \
    cmp /generated/m262x.ppd /src/m262x.ppd
FROM debian:trixie-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends cups cups-filters cups-client cups-ipp-utils ghostscript libcupsimage2t64 libjbig0 avahi-daemon avahi-utils dbus python3 python3-cups python3-zeroconf tini && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/optimized/rastertoqpdl /usr/lib/cups/filter/rastertoqpdl
COPY --from=build /src/ppd/samsung.drv /usr/share/cups/drv/splix-samsung.drv
COPY mxwake.py /usr/lib/cups/backend/mxwake
COPY icon.png /var/cache/cups/images/Samsung_M262x_282x_Series.png
COPY m262x.ppd test.pdf discovery.py run.py wake.py panel.py selftest.sh /opt/mx/
RUN chmod 755 /usr/lib/cups/backend/mxwake /usr/lib/cups/filter/rastertoqpdl && test -x /usr/lib/cups/backend/socket && cupstestppd /opt/mx/m262x.ppd && sh /opt/mx/selftest.sh
ENTRYPOINT ["/usr/bin/tini","-g","--","python3","-u","/opt/mx/run.py"]
