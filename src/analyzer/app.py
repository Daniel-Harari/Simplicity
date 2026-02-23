from fastapi import FastAPI, Query, HTTPException
from typing import Optional

from analyzer.repo import PPDAnalyticsRepository
from db.settings import settings
import uvicorn

app = FastAPI()


@app.get("/analytics/avg-price")
def avg_price(
    starting_year: Optional[int] = Query(None),
    ending_year: Optional[int] = Query(None),
    county: Optional[str] = Query(None),
    town: Optional[str] = Query(None),
    street: Optional[str] = Query(None),
):
    try:
        return PPDAnalyticsRepository.avg_price_and_count(
            pg_dsn=settings.psycopg_dsn,
            starting_year=starting_year,
            ending_year=ending_year,
            county=county,
            town=town,
            street=street,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("health")
def health():
    return {"status": "ok"}

if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=8000)