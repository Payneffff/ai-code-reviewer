# ============================================
# 阶段 1: 构建前端
# ============================================
FROM node:20-alpine AS frontend-builder

WORKDIR /web

# 复制前端依赖文件
COPY web/package*.json ./

# 安装依赖
RUN npm ci --registry=https://registry.npmmirror.com

# 复制前端源代码
COPY web/ .

# 构建前端
RUN npm run build

# ============================================
# 阶段 2: 构建后端应用
# ============================================
FROM python:3.13-slim AS base

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 使用国内镜像源安装 Python 依赖
RUN pip install --no-cache-dir --timeout 300 --retries 3 \
    -i https://pypi.tuna.tsinghua.edu.cn/simple/ \
    -r requirements.txt

# 创建必要的目录
RUN mkdir -p logs data config web/dist

# 复制应用代码
COPY src ./src
COPY app.py ./app.py
COPY main.py ./main.py
COPY dependencies.py ./dependencies.py
COPY routes ./routes
COPY config/prompt_templates.yml ./config/prompt_templates.yml

# 从前端构建阶段复制构建产物
COPY --from=frontend-builder /web/dist ./web/dist

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5001/health || exit 1

# ============================================
# 阶段 3: 应用服务
# ============================================
FROM base AS app

# 复制 supervisord 配置
COPY config/supervisord.app.conf /etc/supervisor/conf.d/supervisord.conf

# 暴露端口
EXPOSE 5001

# 使用 supervisord 启动
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]

# ============================================
# 阶段 4: Worker 服务
# ============================================
FROM base AS worker

# 复制 supervisord 配置
COPY config/supervisord.worker.conf /etc/supervisor/conf.d/supervisord.conf

# 使用 supervisord 启动
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]