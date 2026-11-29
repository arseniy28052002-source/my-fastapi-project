# Версия Python
FROM python:3.11-slim

# Рабочая папка внутри контейнера
WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

# Папка для хранения базы данных (подключается как том)
VOLUME /app/data

# Порт
EXPOSE 8000

# Команда для запуска
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
