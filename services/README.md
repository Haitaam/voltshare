# Services

Each microservice of VoltShare gets its own subfolder here.

## Expected layout

```text
services/
└── <service-name>/
    ├── README.md   # responsibility, API, owned data, dependencies
    ├── src/
    └── tests/
```

## Provisional service catalogue

These names are proposals for the architecture phase, not implemented code yet.

| Service | Responsibility |
| --- | --- |
| `identity` | Users, organisations, authentication and authorization |
| `chargers` | Charger registry, status and OCPP integration |
| `booking` | Availability, reservations and session lifecycle |
| `optimization` | Smart scheduling and load balancing |
| `billing` | Pricing, payments and invoices |
| `notifications` | Email / push notifications |
| `observability` | Telemetry, logs, metrics and alerts |

## Rules

- Each service owns its data; no direct access to another service's database.
- Services communicate through documented APIs or events.
- No credentials are committed — use environment variables and `.env.example` files.
