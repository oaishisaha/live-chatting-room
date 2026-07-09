from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 1. Define the database file name (SQLite will create this automatically!)
SQLALCHEMY_DATABASE_URL = "sqlite:///./pinnacle_chat.db"

# 2. Create the engine (check_same_thread is needed for SQLite)
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# 3. Create a session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. Create a base class for our models
Base = declarative_base()