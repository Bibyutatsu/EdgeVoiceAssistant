FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    git \
    wget \
    curl \
    python3 \
    python3-pip \
    espeak-ng \
    espeak-ng-data \
    libsndfile1 \
    ffmpeg \
    libgomp1 \
    sed \
    && rm -rf /var/lib/apt/lists/*

# Build-time argument for compiler/architecture optimization flags (e.g. -mcpu=cortex-a76)
ARG CMAKE_EXTRA_FLAGS=""

# Build whisper.cpp (whisper-cli) from source
WORKDIR /opt
RUN git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git && \
    cd whisper.cpp && \
    cmake -B build ${CMAKE_EXTRA_FLAGS} && \
    cmake --build build --config Release -j$(nproc) && \
    cp build/bin/whisper-cli /usr/local/bin/whisper-cli

# Build llama.cpp (llama-server) from source
WORKDIR /opt
RUN git clone --depth 1 https://github.com/ggml-org/llama.cpp.git && \
    cd llama.cpp && \
    cmake -B build ${CMAKE_EXTRA_FLAGS} && \
    cmake --build build --config Release -j$(nproc) && \
    cp build/bin/llama-server /usr/local/bin/llama-server

# App directory setup
RUN mkdir -p /models /app /tmp/voice_assistant

# Copy python dependencies and install
COPY app/requirements.txt /app/requirements.txt
RUN pip3 install --no-cache-dir -r /app/requirements.txt

# Copy application code
COPY app/ /app/

# Normalize line endings for start.sh to prevent script failure if copied from Windows (CRLF to LF)
RUN sed -i 's/\r$//' /app/start.sh && \
    chmod +x /app/start.sh

WORKDIR /app
EXPOSE 9000

CMD ["/app/start.sh"]
