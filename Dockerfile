From python:3

WORKDIR /app

RUN pip install Flask

COPY . .

CMD ["python", "app.py"]