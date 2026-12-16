FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN mkdir -p data && curl -sL -o /tmp/d.zip https://github.com/neeraj0786/aiopen-r2-datasets/releases/download/tomato-ads-v1/tomato_ads_v1.zip && unzip -q /tmp/d.zip -d data && rm /tmp/d.zip
COPY load.py app.py ./
RUN python load.py && rm -rf data
ENV AWS_REGION=ap-south-1
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
