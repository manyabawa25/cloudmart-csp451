"""
CloudMart - Pydantic Models
"""
from pydantic import BaseModel, Field
from typing import Optional, List

class CartItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=99)

class OrderItem(BaseModel):
    product_id: str
    product_name: str
    price: float
    quantity: int
    subtotal: float

class HealthResponse(BaseModel):
    status: str
    database: str
    cosmos_endpoint: str
    timestamp: str
