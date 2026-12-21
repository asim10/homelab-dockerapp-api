# Postman Practice API

A FastAPI app with a large, reproducible, in-memory dataset (10,000 products,
2,000 users) for practising JavaScript in Postman. Data is generated with a fixed
seed, so results are identical on every run.

## Run

**Local**
```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Docker**
```bash
docker build -t postman-api .
docker run -d --name postman-api -p 8000:8000 postman-api
```

**Docker Compose**
```bash
docker compose up -d --build
```

Interactive docs: http://localhost:8000/docs

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/products` | List with filters, sorting, pagination |
| GET | `/products/{id}` | Single product (404 if out of range) |
| GET | `/users` | List with filters, pagination |
| GET | `/users/{id}` | Single user (404 if out of range) |
| GET | `/stats` | Totals, counts per category, average price |
| GET | `/secure` | Requires header `X-API-Key: secret123` (401 otherwise) |
| GET | `/slow?ms=1000` | Delayed response (0-5000 ms) |

### `/products` query parameters

| Param | Type | Notes |
|---|---|---|
| `q` | string | Name contains (case-insensitive) |
| `category` | string | tools, toys, books, electronics, garden, sports, kitchen, music |
| `in_stock` | bool | `true` / `false` |
| `min_price`, `max_price` | float | Price range |
| `min_rating` | float | 1.0 - 5.0 |
| `tag` | string | new, sale, popular, limited, clearance, eco |
| `sort` | string | `id`, `name`, `price`, `rating`, `created_at` (default `id`) |
| `order` | string | `asc` / `desc` (default `asc`) |
| `page` | int | Default 1 |
| `limit` | int | 1-100 (default 10) |

### `/users` query parameters

`role` (user, editor, admin), `active` (bool), `min_age` (int), `page`, `limit` (1-100)

### Paginated response shape

```json
{ "page": 1, "limit": 10, "total": 10000, "total_pages": 1000, "data": [ ... ] }
```

## Sample calls (curl)

```bash
# Basics
curl "http://localhost:8000/products"
curl "http://localhost:8000/products/42"
curl "http://localhost:8000/users"
curl "http://localhost:8000/users/7"
curl "http://localhost:8000/stats"

# Filtering
curl "http://localhost:8000/products?category=books&min_rating=4"
curl "http://localhost:8000/products?q=drone&in_stock=true&tag=sale"
curl "http://localhost:8000/products?min_price=100&max_price=300"

# Sorting + pagination
curl "http://localhost:8000/products?sort=price&order=desc&limit=50"
curl "http://localhost:8000/products?page=3&limit=25"

# Users
curl "http://localhost:8000/users?role=admin&active=true"
curl "http://localhost:8000/users?min_age=60&page=2&limit=20"

# Auth
curl "http://localhost:8000/secure"                                  # 401
curl -H "X-API-Key: secret123" "http://localhost:8000/secure"        # 200

# Latency
curl "http://localhost:8000/slow?ms=3000"

# Error cases
curl -i "http://localhost:8000/products/99999"                       # 404
curl -i "http://localhost:8000/products?limit=500"                   # 422
curl -i "http://localhost:8000/products?sort=bogus"                  # 422
```

## Postman setup

Create a collection with variables: `base` = `http://localhost:8000`, `page` = `1`.
Use `{{base}}/products?...` in requests.

### Basic tests
```javascript
const res = pm.response.json();

pm.test("Status is 200", () => pm.response.to.have.status(200));
pm.test("Response under 500ms", () => pm.expect(pm.response.responseTime).to.be.below(500));
pm.test("Has pagination fields", () => {
    pm.expect(res).to.have.all.keys("page", "limit", "total", "total_pages", "data");
});
```

### Filter assertions
`GET {{base}}/products?category=tools&min_rating=4&limit=50`
```javascript
const res = pm.response.json();
pm.test("All tools rated 4+", () => {
    res.data.forEach(p => {
        pm.expect(p.category).to.eql("tools");
        pm.expect(p.rating).to.be.at.least(4);
    });
});
```

### Sort assertion
`GET {{base}}/products?sort=price&order=desc&limit=100`
```javascript
const prices = pm.response.json().data.map(p => p.price);
pm.test("Sorted descending", () => {
    pm.expect(prices).to.eql([...prices].sort((a, b) => b - a));
});
```

### Chaining requests
Request 1: `GET {{base}}/products?limit=1` (Tests tab)
```javascript
pm.collectionVariables.set("firstId", pm.response.json().data[0].id);
```
Request 2: `GET {{base}}/products/{{firstId}}`
```javascript
pm.test("Matches saved id", () => {
    pm.expect(pm.response.json().id).to.eql(Number(pm.collectionVariables.get("firstId")));
});
```

### Schema validation
```javascript
pm.test("Product schema", () => {
    pm.response.to.have.jsonSchema({
        type: "object",
        required: ["id", "name", "category", "price", "rating", "in_stock", "tags", "created_at"],
        properties: {
            id: { type: "integer" },
            price: { type: "number" },
            in_stock: { type: "boolean" },
            tags: { type: "array", items: { type: "string" } },
        },
    });
});
```

### Auth: pre-request script
```javascript
pm.request.headers.upsert({ key: "X-API-Key", value: "secret123" });
```

### Negative tests
```javascript
// GET {{base}}/products/99999
pm.test("404 for missing product", () => pm.response.to.have.status(404));

// GET {{base}}/products?limit=500
pm.test("422 for invalid limit", () => pm.response.to.have.status(422));
```

### Crawl all pages
Request: `GET {{base}}/products?limit=100&page={{page}}` (Tests tab). Set `page` to `1` first.
```javascript
const res = pm.response.json();
const all = JSON.parse(pm.collectionVariables.get("all") || "[]");
all.push(...res.data);
pm.collectionVariables.set("all", JSON.stringify(all));

if (res.page < res.total_pages) {
    pm.collectionVariables.set("page", res.page + 1);
    pm.execution.setNextRequest(pm.info.requestName);   // loop
} else {
    console.log("Fetched", all.length, "products");
    pm.test("Got everything", () => pm.expect(all.length).to.eql(res.total));
    pm.collectionVariables.unset("all");
    pm.collectionVariables.set("page", 1);
}
```
Run it with the Collection Runner.

### Data wrangling ideas (use the crawled `all` array)
```javascript
// Average price per category
const sums = {};
all.forEach(p => {
    sums[p.category] ??= { total: 0, n: 0 };
    sums[p.category].total += p.price;
    sums[p.category].n++;
});
Object.entries(sums).forEach(([c, s]) => console.log(c, (s.total / s.n).toFixed(2)));

// Top 5 most expensive in stock
console.log(all.filter(p => p.in_stock).sort((a, b) => b.price - a.price).slice(0, 5));

// Count by tag
const tagCount = all.flatMap(p => p.tags).reduce((m, t) => (m[t] = (m[t] || 0) + 1, m), {});
console.log(tagCount);
```

### Timing
`GET {{base}}/slow?ms=3000`
```javascript
pm.test("Took at least 3s", () => pm.expect(pm.response.responseTime).to.be.at.least(3000));
```

## Practice exercises

1. Find the cheapest in-stock product rated 5.0 in each category.
2. Verify `/stats` totals match the sum of crawled `/products` pages.
3. Use the Collection Runner with a CSV of categories (`category` column) and assert each result.
4. Write a pre-request script that sets a random `page` between 1 and `total_pages`.
5. Check that `/users?role=admin` and `/users?role=user` totals add up with `editor` to 2000.
