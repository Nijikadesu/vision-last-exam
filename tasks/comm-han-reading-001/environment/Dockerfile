ARG VLE_BASE=python:3.11-slim
FROM ${VLE_BASE}

RUN python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: \
    numpy==2.4.6 pillow==13.0.0 scipy==1.17.1 opencv-python-headless==5.1.0.95

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
