FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --progress-bar off -r requirements.txt
COPY devices.yml template.j2 generate.py ./
CMD ["python", "generate.py"]
