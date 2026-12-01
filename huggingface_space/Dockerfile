FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 build-essential cmake \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

RUN pip install --no-cache-dir \
    huggingface_hub==0.30.2 \
    "llama-cpp-python[server]==0.3.8" \
    --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

COPY start.py /home/user/app/start.py
RUN chown -R user:user /home/user/app

USER user
EXPOSE 7860

CMD ["python3", "/home/user/app/start.py"]
