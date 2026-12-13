FROM python@sha256:e5c9fa26ffb76e11e0f054f30dc2523a2f9693f0c36c0cf1e39b27e152d899fc
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY kit.json prepare.py kit.zip ./
RUN python prepare.py kit.zip /kit && python /kit/verify_package.py && rm kit.zip
COPY assessment.py server.py client.py rehearse.py verify_receipt.py ./
COPY tests/ tests/
USER 65532:65532
EXPOSE 9009
ENTRYPOINT ["python", "/app/server.py"]
