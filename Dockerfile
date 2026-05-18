# index-caliber-discrepancy-tracker Dockerfile
# 病案首页指标口径差异台账 - 容器化部署

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖（用于构建 wheels）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码和数据
COPY . .

# 创建数据目录（如果不存在）
RUN mkdir -p data logs

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/app/data
ENV OUTPUT_DIR=/app/output

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from src.caliber_loader import CaliberLibrary; CaliberLibrary().load()" || exit 1

# 入口点
ENTRYPOINT ["python", "main.py"]