FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/kh
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 kh \
    && useradd --uid 10001 --gid kh --no-create-home --shell /usr/sbin/nologin kh \
    && install -d -o kh -g kh -m 0700 /srv/kh/instance
COPY app.py storage.py wsgi.py ./
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=25s --timeout=4s --start-period=8s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health',timeout=3).close()"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "90", "wsgi:app"]
