# Use Python 3.11 Slim (smaller base image)
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# 1. Install System Dependencies
# Required to compile libpostal from source
RUN apt-get update && apt-get install -y \
    curl \
    autoconf \
    automake \
    libtool \
    pkg-config \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# 2. Compile and Install Libpostal (The C Library)
# We configure it to store data in /var/lib/libpostal
RUN git clone https://github.com/openvenues/libpostal /tmp/libpostal && \
    cd /tmp/libpostal && \
    ./bootstrap.sh && \
    ./configure --datadir=/var/lib/libpostal && \
    make -j4 && \
    make install && \
    ldconfig && \
    rm -rf /tmp/libpostal

# 3. Download Training Data (~2GB)
# This allows the app to start instantly without downloading at runtime
RUN libpostal_data download all /var/lib/libpostal

# 4. Install Python Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy Application Code
COPY . .

# 6. Set Environment Variables
# Tell Python where the libpostal data lives
ENV LIBPOSTAL_DATA_DIR=/var/lib/libpostal

# 7. Expose Port (7860 is the standard Hugging Face Spaces port)
EXPOSE 7860

# 8. Start the Streamlit App
# Server port 7860 is mandatory for Hugging Face Spaces
CMD ["streamlit", "run", "app.py", "--server.port=7860", "--server.address=0.0.0.0"]