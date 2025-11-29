import os
from typing import AsyncGenerator
import asyncpg
from asyncpg.pool import Pool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://heidiuser:heidipass@postgres:5432/heidi_rpa"
)

pool: Pool = None


async def get_pool() -> Pool:
    """Get the database connection pool"""
    global pool
    if pool is None:
        pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    return pool


async def close_pool():
    """Close the database connection pool"""
    global pool
    if pool:
        await pool.close()
        pool = None


async def get_db_connection() -> AsyncGenerator:
    """Dependency to get a database connection from the pool"""
    pool = await get_pool()
    async with pool.acquire() as connection:
        yield connection
