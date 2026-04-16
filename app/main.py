"""
CloudMart - FastAPI Application
CSP451 Milestone 3
"""
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

import app.database as db
from app.models import CartItemRequest, HealthResponse

app = FastAPI(title="CloudMart API", version="1.0.0")

@app.on_event("startup")
async def startup():
    db.init_db()

@app.get("/health", response_model=HealthResponse)
async def health_check():
    db_status = "connected" if db.is_connected() else "disconnected"
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        database=db_status,
        cosmos_endpoint=db.COSMOS_ENDPOINT or "not configured",
        timestamp=datetime.now(timezone.utc).isoformat()
    )

@app.get("/api/v1/products")
async def list_products(category: Optional[str] = Query(None)):
    try:
        if category:
            items = list(db.products_container.query_items(
                query="SELECT * FROM c WHERE c.category = @category",
                parameters=[{"name": "@category", "value": category}],
                enable_cross_partition_query=True
            ))
        else:
            items = list(db.products_container.query_items(
                query="SELECT * FROM c",
                enable_cross_partition_query=True
            ))
        return [{k: v for k, v in i.items() if not k.startswith('_')} for i in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/products/{product_id}")
async def get_product(product_id: str):
    try:
        items = list(db.products_container.query_items(
            query="SELECT * FROM c WHERE c.id = @id",
            parameters=[{"name": "@id", "value": product_id}],
            enable_cross_partition_query=True
        ))
        if not items:
            raise HTTPException(status_code=404, detail="Product not found")
        return {k: v for k, v in items[0].items() if not k.startswith('_')}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/categories")
async def list_categories():
    try:
        items = list(db.products_container.query_items(
            query="SELECT DISTINCT c.category FROM c",
            enable_cross_partition_query=True
        ))
        return sorted([i["category"] for i in items])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

DEMO_USER = "demo-user"

@app.get("/api/v1/cart")
async def get_cart():
    try:
        items = list(db.cart_container.query_items(
            query="SELECT * FROM c WHERE c.user_id = @user_id",
            parameters=[{"name": "@user_id", "value": DEMO_USER}],
            enable_cross_partition_query=True
        ))
        return [{k: v for k, v in i.items() if not k.startswith('_')} for i in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/cart/items")
async def add_to_cart(item: CartItemRequest):
    try:
        products = list(db.products_container.query_items(
            query="SELECT * FROM c WHERE c.id = @id",
            parameters=[{"name": "@id", "value": item.product_id}],
            enable_cross_partition_query=True
        ))
        if not products:
            raise HTTPException(status_code=404, detail="Product not found")
        p = products[0]
        cart_item = {
            "id": str(uuid.uuid4()),
            "user_id": DEMO_USER,
            "product_id": item.product_id,
            "product_name": p["name"],
            "price": p["price"],
            "quantity": item.quantity,
            "subtotal": round(p["price"] * item.quantity, 2)
        }
        db.cart_container.create_item(body=cart_item)
        return {"message": "Item added to cart", "item": cart_item}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/v1/cart/items/{item_id}")
async def remove_from_cart(item_id: str):
    try:
        db.cart_container.delete_item(item=item_id, partition_key=DEMO_USER)
        return {"message": f"Item {item_id} removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/orders")
async def create_order():
    try:
        cart_items = list(db.cart_container.query_items(
            query="SELECT * FROM c WHERE c.user_id = @user_id",
            parameters=[{"name": "@user_id", "value": DEMO_USER}],
            enable_cross_partition_query=True
        ))
        if not cart_items:
            raise HTTPException(status_code=400, detail="Cart is empty")
        total = sum(i["subtotal"] for i in cart_items)
        order = {
            "id": str(uuid.uuid4()),
            "user_id": DEMO_USER,
            "items": [{"product_id": i["product_id"], "product_name": i["product_name"],
                       "price": i["price"], "quantity": i["quantity"], "subtotal": i["subtotal"]}
                      for i in cart_items],
            "total": round(total, 2),
            "status": "confirmed",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        db.orders_container.create_item(body=order)
        for i in cart_items:
            db.cart_container.delete_item(item=i["id"], partition_key=DEMO_USER)
        return {"message": "Order placed successfully", "order": order}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/orders")
async def list_orders():
    try:
        items = list(db.orders_container.query_items(
            query="SELECT * FROM c WHERE c.user_id = @user_id ORDER BY c.created_at DESC",
            parameters=[{"name": "@user_id", "value": DEMO_USER}],
            enable_cross_partition_query=True
        ))
        return [{k: v for k, v in i.items() if not k.startswith('_')} for i in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def homepage():
    return FileResponse(os.path.join(static_dir, "index.html"))
