FROM python:3.10-slim

WORKDIR /app

# ATUALIZAÇÃO: Trocamos 'libgl1-mesa-glx' por 'libgl1' e 'libglib2.0-0'
# que são os pacotes modernos para processamento de imagem no Debian novo
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p temp_uploads && chmod 777 temp_uploads

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]