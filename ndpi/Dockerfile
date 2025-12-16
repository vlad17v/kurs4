FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    autoconf \
    automake \
    libtool \
    libpcap-dev \
    libjson-c-dev \
    libnuma-dev \
    libgcrypt20-dev \
    wget \
    logrotate \
    cron \
    ca-certificates \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tmp
RUN git clone https://github.com/ntop/nDPI.git --depth 1 \
    && cd nDPI \
    && ./autogen.sh \
    && ./configure --enable-option-checking=fatal \
    && make -j$(nproc) \
    && make install \
    && ldconfig

RUN mkdir -p /logs /scripts

COPY start.sh /scripts/start.sh
RUN chmod 777 /scripts/start.sh

WORKDIR /scripts

CMD ["/bin/bash", "/scripts/start.sh"]

