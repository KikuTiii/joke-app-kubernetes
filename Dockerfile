FROM python:3-slim

WORKDIR /app

RUN pip install Flask

COPY . .

CMD ["python", "app.py"]