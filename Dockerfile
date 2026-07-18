FROM python:3.12-slim

WORKDIR /app

COPY vconsole_common.py .
COPY vconsoled.py .

EXPOSE 8765

CMD ["python", "vconsoled.py", "--host", "0.0.0.0", "--port", "8765"]
