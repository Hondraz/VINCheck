FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8092 DATA_DIR=/data
WORKDIR /app
COPY app.py index.html app.js app.css icon.svg ./
RUN useradd --system --no-create-home --uid 10001 vincheck \
    && mkdir -p /data && chown -R vincheck:vincheck /app /data
USER vincheck
VOLUME ["/data"]
EXPOSE 8092
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8092')+'/api/health', timeout=4)" || exit 1
CMD ["python", "app.py"]
