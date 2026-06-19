CREATE DATABASE IF NOT EXISTS parenting_ai;
USE parenting_ai;

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'user',
    created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    title VARCHAR(255),
    created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS queries (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    query_text TEXT NOT NULL,
    rewritten_query TEXT,
    answer_text MEDIUMTEXT,
    citations_json JSON,
    verification_json JSON,
    created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id VARCHAR(36) PRIMARY KEY,
    query_id VARCHAR(36) NOT NULL,
    rating INT NOT NULL,
    comment TEXT,
    created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS metrics (
    id VARCHAR(36) PRIMARY KEY,
    query_id VARCHAR(36),
    metric_name VARCHAR(120) NOT NULL,
    metric_value_json JSON NOT NULL,
    created_at VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id VARCHAR(36) PRIMARY KEY,
    source VARCHAR(255) NOT NULL,
    title VARCHAR(255) NOT NULL,
    chunk_index INT NOT NULL,
    tags TEXT,
    created_at VARCHAR(40) NOT NULL
);

-- Compatibility table for the original demo query: SELECT * FROM logs;
CREATE TABLE IF NOT EXISTS logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    query TEXT,
    response MEDIUMTEXT,
    created_at DATETIME NOT NULL
);