from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ScraperJob(Base):
    __tablename__ = "scraper_jobs"

    id = Column(String, primary_key=True)
    scraper_name = Column(String, nullable=False)
    status = Column(String, default="pending")
    params = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)


class ScraperResult(Base):
    __tablename__ = "scraper_results"

    id = Column(String, primary_key=True)
    job_id = Column(String, nullable=False)
    source = Column(String, nullable=False)
    data = Column(JSON, default=list)
    files = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
