"""
Database configuration and connection management
"""

import databases
import sqlalchemy
from sqlalchemy.ext.declarative import declarative_base
from config import settings

# Database URL
DATABASE_URL = settings.DATABASE_URL

# Create database instance
database = databases.Database(DATABASE_URL)

# Create SQLAlchemy engine
engine = sqlalchemy.create_engine(DATABASE_URL)

# Create metadata instance
metadata = sqlalchemy.MetaData()

# Create declarative base
Base = declarative_base()

# Database dependency
async def get_database():
    return database
