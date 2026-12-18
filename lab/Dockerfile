FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /lab
COPY harness.txt .
RUN python -m pip install --disable-pip-version-check --no-cache-dir --require-hashes --only-binary=:all: -r harness.txt
COPY build_wheels.py .
RUN python -I build_wheels.py
COPY cases.json trial.py ./
COPY fixtures/ fixtures/
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
USER 10001:10001
ENTRYPOINT ["python","-I","-B","trial.py"]
