"""SmartShelf customer web app (Phase 4). Run from ~/SmartShelf:
    uvicorn web.server:app --host 0.0.0.0 --port 8000
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

WEB = Path(__file__).resolve().parent
app = FastAPI(title="SmartShelf")
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")


@app.get("/")
def landing():
    return FileResponse(WEB / "templates" / "index.html")


@app.get("/shop")
def shop():
    return FileResponse(WEB / "templates" / "shop.html")

# SmartShelf live cart integration

import json
import time
from fastapi.responses import JSONResponse

PROJECT_DIR = WEB.parent.parent / "SmartShelf"
STATE_PATH = PROJECT_DIR / "live_state.json"

@app.get("/api/cart")
def get_live_cart():
    headers = {"Cache-Control": "no-store"}

    try:
        state = json.loads(STATE_PATH.read_text())

        # Detect stale data if the AI stops running
        if time.time() - state["updated_at"] > 5:
            state["online"] = False

        return JSONResponse(
            content=state,
            headers=headers
        )

    except (OSError, ValueError, KeyError, TypeError):
        return JSONResponse(
            content={
                "online": False,
                "system_ready": False,
                "checkout_completed": False,
                "stabilizing": False,
                "items": {},
                "item_count": 0,
                "total": 0
            },
            headers=headers
        )

# Remote checkout integration

from uuid import uuid4
from threading import Lock
from fastapi import HTTPException

REQUEST_PATH = STATE_PATH.parent / "checkout_request.json"
checkout_lock = Lock()

@app.post("/api/checkout")
def request_checkout(payload: dict):
    with checkout_lock:
        try:
            state = json.loads(STATE_PATH.read_text())
        except (OSError, ValueError):
            raise HTTPException(503, "AI system unavailable.")

        if not state.get("online") or time.time() - state.get("updated_at", 0) > 5:
            raise HTTPException(503, "AI system offline.")

        if not state.get("system_ready"):
            raise HTTPException(409, "System not ready.")

        if state.get("checkout_completed"):
            raise HTTPException(409, "Checkout already completed.")

        if state.get("stabilizing"):
            raise HTTPException(409, "Wait for billing to stabilize.")

        if not state.get("items"):
            raise HTTPException(400, "Shopping bag is empty.")

        if payload.get("session_id") != state.get("session_id"):
            raise HTTPException(409, "Shopping session changed.")

        if payload.get("items") != state.get("items"):
            raise HTTPException(409, "Cart changed. Please try again.")

        if REQUEST_PATH.exists():
            if time.time() - REQUEST_PATH.stat().st_mtime < 10:
                raise HTTPException(409, "Checkout already pending.")
            REQUEST_PATH.unlink(missing_ok=True)

        request_id = str(uuid4())

        request = {
            "request_id": request_id,
            "session_id": state["session_id"],
            "items": state["items"],
            "created_at": time.time()
        }

        temporary = REQUEST_PATH.with_suffix(".tmp")
        temporary.write_text(json.dumps(request))
        temporary.replace(REQUEST_PATH)

        return {"request_id": request_id, "status": "pending"}


# SmartShelf Admin and Sales Analytics

import sqlite3

DB_PATH = PROJECT_DIR / "smartshelf.db"

@app.get("/admin")
def admin():
    return FileResponse(WEB / "templates" / "admin.html")


@app.get("/api/admin")
def admin_data():
    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )
    conn.row_factory = sqlite3.Row

    try:
        inventory = conn.execute("""
            SELECT name, price, stock, display_quantity
            FROM products ORDER BY id
        """).fetchall()

        transactions = conn.execute("""
            SELECT bill_id, total_amount,
                   datetime(transaction_date, 'localtime')
                   AS transaction_date
            FROM transactions ORDER BY id DESC
        """).fetchall()

        summary = conn.execute("""
            SELECT COUNT(*) AS transactions,
                   COALESCE(SUM(total_amount), 0) AS revenue,
                   COALESCE(AVG(total_amount), 0) AS average_bill
            FROM transactions
        """).fetchone()

        sales = conn.execute("""
            SELECT p.name,
                   COALESCE(SUM(t.quantity), 0) AS units,
                   COALESCE(SUM(t.quantity * t.price), 0) AS revenue
            FROM products p
            LEFT JOIN transaction_items t
            ON p.id = t.product_id
            GROUP BY p.id, p.name
            ORDER BY units DESC
        """).fetchall()

        return {
            "inventory": [dict(r) for r in inventory],
            "transactions": [dict(r) for r in transactions],
            "summary": dict(summary),
            "sales": [dict(r) for r in sales],
            "units_sold": sum(r["units"] for r in sales),
            "total_stock": sum(r["stock"] for r in inventory)
        }

    finally:
        conn.close()


# Market Basket Analysis using Apriori

from web.basket_analysis import analyze_baskets

@app.get("/api/basket-analysis")
def basket_analysis():
    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        return analyze_baskets(conn)
    finally:
        conn.close()

