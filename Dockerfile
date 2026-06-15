FROM python:3.12-slim

WORKDIR /app

# Install xurl
RUN apt-get update && apt-get install -y curl && \
    curl -fsSL https://raw.githubusercontent.com/xdevplatform/xurl/main/install.sh | bash && \
    mv ~/.local/bin/xurl /usr/local/bin/xurl && \
    apt-get clean

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create data directory
RUN mkdir -p data

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
