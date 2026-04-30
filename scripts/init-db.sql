-- Ruminate-Engine Database Initialization
-- This script runs automatically when the PostgreSQL container starts for the first time.

-- Enable pgvector extension (required for vector similarity search)
CREATE EXTENSION IF NOT EXISTS vector;

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE ruminate_db TO postgres;
