FROM python:3.12-slim
WORKDIR /app
COPY speech/requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY speech/*.py ./
ENV HF_HOME=/models
VOLUME /models
CMD ["uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8790"]
