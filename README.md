# Bastion

**Real-Time Portfolio Intelligence Platform**

A full-stack financial analytics platform that provides real-time portfolio tracking, risk analysis, AI-powered insights, and interactive visualizations. Built with a microservices architecture to demonstrate production-grade software engineering practices.

## Architecture

Bastion consists of four backend microservices, a modern React frontend, and supporting infrastructure:

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Next.js    │     │  Market Data │     │  Portfolio   │
│   Frontend   │────▶│   Service    │     │   Service    │
│              │     │  (FastAPI)   │     │  (FastAPI)   │
└──────────────┘     └──────┬───────┘     └──────┬───────┘
                            │                     │
                       Redis Pub/Sub ─────────────┤
                            │                     │
                     ┌──────┴───────┐     ┌───────┴──────┐
                     │  Analytics   │     │   Insight    │
                     │   Service    │     │   Service    │
                     │  (FastAPI)   │     │  (FastAPI)   │
                     └──────────────┘     └──────────────┘
```

### Services

| Service | Description | Port |
|---------|-------------|------|
| **Market Data** | Real-time price ingestion, caching, WebSocket streaming | 8000 |
| **Portfolio** | Authentication, portfolio management, transaction recording | 8001 |
| **Analytics** | Risk metrics (VaR, Sharpe), backtesting, portfolio optimization | 8002 |
| **Insight** | AI-powered analysis, anomaly detection, alerts | 8003 |

### Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2
- **Frontend:** Next.js 14, TypeScript, Tailwind CSS, shadcn/ui
- **Database:** PostgreSQL 16, Redis 7
- **Infrastructure:** Docker Compose, Nginx, GitHub Actions
- **Monitoring:** Prometheus, Grafana
- **Testing:** pytest, Vitest, Playwright

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.12+
- Node.js 20+

### Development

```bash
# Clone the repository
git clone https://github.com/yourusername/bastion.git
cd bastion

# Copy environment variables
cp .env.example .env

# Start all services
make dev

# Run tests
make test

# Run linting
make lint
```

The application will be available at `http://localhost`.

## Key Features

- **Real-Time Dashboard** - Live portfolio valuations with WebSocket-powered updates
- **Risk Analytics** - VaR (Historical, Parametric, Monte Carlo), Sharpe, Sortino, Beta
- **Bloomberg Terminal Mode** - Keyboard-driven command interface for power users
- **AI Portfolio Analyst** - LLM-powered insights and conversational portfolio Q&A
- **Interactive Risk Heat Map** - Visual risk decomposition with what-if analysis
- **Backtesting Time Machine** - Animated historical performance replay

## Project Structure

```
bastion/
├── services/
│   ├── market-data/        # Market data ingestion & distribution
│   ├── portfolio/          # Auth, portfolio management, transactions
│   ├── analytics/          # Risk calculations, backtesting, optimization
│   └── insight/            # AI insights, alerts, sentiment analysis
├── frontend/               # Next.js 14 application
├── shared/                 # Shared Python libraries
├── infrastructure/         # Docker, Nginx, monitoring configs
└── docs/                   # Architecture docs, ADRs, API specs
```

Each backend service follows Clean Architecture with four layers:
- **Domain** - Business entities, value objects, repository interfaces
- **Application** - Use cases, DTOs, command/query handlers
- **Infrastructure** - Database implementations, external API clients, messaging
- **API** - HTTP routes, WebSocket handlers, middleware

## License

MIT
