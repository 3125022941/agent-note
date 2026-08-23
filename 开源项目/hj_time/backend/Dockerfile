FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖（psycopg 编译需要 libpq，但 psycopg-binary 已含，此处仅装 curl 用于健康检查）
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 uv（快速依赖管理）
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# 先拷依赖描述文件，利用 Docker 缓存
COPY pyproject.toml uv.lock ./

# 安装依赖到系统环境（不用虚拟环境，简化容器内运行）
RUN uv pip install --system --no-cache -r pyproject.toml

# 拷贝应用代码
COPY app/ ./app/
COPY scripts/ ./scripts/

# 数据库文件默认存到 /data（通过 volume 持久化）
RUN mkdir -p /data
ENV CLAUDIAN_DB_PATH=/data/claudian.db

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
