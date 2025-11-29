from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime


def to_camel(string: str) -> str:
    """Convert snake_case to camelCase"""
    components = string.split('_')
    return components[0] + ''.join(x.title() for x in components[1:])


class StepCreate(BaseModel):
    """Model for creating a step in a preset sequence"""
    order: int
    action: str
    step_image: Optional[str] = Field(default=None, alias="stepImage")
    step_text: Optional[str] = Field(default=None, alias="stepText")

    model_config = ConfigDict(populate_by_name=True, alias_generator=to_camel)


class PresetCreate(BaseModel):
    """Model for creating a new preset"""
    name: str
    description: Optional[str] = None
    category: Optional[str] = "general"
    steps: List[StepCreate] = []

    model_config = ConfigDict(populate_by_name=True)


class PresetUpdate(BaseModel):
    """Model for updating an existing preset"""
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    steps: Optional[List[StepCreate]] = None

    model_config = ConfigDict(populate_by_name=True)


class PresetResponse(BaseModel):
    """Response model for preset data"""
    id: str
    name: str
    description: Optional[str] = None
    category: str = "general"
    status: str = "draft"
    steps_count: int = Field(alias="stepsCount")
    steps: List[Dict[str, Any]] = []
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
        alias_generator=to_camel
    )


class PresetListItem(BaseModel):
    """Minimal preset data for list views"""
    id: str
    name: str
    description: Optional[str] = None
    category: str
    status: str
    steps_count: int = Field(alias="stepsCount")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
        alias_generator=to_camel
    )


class ImageUploadResponse(BaseModel):
    """Response model for image upload"""
    id: str
    filename: str
    original_name: str = Field(alias="originalName")
    mime_type: str = Field(alias="mimeType")
    size: int
    url: str
    uploaded_at: datetime = Field(alias="uploadedAt")

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel
    )


class MessageResponse(BaseModel):
    """Generic message response"""
    message: str
    success: bool = True
