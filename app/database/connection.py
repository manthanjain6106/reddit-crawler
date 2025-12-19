"""MongoDB connection manager with async support."""
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
from app.core.config import settings


class Database:
    """MongoDB database connection manager."""
    
    client: Optional[AsyncIOMotorClient] = None
    database = None


db = Database()


async def connect_to_mongo():
    """Create database connection and set up indexes."""
    try:
        db.client = AsyncIOMotorClient(settings.MONGODB_URI)
        db.database = db.client[settings.MONGODB_DB_NAME]
        # Test connection
        await db.client.admin.command('ping')
        print(f"Connected to MongoDB: {settings.MONGODB_DB_NAME}")
        
        # Create indexes for better performance
        await _create_indexes()
    except Exception as e:
        print(f"Failed to connect to MongoDB: {e}")
        raise


async def _create_indexes():
    """Create database indexes for better query performance."""
    try:
        # Index on session_id for user_sessions (unique)
        await db.database.user_sessions.create_index("session_id", unique=True)
        
        # Index on session_id for chat_history
        await db.database.chat_history.create_index("session_id")
        
        # Index on created_at for sorting
        await db.database.user_sessions.create_index("created_at")
        await db.database.chat_history.create_index("created_at")
        await db.database.crawl_results.create_index("created_at")
        
        print("Database indexes created successfully")
    except Exception as e:
        print(f"Warning: Failed to create indexes: {e}")


async def close_mongo_connection():
    """Close database connection."""
    if db.client:
        db.client.close()
        print("Disconnected from MongoDB")


async def get_database():
    """Get database instance."""
    if db.database is None:
        await connect_to_mongo()
    return db.database


async def health_check() -> bool:
    """Check MongoDB connection health."""
    try:
        if db.client is None:
            return False
        await db.client.admin.command('ping')
        return True
    except Exception:
        return False

