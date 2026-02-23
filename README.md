# 🏠 Property Price Data Platform

> A scalable two-microservice system for ingesting and analyzing UK HM Land Registry Price Paid Dataset (PPD) data.

---

## 🚀 Overview

This project implements a production-style architecture composed of two independent microservices:

- **Microservice 1 – Data Ingestion**
- **Microservice 2 – Property Price Analytics**

The system is designed to optimize both:

- ⚡ **Latency** (fast analytical responses)
- 🔄 **Freshness** (real-time reflection of newly ingested data)

---

## 🏗️ Architecture

```mermaid
flowchart TD
    A[External Data URL] --> B[Microservice 1 - Ingestor]
    B --> C[(PostgreSQL 15)]
    C --> D[Microservice 2 - FastAPI Analytics API]
    D --> E[Client / Swagger UI]
```

---

## 📦 Microservice 1 – Data Ingestion

### Responsibilities

- Accept a file URL (any year)
- Download and stream the dataset
- Perform preprocessing & validation
- Store data using PostgreSQL `COPY`
- Ensure ENUM alignment with raw dataset values

### Key Design Decisions

- **Bulk ingestion via PostgreSQL COPY**
- **Streaming processing** (no full file memory load)
- **ENUM values match dataset codes exactly (`A`, `C`, `D`, etc.)**
- Storage abstraction for flexibility (filesystem or S3)

### Storage Abstraction

```
StorageBackend (Abstract)
│
├── FileSystemBackend
└── S3Backend
```

This enables:
- Easy backend switching
- Local development support
- Cloud scalability

---

## 📊 Microservice 2 – Property Price Analysis

### Endpoint

```
GET /analytics/avg-price
```

### Optional Filters

| Parameter      | Type    | Description |
|---------------|---------|-------------|
| starting_year | integer | Lower bound year |
| ending_year   | integer | Upper bound year |
| county        | string  | Exact match |
| town          | string  | Exact match |
| street        | string  | Exact match |

### Example Request

```
GET /analytics/avg-price?county=KENT&starting_year=2013
```

### Example Response

```json
{
  "avg_price": 312456.78,
  "count": 1042
}
```

---

## 🗄️ Database Design

### PostgreSQL 15

Chosen for:

- ACID guarantees
- Strong indexing capabilities
- Native ENUM support
- High-performance bulk ingestion
- Efficient aggregations

### Schema Highlights

Primary table:

```
price_paid_records
```

Key columns:

- `transaction_id` (PK)
- `price`
- `date_of_transfer`
- `county`
- `town_city`
- `street`
- ENUM-constrained fields

---

## ⚡ Performance Strategy

### 1️⃣ Latency Optimization

- Composite indexes:
  - `(county, town_city, street, date_of_transfer)`
  - `(county, date_of_transfer)`
- Range filtering:
  ```sql
  date_of_transfer >= start_date
  AND date_of_transfer < end_date_exclusive
  ```
- Avoids `EXTRACT(YEAR(...))` to preserve index usage
- Parameterized queries (SQL injection safe)

### 2️⃣ Freshness Optimization

- No materialized views
- No caching layer
- Direct querying of base table
- Newly ingested data available immediately after commit

Freshness = Near real-time

---

## 🐳 Running the Project

### Start all services

### 1️⃣ Start Infrastructure
```bash
docker-compose up
```

This launches:

- PostgreSQL
- Database setup job
- FastAPI analytics service

### Access API

Swagger UI:

```
http://localhost:8000/docs
```

---

### 2️⃣ Run Data Ingestion (Microservice 1)
Microservice 1 downloads and ingests property data into PostgreSQL.

Run the ingestion service:

```bash
PYTHONPATH=src python src/ingestor/main.py ingest \
  --url "http://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-2023.csv"```


### 3️⃣ Query Analytics (Microservice 2)
After ingestion, query the analytics API:

Example:
```bash
curl "http://localhost:8000/analytics/avg-price?county=WILTSHIRE&starting_year=2013"```

## 🔧 Environment Variables

Configured via `.env` or Docker:

```
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_HOST
POSTGRES_PORT
```

---

## 🧪 Example Test

```bash
curl "http://localhost:8000/analytics/avg-price?county=KENT&starting_year=2013"
```

---

## 📁 Project Structure

```
src/
│
├── app.py
├── analyzer/
│   ├── repo.py
│
├── db/
│   ├── models.py
│   ├── setup.py
│   ├── settings.py
│
└── ingestor/
    ├── download_client.py
    ├── storage_backend.py
    ├── storage_to_pg.py
    └── main.py
```

---

## 🧠 Design Tradeoffs

### Why direct querying instead of materialized views?

The assignment prioritizes **freshness**.  
Materialized views introduce refresh latency.  
Indexed direct querying provides both freshness and low latency.

### Why PostgreSQL instead of columnar storage?

- Balanced ingestion + analytical workloads
- Simpler operational model
- Strong transactional guarantees

---

## 📈 Future Improvements

- Table partitioning by year
- Read replicas for analytics scaling
- Async ingestion workers
- Trigram indexes for partial text search
- Materialized aggregate tables (if freshness constraints relax)

---

## 🛠️ Tech Stack

- Python 3.11
- FastAPI
- PostgreSQL 15
- psycopg2
- SQLAlchemy
- Pydantic Settings
- Docker Compose

---

## ✅ Summary

This platform:

- Cleanly separates ingestion and analytics concerns
- Ensures durability and real-time freshness
- Optimizes latency through indexing strategy
- Is fully containerized and production-ready in design

It balances simplicity, performance, and scalability while meeting the evaluation criteria of the assignment.