-- Initialize Heidi RPA Database Schema

-- Create presets table
CREATE TABLE IF NOT EXISTS presets (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    description TEXT,
    category VARCHAR(100) DEFAULT 'general',
    status VARCHAR(50) DEFAULT 'draft',
    steps JSONB DEFAULT '[]'::jsonb,
    steps_count INTEGER DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create images table
CREATE TABLE IF NOT EXISTS images (
    id VARCHAR(255) PRIMARY KEY,
    filename VARCHAR(500) NOT NULL,
    original_name VARCHAR(500) NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    size INTEGER NOT NULL,
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_presets_created_at ON presets(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_presets_updated_at ON presets(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_presets_status ON presets(status);
CREATE INDEX IF NOT EXISTS idx_presets_category ON presets(category);
CREATE INDEX IF NOT EXISTS idx_images_uploaded_at ON images(uploaded_at DESC);

-- Insert some sample data for testing
INSERT INTO presets (id, name, description, category, status, steps, steps_count, created_at, updated_at)
VALUES
    ('1', 'Epic EMR', 'Transfer Heidi notes to Epic electronic medical records system', 'general', 'active',
     '[{"order": 1, "action": "click", "stepImage": ""}, {"order": 2, "action": "paste", "stepImage": ""}, {"order": 3, "action": "click", "stepImage": ""}]'::jsonb,
     3, '2025-11-25T10:30:00Z'::timestamp, '2025-11-27T14:20:00Z'::timestamp),
    ('2', 'Cerner', 'Transfer Heidi notes to Cerner health information system', 'general', 'active',
     '[{"order": 1, "action": "click", "stepImage": ""}, {"order": 2, "action": "click", "stepImage": ""}, {"order": 3, "action": "paste", "stepImage": ""}, {"order": 4, "action": "click", "stepImage": ""}]'::jsonb,
     4, '2025-11-20T08:15:00Z'::timestamp, '2025-11-26T09:45:00Z'::timestamp)
ON CONFLICT (id) DO NOTHING;

-- Grant necessary permissions (if needed)
GRANT ALL PRIVILEGES ON TABLE presets TO heidiuser;
GRANT ALL PRIVILEGES ON TABLE images TO heidiuser;
