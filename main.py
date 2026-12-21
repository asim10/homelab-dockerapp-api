import asyncio
import math
import random
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query

app = FastAPI(title="Postman Practice API")

# ---------- Dataset (seeded = reproducible) ----------
random.seed(42)
N_PRODUCTS, N_USERS = 10_000, 2_000

CATEGORIES = ["tools", "toys", "books", "electronics", "garden", "sports", "kitchen", "music"]
ADJECTIVES = ["Smart", "Classic", "Pro", "Eco", "Mini", "Ultra", "Rustic", "Compact"]
NOUNS = ["Hammer", "Lamp", "Drone", "Novel", "Blender", "Guitar", "Racket", "Planter"]
TAGS = ["new", "sale", "popular", "limited", "clearance", "eco"]
FIRST = ["Ada", "Alan", "Grace", "Linus", "Margaret", "Dennis", "Ken", "Barbara", "Tim", "Radia"]
LAST = ["Lovelace", "Turing", "Hopper", "Torvalds", "Hamilton", "Ritchie", "Thompson", "Liskov", "Lee", "Perlman"]
ROLES = ["user"] * 8 + ["editor", "admin"]

PRODUCTS = [
    {
        "id": i,
        "name": f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)} {i}",
        "category": random.choice(CATEGORIES),
        "price": round(random.uniform(1, 999), 2),
        "rating": round(random.uniform(1, 5), 1),
        "in_stock": random.random() > 0.2,
        "tags": random.sample(TAGS, random.randint(0, 3)),
        "created_at": f"202{random.randint(3, 6)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}",
    }
    for i in range(1, N_PRODUCTS + 1)
]

USERS = []
for i in range(1, N_USERS + 1):
    f, l = random.choice(FIRST), random.choice(LAST)
    USERS.append({
        "id": i, "name": f"{f} {l}", "email": f"{f}.{l}{i}@example.com".lower(),
        "role": random.choice(ROLES), "active": random.random() > 0.1,
        "age": random.randint(18, 75),
    })


def paginate(items, page: int, limit: int):
    total = len(items)
    start = (page - 1) * limit
    return {"page": page, "limit": limit, "total": total,
            "total_pages": math.ceil(total / limit) if total else 0,
            "data": items[start:start + limit]}


# ---------- Routes ----------
@app.get("/products")
def list_products(
    q: Optional[str] = Query(None, description="name contains"),
    category: Optional[str] = None,
    in_stock: Optional[bool] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_rating: Optional[float] = None,
    tag: Optional[str] = None,
    sort: str = Query("id", pattern="^(id|name|price|rating|created_at)$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    items = PRODUCTS
    if q: items = [p for p in items if q.lower() in p["name"].lower()]
    if category: items = [p for p in items if p["category"] == category]
    if in_stock is not None: items = [p for p in items if p["in_stock"] == in_stock]
    if min_price is not None: items = [p for p in items if p["price"] >= min_price]
    if max_price is not None: items = [p for p in items if p["price"] <= max_price]
    if min_rating is not None: items = [p for p in items if p["rating"] >= min_rating]
    if tag: items = [p for p in items if tag in p["tags"]]
    items = sorted(items, key=lambda p: p[sort], reverse=(order == "desc"))
    return paginate(items, page, limit)


@app.get("/products/{product_id}")
def get_product(product_id: int):
    if 1 <= product_id <= N_PRODUCTS:
        return PRODUCTS[product_id - 1]
    raise HTTPException(404, "Product not found")


@app.get("/users")
def list_users(
    role: Optional[str] = None,
    active: Optional[bool] = None,
    min_age: Optional[int] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    items = USERS
    if role: items = [u for u in items if u["role"] == role]
    if active is not None: items = [u for u in items if u["active"] == active]
    if min_age is not None: items = [u for u in items if u["age"] >= min_age]
    return paginate(items, page, limit)


@app.get("/users/{user_id}")
def get_user(user_id: int):
    if 1 <= user_id <= N_USERS:
        return USERS[user_id - 1]
    raise HTTPException(404, "User not found")


@app.get("/stats")
def stats():
    by_cat = {}
    for p in PRODUCTS:
        by_cat[p["category"]] = by_cat.get(p["category"], 0) + 1
    return {"products": N_PRODUCTS, "users": N_USERS, "products_by_category": by_cat,
            "avg_price": round(sum(p["price"] for p in PRODUCTS) / N_PRODUCTS, 2)}


@app.get("/secure")
def secure(x_api_key: Optional[str] = Header(None)):
    if x_api_key != "secret123":
        raise HTTPException(401, "Invalid or missing X-API-Key")
    return {"message": "Welcome in", "token": "abc.def.ghi"}


@app.get("/slow")
async def slow(ms: int = Query(1000, ge=0, le=5000)):
    await asyncio.sleep(ms / 1000)
    return {"waited_ms": ms}
