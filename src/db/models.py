# models.py

import enum
from sqlalchemy import (
    Column, Integer, String, Date, Enum, DateTime, Text, func, Index)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
# ------------------------
# ENUM Definitions
# ------------------------

class PropertyType(str, enum.Enum):
    D = "D"  # Detached
    S = "S"  # Semi-detached
    T = "T"  # Terraced
    F = "F"  # Flat
    O = "O"  # Other


class OldNew(str, enum.Enum):
    Y = "Y"
    N = "N"


class Duration(str, enum.Enum):
    F = "F"
    L = "L"


class PPDCategory(str, enum.Enum):
    A = "A"
    B = "B"


class RecordStatus(str, enum.Enum):
    A = "A"  # Addition
    C = "C"  # Change
    D = "D"  # Delete

# ------------------------
# ORM Model
# ------------------------

class PricePaidRecord(Base):
    __tablename__ = "price_paid_records"

    transaction_id = Column(String(50), primary_key=True)
    price = Column(Integer, nullable=False)
    date_of_transfer = Column(Date, nullable=False)
    postcode = Column(String(10), index=True)
    property_type = Column(Enum(PropertyType, name="property_type_enum"), nullable=False)
    old_new = Column(Enum(OldNew, name="old_new_enum"), nullable=False)
    duration = Column(Enum(Duration, name="duration_enum"), nullable=False)
    paon = Column(String(100))
    saon = Column(String(100))
    street = Column(String(255), index=True)
    locality = Column(String(255))
    town_city = Column(String(255), index=True)
    district = Column(String(255), index=True)
    county = Column(String(255))
    ppd_category_type = Column(Enum(PPDCategory, name="ppd_category_enum"), nullable=False)
    record_status = Column(Enum(RecordStatus, name="record_status_enum"), nullable=True)

    __table_args__ = (
        # Date index (range queries)
        Index("idx_ppd_date", "date_of_transfer"),

        # Common filter patterns
        Index("idx_ppd_county_date", "county", "date_of_transfer"),
        Index("idx_ppd_town_date", "town_city", "date_of_transfer"),
        Index("idx_ppd_street_date", "street", "date_of_transfer"),

        # Highly selective composite index (best for combined filters)
        Index(
            "idx_ppd_location_full",
            "county",
            "town_city",
            "street",
            "date_of_transfer"
        ),
    )

    class IngestionJob(Base):
        __tablename__ = "ingestion_jobs"

        id = Column(Integer, primary_key=True)
        file_key = Column(String(512), nullable=False)
        table_name = Column(String(255), nullable=False)
        status = Column(String(50), default="pending", nullable=False)
        rows_loaded = Column(Integer, default=0)
        error = Column(Text, nullable=True)
        created_at = Column(DateTime(timezone=True), server_default=func.now())