from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import math
from datetime import date, timedelta
from typing import Annotated, List, Literal, Optional
from pydantic import BaseModel, Field, StringConstraints
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, tasks

# Stripped, non-empty string: rejects "" and whitespace-only input
NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: float
    lead_time_days: int

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrderLine(BaseModel):
    item_sku: str
    item_name: str
    quantity: int
    unit_cost: float
    line_total: float

class PurchaseOrder(BaseModel):
    """A supplier order. Shared by the shortage "Create PO" flow (source="backlog",
    one line, tied to a backlog item) and the Restocking tab (source="restock",
    many lines, no backlog item)."""
    id: str
    source: Literal['backlog', 'restock']
    backlog_item_id: Optional[str] = None
    supplier_name: Optional[str] = None
    items: List[PurchaseOrderLine]
    total_cost: float
    created_date: str
    expected_delivery_date: str
    lead_time_days: int
    status: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: NonBlankStr
    quantity: int = Field(gt=0)
    unit_cost: float = Field(gt=0)
    expected_delivery_date: date
    notes: Optional[str] = None

class RestockRecommendation(BaseModel):
    item_sku: str
    item_name: str
    trend: str
    current_demand: int
    forecasted_demand: int
    recommended_quantity: int
    unit_cost: float
    lead_time_days: int
    line_total: float

class RestockRecommendations(BaseModel):
    budget: float
    # Cost of covering every forecast gap in full; any budget above this buys nothing more,
    # so the client uses it to size the budget slider
    full_need_cost: float
    total_cost: float
    remaining: float
    items: List[RestockRecommendation]

class RestockOrderLine(BaseModel):
    item_sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(ge=0)
    items: List[RestockOrderLine] = Field(min_length=1)
    notes: Optional[str] = None

class Task(BaseModel):
    # Field names (dueDate, status) mirror the mock tasks in client/src/composables/useAuth.js,
    # because TasksModal.vue renders both kinds from one merged list.
    id: str
    title: str
    priority: Literal['high', 'medium', 'low']
    dueDate: str
    status: Literal['pending', 'completed']

class CreateTaskRequest(BaseModel):
    title: NonBlankStr
    priority: Literal['high', 'medium', 'low'] = 'medium'
    dueDate: date

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po.get("backlog_item_id") == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

# ---------------------------------------------------------------------------
# Supplier orders (purchase orders), shared by shortage POs and Restocking
# ---------------------------------------------------------------------------

def _next_id(items: list, prefix: str, width: int = 0) -> str:
    """Next sequential id like PO-0003 / task-3.

    Derived from the highest existing number rather than a module-level counter,
    so ids stay unique after items are deleted and after tests restore the lists.
    """
    numbers = [int(i["id"].split("-")[-1]) for i in items if i["id"].startswith(prefix)]
    return f"{prefix}{str(max(numbers, default=0) + 1).zfill(width)}"

def _create_purchase_order(source: str, lines: List[dict], lead_time_days: int,
                           backlog_item_id: Optional[str] = None,
                           supplier_name: Optional[str] = None,
                           notes: Optional[str] = None) -> dict:
    """Build a purchase order from (sku, name, quantity, unit_cost) lines and store it."""
    items = [
        {**line, "line_total": round(line["quantity"] * line["unit_cost"], 2)}
        for line in lines
    ]
    today = date.today()
    po = {
        "id": _next_id(purchase_orders, "PO-", 4),
        "source": source,
        "backlog_item_id": backlog_item_id,
        "supplier_name": supplier_name,
        "items": items,
        "total_cost": round(sum(i["line_total"] for i in items), 2),
        "created_date": today.isoformat(),
        "expected_delivery_date": (today + timedelta(days=lead_time_days)).isoformat(),
        "lead_time_days": lead_time_days,
        "status": "pending",
        "notes": notes,
    }
    purchase_orders.append(po)
    return po

@app.get("/api/purchase-orders", response_model=List[PurchaseOrder])
def get_purchase_orders():
    """All submitted supplier orders, newest first."""
    # Ids are sequential, so reverse insertion order == newest first
    return list(reversed(purchase_orders))

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the PO raised for a backlog (shortage) item.

    Note: keyed by *backlog item id*, not PO id: the dashboard's "View PO" button
    only knows the backlog item (see client/src/api.js getPurchaseOrderByBacklogItem).
    """
    po = next((p for p in purchase_orders if p.get("backlog_item_id") == backlog_item_id), None)
    if not po:
        raise HTTPException(status_code=404, detail=f"Purchase order for backlog item {backlog_item_id} not found")
    return po

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create a PO for an inventory shortage (one PO per backlog item)."""
    backlog_item = next((b for b in backlog_items if b["id"] == request.backlog_item_id), None)
    if not backlog_item:
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    if any(p.get("backlog_item_id") == request.backlog_item_id for p in purchase_orders):
        raise HTTPException(status_code=409, detail=f"Backlog item {request.backlog_item_id} already has a purchase order")

    lead_time_days = (request.expected_delivery_date - date.today()).days
    if lead_time_days < 1:
        raise HTTPException(status_code=422, detail="Expected delivery date must be in the future")

    return _create_purchase_order(
        source="backlog",
        lines=[{
            "item_sku": backlog_item["item_sku"],
            "item_name": backlog_item["item_name"],
            "quantity": request.quantity,
            "unit_cost": request.unit_cost,
        }],
        lead_time_days=lead_time_days,
        backlog_item_id=request.backlog_item_id,
        supplier_name=request.supplier_name,
        notes=request.notes,
    )

# ---------------------------------------------------------------------------
# Restocking
# ---------------------------------------------------------------------------

# Lower rank = restock first: growing demand is the most urgent
TREND_RANK = {"increasing": 0, "stable": 1, "decreasing": 2}

def _recommend_restock(budget: float) -> dict:
    """Greedy budget fill over the demand forecast.

    1. Need per item = forecasted - current demand; items with no growth are skipped.
    2. Rank by trend (increasing > stable > decreasing), then by the cost of
       covering the full need, largest first, so the biggest gaps get money first.
    3. Walk the ranking: buy the full need if it fits, otherwise as many whole units
       as the remaining budget allows (a partial fill), and keep going, because a
       cheaper item further down may still fit into what is left.
    """
    candidates = []
    for f in demand_forecasts:
        need = f["forecasted_demand"] - f["current_demand"]
        # unit_cost > 0 guard: a free/mispriced row would otherwise divide by zero below
        if need > 0 and f["unit_cost"] > 0:
            candidates.append((f, need))
    candidates.sort(key=lambda c: (TREND_RANK.get(c[0]["trend"], 99), -c[1] * c[0]["unit_cost"]))

    remaining = budget
    items = []
    for f, need in candidates:
        # Small epsilon so float division like 0.30 / 0.10 = 2.9999999999999996
        # still buys 3 units instead of losing one to floor()
        quantity = min(need, math.floor(remaining / f["unit_cost"] + 1e-9))
        if quantity <= 0:
            continue
        line_total = round(quantity * f["unit_cost"], 2)
        remaining = round(remaining - line_total, 2)
        items.append({
            "item_sku": f["item_sku"],
            "item_name": f["item_name"],
            "trend": f["trend"],
            "current_demand": f["current_demand"],
            "forecasted_demand": f["forecasted_demand"],
            "recommended_quantity": quantity,
            "unit_cost": f["unit_cost"],
            "lead_time_days": f["lead_time_days"],
            "line_total": line_total,
        })

    return {
        "budget": budget,
        "full_need_cost": round(sum(need * f["unit_cost"] for f, need in candidates), 2),
        "total_cost": round(budget - remaining, 2),
        "remaining": remaining,
        "items": items,
    }

@app.get("/api/restocking/recommendations", response_model=RestockRecommendations)
def get_restock_recommendations(budget: float = Query(..., ge=0)):
    """Recommend forecast items to restock within the given budget."""
    return _recommend_restock(budget)

@app.post("/api/restocking/orders", response_model=PurchaseOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Place a restocking order. Prices and lead times come from the server's
    forecast data; the client only sends SKUs and quantities."""
    skus = [line.item_sku for line in request.items]
    if len(set(skus)) != len(skus):
        raise HTTPException(status_code=400, detail="Each SKU may appear only once per order")

    forecasts_by_sku = {f["item_sku"]: f for f in demand_forecasts}
    lines = []
    for line in request.items:
        forecast = forecasts_by_sku.get(line.item_sku)
        if not forecast:
            raise HTTPException(status_code=404, detail=f"SKU {line.item_sku} not found in demand forecast")
        lines.append({
            "item_sku": forecast["item_sku"],
            "item_name": forecast["item_name"],
            "quantity": line.quantity,
            "unit_cost": forecast["unit_cost"],
            "lead_time_days": forecast["lead_time_days"],
        })

    total = round(sum(l["quantity"] * l["unit_cost"] for l in lines), 2)
    if total > request.budget:
        raise HTTPException(status_code=400, detail=f"Order total {total:.2f} exceeds budget {request.budget:.2f}")

    # The order is only complete once its slowest item arrives
    lead_time_days = max(l.pop("lead_time_days") for l in lines)
    return _create_purchase_order(
        source="restock",
        lines=lines,
        lead_time_days=lead_time_days,
        notes=request.notes,
    )

# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

def _find_task(task_id: str) -> dict:
    task = next((t for t in tasks if t["id"] == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Tasks created through the Tasks modal, newest first."""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a pending task."""
    task = {
        # String ids ("task-1") on purpose: the client's mock tasks use integer ids 1, 2, 3,
        # and App.vue matches the mock list first, so integer ids here would collide.
        "id": _next_id(tasks, "task-"),
        "title": request.title,
        "priority": request.priority,
        "dueDate": request.dueDate.isoformat(),
        "status": "pending",
    }
    tasks.append(task)
    return task

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed."""
    task = _find_task(task_id)
    task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: str):
    """Delete a task."""
    task = _find_task(task_id)
    tasks.remove(task)
    return {"deleted": task_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
