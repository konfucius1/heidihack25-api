import os
import json
from datetime import datetime
from typing import List
from uuid import uuid4
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import asyncpg
import boto3
from botocore.exceptions import ClientError

from app.database import get_pool, close_pool, get_db_connection
from app.models import (
    PresetCreate,
    PresetUpdate,
    PresetResponse,
    PresetListItem,
    ImageUploadResponse,
    MessageResponse,
)

app = FastAPI(
    title="Heidi RPA API",
    description="Backend API for Heidi RPA automation platform",
    version="1.0.0"
)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cloudflare R2 configuration
R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID", "")
R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID", "")
R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY", "")
R2_BUCKET_NAME = os.getenv("R2_BUCKET_NAME", "")
R2_PUBLIC_URL = os.getenv("R2_PUBLIC_URL", "https://pub-20e40d03340f4605b91ef74246e6d487.r2.dev")

# Initialize R2 client
s3_client = None
if R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY and R2_ACCOUNT_ID:
    s3_client = boto3.client(
        's3',
        endpoint_url=f'https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com',
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        region_name='auto'
    )


def upload_config_to_r2(preset_name: str, steps: list) -> bool:
    """
    Upload config.json to R2 for RPA client download

    Args:
        preset_name: Name of the preset (e.g., "Epic EMR")
        steps: List of step dictionaries

    Returns:
        bool: True if upload successful, False otherwise
    """
    if not s3_client:
        return False

    try:
        # Sanitize preset name for directory
        profile_dir = preset_name.lower().replace(" ", "-").replace("_", "-")

        # Create config.json structure
        config = {
            "profile": preset_name,
            "steps": steps
        }

        # Convert to JSON
        config_json = json.dumps(config, indent=2)

        # Upload to R2
        r2_key = f"{profile_dir}/config.json"
        s3_client.put_object(
            Bucket=R2_BUCKET_NAME,
            Key=r2_key,
            Body=config_json.encode('utf-8'),
            ContentType='application/json',
        )

        return True
    except Exception as e:
        print(f"Failed to upload config.json: {str(e)}")
        return False


@app.on_event("startup")
async def startup():
    """Initialize database connection pool on startup"""
    await get_pool()
    print("Database connection pool created")


@app.on_event("shutdown")
async def shutdown():
    """Close database connection pool on shutdown"""
    await close_pool()
    print("Database connection pool closed")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Heidi RPA API",
        "version": "1.0.0"
    }


# ==================== Presets/Sequences Endpoints ====================

@app.post("/presets", response_model=PresetResponse, response_model_by_alias=True, status_code=201)
async def create_preset(
    preset: PresetCreate,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Create a new preset/sequence"""
    preset_id = str(uuid4())
    now = datetime.utcnow()

    # Convert steps to JSON
    steps_json = json.dumps([step.model_dump() for step in preset.steps])

    try:
        await db.execute(
            """
            INSERT INTO presets (id, name, description, category, status, steps, steps_count, created_at, updated_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """,
            preset_id,
            preset.name,
            preset.description,
            preset.category,
            "draft",
            steps_json,
            len(preset.steps),
            now,
            now
        )

        # Upload config.json to R2 for RPA client
        steps_list = [step.model_dump(by_alias=True, exclude_none=True) for step in preset.steps]
        upload_config_to_r2(preset.name, steps_list)

        return PresetResponse(
            id=preset_id,
            name=preset.name,
            description=preset.description,
            category=preset.category,
            status="draft",
            steps_count=len(preset.steps),
            steps=steps_list,
            created_at=now,
            updated_at=now
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create preset: {str(e)}")


@app.get("/presets", response_model=List[PresetListItem], response_model_by_alias=True)
async def get_all_presets(
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Get all presets"""
    try:
        rows = await db.fetch(
            """
            SELECT id, name, description, category, status, steps_count, created_at, updated_at
            FROM presets
            ORDER BY updated_at DESC
            """
        )

        return [
            PresetListItem(
                id=row["id"],
                name=row["name"],
                description=row["description"],
                category=row["category"],
                status=row["status"],
                steps_count=row["steps_count"],
                created_at=row["created_at"],
                updated_at=row["updated_at"]
            )
            for row in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch presets: {str(e)}")


@app.get("/presets/{preset_id}", response_model=PresetResponse, response_model_by_alias=True)
async def get_preset_by_id(
    preset_id: str,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Get a single preset by ID"""
    try:
        row = await db.fetchrow(
            """
            SELECT id, name, description, category, status, steps, steps_count, created_at, updated_at
            FROM presets
            WHERE id = $1
            """,
            preset_id
        )

        if not row:
            raise HTTPException(status_code=404, detail="Preset not found")

        return PresetResponse(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            category=row["category"],
            status=row["status"],
            steps_count=row["steps_count"],
            steps=json.loads(row["steps"]) if row["steps"] else [],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch preset: {str(e)}")


@app.put("/presets/{preset_id}", response_model=PresetResponse, response_model_by_alias=True)
async def update_preset(
    preset_id: str,
    preset_update: PresetUpdate,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Update an existing preset"""
    try:
        # Check if preset exists
        existing = await db.fetchrow("SELECT id FROM presets WHERE id = $1", preset_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Preset not found")

        # Build dynamic update query
        update_fields = []
        values = []
        param_count = 1

        if preset_update.name is not None:
            update_fields.append(f"name = ${param_count}")
            values.append(preset_update.name)
            param_count += 1

        if preset_update.description is not None:
            update_fields.append(f"description = ${param_count}")
            values.append(preset_update.description)
            param_count += 1

        if preset_update.category is not None:
            update_fields.append(f"category = ${param_count}")
            values.append(preset_update.category)
            param_count += 1

        if preset_update.status is not None:
            update_fields.append(f"status = ${param_count}")
            values.append(preset_update.status)
            param_count += 1

        if preset_update.steps is not None:
            steps_json = json.dumps([step.model_dump(by_alias=True, exclude_none=True) for step in preset_update.steps])
            update_fields.append(f"steps = ${param_count}")
            values.append(steps_json)
            param_count += 1
            update_fields.append(f"steps_count = ${param_count}")
            values.append(len(preset_update.steps))
            param_count += 1

        # Always update updated_at
        now = datetime.utcnow()
        update_fields.append(f"updated_at = ${param_count}")
        values.append(now)
        param_count += 1

        # Add preset_id for WHERE clause
        values.append(preset_id)

        query = f"""
            UPDATE presets
            SET {', '.join(update_fields)}
            WHERE id = ${param_count}
            RETURNING id, name, description, category, status, steps, steps_count, created_at, updated_at
        """

        row = await db.fetchrow(query, *values)

        # Upload config.json to R2 for RPA client
        steps_list = json.loads(row["steps"]) if row["steps"] else []
        upload_config_to_r2(row["name"], steps_list)

        return PresetResponse(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            category=row["category"],
            status=row["status"],
            steps_count=row["steps_count"],
            steps=steps_list,
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update preset: {str(e)}")


@app.delete("/presets/{preset_id}", response_model=MessageResponse)
async def delete_preset(
    preset_id: str,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Delete a preset"""
    try:
        result = await db.execute(
            "DELETE FROM presets WHERE id = $1",
            preset_id
        )

        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="Preset not found")

        return MessageResponse(message=f"Preset {preset_id} deleted successfully")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete preset: {str(e)}")


# ==================== Images Endpoints ====================

@app.post("/images/upload", response_model=ImageUploadResponse, response_model_by_alias=True, status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    emr_profile: str = Form(...),
    step_order: int = Form(...),
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Upload an image file to Cloudflare R2 organized by EMR profile and step order"""
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image")

        # Check if R2 is configured
        if not s3_client:
            raise HTTPException(
                status_code=500,
                detail="R2 storage not configured. Please set R2 credentials."
            )

        # Sanitize EMR profile name for directory (lowercase, replace spaces with hyphens)
        profile_dir = emr_profile.lower().replace(" ", "-").replace("_", "-")

        # Get file extension
        file_extension = Path(file.filename).suffix or ".png"

        # Construct R2 path: {emr-profile}/step{order}.png
        r2_key = f"{profile_dir}/step{step_order}{file_extension}"

        # Read file content
        content = await file.read()

        # Upload to R2
        try:
            s3_client.put_object(
                Bucket=R2_BUCKET_NAME,
                Key=r2_key,
                Body=content,
                ContentType=file.content_type,
            )
        except ClientError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to upload to R2: {str(e)}"
            )

        # Save metadata to database
        now = datetime.utcnow()
        image_id = str(uuid4())

        # Construct public URL
        url = f"{R2_PUBLIC_URL}/{r2_key}"

        await db.execute(
            """
            INSERT INTO images (id, filename, original_name, mime_type, size, uploaded_at)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            image_id,
            r2_key,  # Store the full R2 key path
            file.filename,
            file.content_type,
            len(content),
            now
        )

        return ImageUploadResponse(
            id=image_id,
            filename=r2_key,
            original_name=file.filename,
            mime_type=file.content_type,
            size=len(content),
            url=url,
            uploaded_at=now
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload image: {str(e)}")


@app.get("/images/{image_id}")
async def get_image(
    image_id: str,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Get an image URL by ID"""
    try:
        row = await db.fetchrow(
            "SELECT filename FROM images WHERE id = $1",
            image_id
        )

        if not row:
            raise HTTPException(status_code=404, detail="Image not found")

        # Return the public R2 URL
        from fastapi.responses import RedirectResponse
        url = f"{R2_PUBLIC_URL}/{row['filename']}"
        return RedirectResponse(url=url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve image: {str(e)}")


@app.delete("/images/{image_id}", response_model=MessageResponse)
async def delete_image(
    image_id: str,
    db: asyncpg.Connection = Depends(get_db_connection)
):
    """Delete an image from R2 and database"""
    try:
        # Get filename from database
        row = await db.fetchrow(
            "SELECT filename FROM images WHERE id = $1",
            image_id
        )

        if not row:
            raise HTTPException(status_code=404, detail="Image not found")

        # Delete from R2 if configured
        if s3_client:
            try:
                s3_client.delete_object(
                    Bucket=R2_BUCKET_NAME,
                    Key=row["filename"]
                )
            except ClientError as e:
                # Log error but continue to delete from database
                print(f"Warning: Failed to delete from R2: {str(e)}")

        # Delete from database
        await db.execute("DELETE FROM images WHERE id = $1", image_id)

        return MessageResponse(message=f"Image {image_id} deleted successfully")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete image: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
