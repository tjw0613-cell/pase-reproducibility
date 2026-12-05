# Docker Official Image, linux/amd64, Python 3.13.7 on Debian Bookworm.
FROM python:3.13.7-bookworm@sha256:dff7bf7639ce459600e6e042228480eb9b6c627ce590e282c9b1d7c03fcad30b

WORKDIR /pase
COPY workflows/h/bootstrap-linux-py313.txt workflows/h/requirements-linux-py313.txt workflows/h/pase-1.2.0.txt /locks/
RUN python -m pip install --no-cache-dir --require-hashes -r /locks/bootstrap-linux-py313.txt && \
    python -m pip install --no-cache-dir --require-hashes --no-build-isolation -r /locks/requirements-linux-py313.txt && \
    python -m pip install --no-cache-dir --require-hashes --no-deps -r /locks/pase-1.2.0.txt && \
    python -m pip check

ENV MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
ENTRYPOINT ["snakemake"]
