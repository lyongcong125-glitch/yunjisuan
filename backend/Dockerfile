# ── Stage 1: 安装依赖 ─────────────────────────────────
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
# 将依赖安装到 /build/packages，不污染运行时镜像
RUN pip install --no-cache-dir -r requirements.txt --target /build/packages

# ── Stage 2: 运行时镜像（更小） ──────────────────────
FROM python:3.11-slim
WORKDIR /app
# 只复制依赖包和代码，不包含 pip/编译工具
COPY --from=builder /build/packages /app/packages
COPY . .
# gunicorn 需安装在系统路径下以供执行
RUN pip install --no-cache-dir gunicorn==21.2.0
ENV PYTHONPATH=/app/packages
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
