FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY web .

EXPOSE 8000

CMD ["gunicorn", "--config", "gunicorn.conf.py", "application.wsgi:application"]