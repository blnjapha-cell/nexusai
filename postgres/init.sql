-- NexusAI PostgreSQL initialisation script
-- Runs once when the container first starts

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Indexes created after SQLAlchemy creates tables
CREATE INDEX IF NOT EXISTS idx_trades_symbol     ON trades(symbol);
CREATE INDEX IF NOT EXISTS idx_trades_created    ON trades(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_signals_symbol    ON signals(symbol);
CREATE INDEX IF NOT EXISTS idx_portfolio_time    ON portfolio_snapshots(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_logs_created      ON system_logs(created_at DESC);

-- Seed data for testing
INSERT INTO system_logs(level, module, message, created_at)
VALUES
    ('INFO',    'system',  'NexusAI database initialised',    NOW()),
    ('SUCCESS', 'system',  'All tables created successfully',  NOW()),
    ('INFO',    'trading', 'Paper trading mode active',        NOW())
ON CONFLICT DO NOTHING;
