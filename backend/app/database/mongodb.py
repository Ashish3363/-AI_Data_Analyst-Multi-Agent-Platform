"""
MongoDB async connection management using Motor
"""
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "ai_data_analyst")

class Database:
    client: AsyncIOMotorClient = None
    db = None

db_instance = Database()

async def connect_to_mongo():
    db_instance.client = AsyncIOMotorClient(MONGO_URL)
    db_instance.db = db_instance.client[DB_NAME]
    print(f"[DB] Connected to MongoDB at {MONGO_URL}, database: {DB_NAME}")

async def close_mongo_connection():
    if db_instance.client:
        db_instance.client.close()
        print("[DB] MongoDB connection closed.")

def get_db():
    return db_instance.db
