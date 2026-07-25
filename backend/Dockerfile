# ===== CareerPilot AI 后端 Dockerfile =====

FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖（gcc 用于编译某些 Python 包）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 先复制依赖文件，利用 Docker 缓存层
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码
COPY . .

# 暴露后端端口
EXPOSE 8000

# 启动 uvicorn（生产模式，不带 reload）
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
