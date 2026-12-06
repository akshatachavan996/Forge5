FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake git python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ARG BASE_COMMIT=93acc7b155048f1a66c43235cc205519f1e7a6ea
WORKDIR /workspace
RUN git clone https://github.com/open-source-parsers/jsoncpp.git jsoncpp \
    && git -C jsoncpp checkout "$BASE_COMMIT"
WORKDIR /workspace/jsoncpp
