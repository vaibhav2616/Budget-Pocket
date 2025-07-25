"""FastAPI + SQLite backend for Budget Pocket API."""

from __future__ import annotations

import re
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DB_PATH = BASE_DIR / "data" / "budget.db"

TxType = Literal["income", "expense"]
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")

SEED_TRANSACTIONS: list[tuple[str, str, float, str, str]] = [
    ("income", "Allowance / Paycheck", 15000.00, "Monthly starter budget", "2026-03-01"),
    ("expense", "Groceries", 2450.00, "Weekly market run", "2026-03-02"),
    ("expense", "Learning", 499.00, "Python web course subscription", "2026-03-04"),
    ("expense", "Coffee & Snacks", 185.00, "Study cafe session", "2026-03-05"),
]


class TransactionIn(BaseModel):
    """Validated payload for creating or replacing a transaction."""

    tx_type: TxType
    category: str = Field(..., max_length=40)
    amount: float = Field(..., gt=0, le=1_000_000)
    note: str = Field(default="", max_length=200)
    tx_date: str

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be empty.")
        return cleaned

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str) -> str:
        return value.strip()

    @field_validator("tx_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("Date must use YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned


class TransactionOut(BaseModel):
    """Serialized transaction record."""

    id: int
    tx_type: TxType
    category: str
    amount: float
    note: str
    tx_date: str
    created_at: str


