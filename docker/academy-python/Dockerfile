FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLBACKEND=Agg

WORKDIR /opt/academy
COPY docker/academy-python/requirements.txt /opt/academy/requirements.txt
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r /opt/academy/requirements.txt \
    && python -c "import numpy, pandas, scipy, matplotlib, sklearn; print('Academy data-science image ready')" \
    && rm -rf /root/.cache/pip

USER 65534:65534
WORKDIR /tmp
