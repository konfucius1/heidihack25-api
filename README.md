# Heidi RPA API

Backend API for the Heidi RPA automation platform built with FastAPI and PostgreSQL.

## Features

- RESTful API for managing RPA presets/sequences
- Image upload and storage functionality
- PostgreSQL database with asyncpg for async operations
- Docker containerization for easy deployment
- CORS enabled for frontend integration

## Tech Stack

- **Framework**: FastAPI 0.109.0
- **Database**: PostgreSQL 15
- **ORM/Driver**: asyncpg (async PostgreSQL driver)
- **Python**: 3.11

## Project Structure

```
heidihack25-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and routes
│   ├── models.py        # Pydantic models
│   └── database.py      # Database connection management
├── uploads/             # Image upload directory
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── init.sql            # Database initialization script
└── .env.example        # Environment variables template
```

## API Endpoints

### Presets/Sequences

- `POST /presets` - Create a new preset
- `GET /presets` - Get all presets
- `GET /presets/{preset_id}` - Get a preset by ID
- `PUT /presets/{preset_id}` - Update a preset
- `DELETE /presets/{preset_id}` - Delete a preset

### Images

- `POST /images/upload` - Upload an image file
- `GET /images/{image_id}` - Get an image by ID
- `DELETE /images/{image_id}` - Delete an image

### Health Check

- `GET /` - API health check

## Getting Started

### Prerequisites

- Docker and Docker Compose
- OR Python 3.11+ and PostgreSQL 15

### Running with Docker (Recommended)

1. Clone the repository and navigate to the API directory:
   ```bash
   cd heidihack25-api
   ```

2. Start the services:
   ```bash
   docker-compose up -d
   ```

3. The API will be available at `http://localhost:8000`

4. View logs:
   ```bash
   docker-compose logs -f app
   ```

5. Stop the services:
   ```bash
   docker-compose down
   ```

### Running Locally (Without Docker)

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up PostgreSQL and create the database:
   ```bash
   createdb heidi_rpa
   psql heidi_rpa < init.sql
   ```

4. Set environment variables:
   ```bash
   export DATABASE_URL=postgresql://heidiuser:heidipass@localhost:5432/heidi_rpa
   ```

5. Run the application:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Environment Variables

See `.env.example` for all available configuration options.

Key variables:
- `DATABASE_URL` - PostgreSQL connection string
- `API_HOST` - API host (default: 0.0.0.0)
- `API_PORT` - API port (default: 8000)
- `ALLOWED_ORIGINS` - CORS allowed origins

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Database Schema

### Presets Table
- `id` (VARCHAR, Primary Key)
- `name` (VARCHAR)
- `description` (TEXT)
- `category` (VARCHAR)
- `status` (VARCHAR)
- `steps` (JSONB)
- `steps_count` (INTEGER)
- `created_at` (TIMESTAMP)
- `updated_at` (TIMESTAMP)

### Images Table
- `id` (VARCHAR, Primary Key)
- `filename` (VARCHAR)
- `original_name` (VARCHAR)
- `mime_type` (VARCHAR)
- `size` (INTEGER)
- `uploaded_at` (TIMESTAMP)

## Frontend Integration

Update your frontend API service to point to this backend:

```javascript
// In heidihack25-frontend/src/services/api.js
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
```

Then uncomment the actual API calls and remove the mock implementations.

## Development

The application uses hot-reload in development mode. Any changes to the code will automatically restart the server.

## Testing

To test the API endpoints:

```bash
# Health check
curl http://localhost:8000/

# Get all presets
curl http://localhost:8000/presets

# Create a preset
curl -X POST http://localhost:8000/presets \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Preset", "description": "Test", "steps": []}'

# Upload an image
curl -X POST http://localhost:8000/images/upload \
  -F "file=@/path/to/image.png"
```

## License

MIT
