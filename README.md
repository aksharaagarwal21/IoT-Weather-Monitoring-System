# IoT Weather Monitoring System

A real-time weather dashboard that streams readings from a network of simulated IoT sensors and processes them with data aggregation algorithms.

## Features

- Simulated sensors reporting temperature, humidity, pressure, wind speed, rainfall, UV index and air quality
- Live updates over WebSockets (Socket.IO)
- Five aggregation algorithms to compare: simple, exponential and weighted moving averages, a median filter and min/max envelope tracking
- Threshold alerts with history and acknowledgement
- Trends, statistics and a simulated 7-day forecast
- Per-sensor configuration and an adjustable streaming interval

## Tech stack

Python · Flask · Flask-SocketIO · HTML, CSS and JavaScript

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000.
