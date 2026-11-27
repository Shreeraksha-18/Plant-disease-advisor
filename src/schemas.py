from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class TopMatch(BaseModel):
    disease: str
    confidence: float


class Prediction(BaseModel):
    disease: str
    confidence: float
    crop: Optional[str] = None
    top_matches: Optional[List[TopMatch]] = None


class Explanation(BaseModel):
    summary: str
    symptoms: List[str]
    causes: List[str]
    prevention: List[str]
    source: Optional[str] = None


class PredictResponse(BaseModel):
    status: str                          # "ok" or "uncertain"
    prediction: Prediction
    explanation: Optional[Explanation] = None
    message: Optional[str] = None
    request_id: str
    record_id: Optional[str] = None      # MongoDB ObjectId string


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class UserOut(BaseModel):
    id: str                               # MongoDB ObjectId string
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PredictionOut(BaseModel):
    id: str                               # MongoDB ObjectId string
    disease: str
    confidence: float
    status: str
    crop: Optional[str] = None
    top_matches: Optional[List[TopMatch]] = None
    explanation: Optional[Explanation] = None
    note: Optional[str] = None
    image_b64: Optional[str] = None       # Base64-encoded leaf image
    created_at: datetime


class PredictionUpdate(BaseModel):
    note: Optional[str] = Field(default=None, max_length=500)
    disease: Optional[str] = None         # corrected label, must be a known class


# --- Chat ---

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ChatMessageOut(BaseModel):
    id: str                               # MongoDB ObjectId string
    role: str
    content: str
    created_at: datetime


class ChatResponse(BaseModel):
    reply: str
    record_id: str                        # MongoDB ObjectId string


# --- Support / Where to Buy ---

class SupportStore(BaseModel):
    type: str          # "Online", "Government", "Local"
    name: str
    url: Optional[str] = None
    note: str


class SupportResponse(BaseModel):
    disease: str
    disease_readable: str
    recommended_products: List[str]
    where_to_buy: List[SupportStore]
    disclaimer: str
