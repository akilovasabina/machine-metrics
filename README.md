# Machine Metrics

A Python service that reports CPU usage, memory usage, and free disk space in Prometheus format.

## Run

From the project directory, start the service with Docker Compose:

```bash
docker compose up -d
```

## Check the service

Open these addresses in your browser:

- http://localhost:8000/health — returns `OK` when the service can read the system metrics.
- http://localhost:8000/metrics — shows the current metrics in Prometheus format.
- http://localhost:8000/statistics — shows the mean, minimum, maximum, and standard deviation over the last 10 minutes, 1 hour, 6 hours, and 24 hours.

The service records one sample per minute. History is stored in memory and starts over when the service restarts.