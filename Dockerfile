# 1. Használjunk egy könnyű Python alaprendszert
FROM python:3.9-slim

# 2. Telepítsük a szükséges rendszerelemeket (FFmpeg!)
# Ez a Linuxos parancs, a felhő szerver érteni fogja.
RUN apt-get update && \
    apt-get install -y ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# 3. Munka könyvtár beállítása
WORKDIR /app

# 4. Python csomagok telepítése a listából
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. A többi kód bemásolása
COPY . .

# 6. Az alkalmazás indítása Gunicorn szerverrel
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--timeout", "120", "app:app"]