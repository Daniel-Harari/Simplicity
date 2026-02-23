from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple, Dict, Any

import psycopg2


@dataclass
class Filters:
    starting_year: Optional[int] = None
    ending_year: Optional[int] = None
    county: Optional[str] = None
    town: Optional[str] = None
    street: Optional[str] = None


def _year_bounds(starting_year: Optional[int], ending_year: Optional[int]) -> Tuple[Optional[date], Optional[date]]:
    if starting_year is not None and ending_year is not None and starting_year > ending_year:
        raise ValueError("starting_year cannot be greater than ending_year")

    start_date = date(starting_year, 1, 1) if starting_year else None
    # exclusive end bound for index-friendly range scans
    end_date_exclusive = date(ending_year + 1, 1, 1) if ending_year else None
    return start_date, end_date_exclusive


class PPDAnalyticsRepository:
    @staticmethod
    def avg_price_and_count(
            pg_dsn: str,
            starting_year: Optional[int] = None,
            ending_year: Optional[int] = None,
            county: Optional[str] = None,
            town: Optional[str] = None,
            street: Optional[str] = None,
    ) -> Dict[str, Any]:

        conditions = []
        params = {}

        # Year bounds (index friendly)
        if starting_year:
            params["start_date"] = date(starting_year, 1, 1)
            conditions.append("date_of_transfer >= %(start_date)s")

        if ending_year:
            params["end_date"] = date(ending_year + 1, 1, 1)
            conditions.append("date_of_transfer < %(end_date)s")

        if county:
            params["county"] = county.strip()
            conditions.append("county = %(county)s")

        if town:
            params["town"] = town.strip()
            conditions.append("town_city = %(town)s")

        if street:
            params["street"] = street.strip()
            conditions.append("street = %(street)s")

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT
                AVG(price)::numeric(12,2) AS avg_price,
                COUNT(*)::bigint AS count
            FROM price_paid_records
            {where_clause};
        """

        with psycopg2.connect(pg_dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                avg_price, count = cur.fetchone()

        return {
            "avg_price": float(avg_price) if avg_price else None,
            "count": count,
        }