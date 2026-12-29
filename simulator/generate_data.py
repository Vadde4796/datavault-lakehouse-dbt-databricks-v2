import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

ROOT = Path(__file__).parent
LANDING = ROOT / "landing"
STATE_FILE = ROOT / "state" / "state.json"
ORDERS_INDEX_FILE = ROOT / "state" / "orders_index.json"
PAYMENTS_INDEX_FILE = ROOT / "state" / "payments_index.json"

CUSTOMER_STATUSES = ["active", "active", "active", "inactive"]
PRODUCT_CATEGORIES = ["electronics", "home", "apparel", "grocery", "sports", "toys", "beauty"]
PRODUCT_STATUSES = ["active", "active", "active", "discontinued"]
ORDER_STATUSES_PROGRESSION = ["pending", "shipped", "delivered", "cancelled"]
PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "gift_card"]
PAYMENT_STATUSES_PROGRESSION = ["pending", "completed", "refunded", "failed"]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {
        "next_customer_id": 1,
        "next_product_id": 1,
        "next_order_id": 1,
        "next_payment_id": 1,
        "next_batch": 1,
    }


def write_csv(entity: str, batch: int, rows: list[dict]) -> None:
    if not rows:
        return
    out_dir = LANDING / entity
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{entity}_batch{batch:03d}.csv"
    with out_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"  {entity:<18} {len(rows):>5} rows -> {out_path.relative_to(ROOT)}")


def customer_base(customer_id: int) -> dict:
    fk = Faker()
    fk.seed_instance(customer_id)
    return {
        "customer_id": customer_id,
        "name": fk.name(),
        "email": fk.email(),
        "phone": fk.phone_number(),
        "city": fk.city(),
        "country": fk.country(),
        "status": random.Random(customer_id).choice(CUSTOMER_STATUSES),
    }


def product_base(product_id: int) -> dict:
    fk = Faker()
    fk.seed_instance(product_id + 1_000_000)
    rnd = random.Random(product_id)
    return {
        "product_id": product_id,
        "product_name": fk.catch_phrase().title(),
        "category": rnd.choice(PRODUCT_CATEGORIES),
        "unit_price": round(rnd.uniform(5, 400), 2),
        "status": rnd.choice(PRODUCT_STATUSES),
    }


def make_customers(ids: list[int], updated_at: str, status_override: str | None = None, relocate: bool = False) -> list[dict]:
    rows = []
    for cid in ids:
        row = customer_base(cid)
        if status_override:
            row["status"] = status_override
        if relocate:
            row["city"] = Faker().city()
        row["updated_at"] = updated_at
        rows.append(row)
    return rows


def make_products(ids: list[int], updated_at: str, reprice: bool = False) -> list[dict]:
    rows = []
    for pid in ids:
        row = product_base(pid)
        if reprice:
            row["unit_price"] = round(row["unit_price"] * random.uniform(0.85, 1.15), 2)
        row["updated_at"] = updated_at
        rows.append(row)
    return rows


def make_order_bundle(order_id, customer_id, product_id_max, order_date, updated_at, orders_index, payments_index):
    rnd = random.Random(order_id + 777)
    n_lines = rnd.randint(1, 4)
    line_items = []
    total = 0.0
    for line_no in range(1, n_lines + 1):
        product_id = rnd.randint(1, product_id_max)
        qty = rnd.randint(1, 5)
        unit_price = product_base(product_id)["unit_price"]
        line_amount = round(qty * unit_price, 2)
        total += line_amount
        line_items.append({
            "order_id": order_id,
            "product_id": product_id,
            "line_number": line_no,
            "quantity": qty,
            "unit_price": unit_price,
            "line_amount": line_amount,
            "updated_at": updated_at,
        })
    total = round(total, 2)

    order = {
        "order_id": order_id,
        "customer_id": customer_id,
        "order_date": order_date,
        "status": "pending",
        "updated_at": updated_at,
    }
    orders_index[str(order_id)] = {"customer_id": customer_id, "order_date": order_date}

    method = rnd.choice(PAYMENT_METHODS)
    payment = {
        "payment_id": order_id,
        "order_id": order_id,
        "amount": total,
        "method": method,
        "status": "pending",
        "payment_date": order_date,
        "updated_at": updated_at,
    }
    payments_index[str(order_id)] = {"order_id": order_id, "amount": total, "method": method, "payment_date": order_date}

    return order, line_items, [payment]


def make_order_updates(order_ids: list[int], updated_at: str, orders_index: dict) -> list[dict]:
    rows = []
    for oid in order_ids:
        idx = orders_index.get(str(oid))
        if idx is None:
            continue
        rnd = random.Random(oid + 42)
        rows.append({
            "order_id": oid,
            "customer_id": idx["customer_id"],
            "order_date": idx["order_date"],
            "status": rnd.choice(ORDER_STATUSES_PROGRESSION[:3]),
            "updated_at": updated_at,
        })
    return rows


def make_payment_updates(payment_ids: list[int], updated_at: str, payments_index: dict) -> list[dict]:
    rows = []
    for pid in payment_ids:
        idx = payments_index.get(str(pid))
        if idx is None:
            continue
        rnd = random.Random(pid + 99)
        rows.append({
            "payment_id": pid,
            "order_id": idx["order_id"],
            "amount": idx["amount"],
            "method": idx["method"],
            "status": rnd.choice(PAYMENT_STATUSES_PROGRESSION[1:]),
            "payment_date": idx["payment_date"],
            "updated_at": updated_at,
        })
    return rows


def run_init(args):
    state = load_state()
    orders_index = load_json(ORDERS_INDEX_FILE)
    payments_index = load_json(PAYMENTS_INDEX_FILE)
    now = datetime.now(timezone.utc).isoformat()
    batch = state["next_batch"]
    print(f"Initial load — batch {batch:03d}")

    customer_ids = list(range(state["next_customer_id"], state["next_customer_id"] + args.customers))
    product_ids = list(range(state["next_product_id"], state["next_product_id"] + args.products))
    write_csv("customers", batch, make_customers(customer_ids, now))
    write_csv("products", batch, make_products(product_ids, now))

    orders, line_items, payments = [], [], []
    order_ids = list(range(state["next_order_id"], state["next_order_id"] + args.orders))
    for oid in order_ids:
        cid = random.choice(customer_ids)
        days_ago = random.randint(0, 90)
        order_date = (datetime.now(timezone.utc) - timedelta(days=days_ago)).date().isoformat()
        order, lines, pays = make_order_bundle(oid, cid, product_ids[-1], order_date, now, orders_index, payments_index)
        orders.append(order)
        line_items.extend(lines)
        payments.extend(pays)

    write_csv("orders", batch, orders)
    write_csv("order_line_items", batch, line_items)
    write_csv("payments", batch, payments)

    state["next_customer_id"] += args.customers
    state["next_product_id"] += args.products
    state["next_order_id"] += args.orders
    state["next_payment_id"] += args.orders
    state["next_batch"] = batch + 1
    save_json(STATE_FILE, state)
    save_json(ORDERS_INDEX_FILE, orders_index)
    save_json(PAYMENTS_INDEX_FILE, payments_index)


def run_increment(args):
    state = load_state()
    orders_index = load_json(ORDERS_INDEX_FILE)
    payments_index = load_json(PAYMENTS_INDEX_FILE)
    now = datetime.now(timezone.utc).isoformat()
    today = datetime.now(timezone.utc).date().isoformat()
    batch = state["next_batch"]
    print(f"Incremental batch {batch:03d}")

    new_customer_ids = list(range(state["next_customer_id"], state["next_customer_id"] + args.new_customers))
    new_product_ids = list(range(state["next_product_id"], state["next_product_id"] + args.new_products))
    cust_new = make_customers(new_customer_ids, now)
    prod_new = make_products(new_product_ids, now)

    updated_customer_ids = random.sample(range(1, state["next_customer_id"]), min(args.customer_updates, state["next_customer_id"] - 1))
    updated_product_ids = random.sample(range(1, state["next_product_id"]), min(args.product_updates, state["next_product_id"] - 1))
    cust_updates = make_customers(updated_customer_ids, now, relocate=True)
    prod_updates = make_products(updated_product_ids, now, reprice=True)

    all_customer_ids = list(range(1, state["next_customer_id"] + args.new_customers))
    new_order_ids = list(range(state["next_order_id"], state["next_order_id"] + args.new_orders))
    max_product_id = state["next_product_id"] + args.new_products - 1

    orders, line_items, payments = [], [], []
    for oid in new_order_ids:
        cid = random.choice(all_customer_ids)
        order, lines, pays = make_order_bundle(oid, cid, max_product_id, today, now, orders_index, payments_index)
        orders.append(order)
        line_items.extend(lines)
        payments.extend(pays)

    updated_order_ids = random.sample(range(1, state["next_order_id"]), min(args.order_updates, state["next_order_id"] - 1))
    updated_payment_ids = random.sample(range(1, state["next_payment_id"]), min(args.payment_updates, state["next_payment_id"] - 1))
    order_updates = make_order_updates(updated_order_ids, now, orders_index)
    payment_updates = make_payment_updates(updated_payment_ids, now, payments_index)

    write_csv("customers", batch, cust_new + cust_updates)
    write_csv("products", batch, prod_new + prod_updates)
    write_csv("orders", batch, orders + order_updates)
    write_csv("order_line_items", batch, line_items)
    write_csv("payments", batch, payments + payment_updates)

    state["next_customer_id"] += args.new_customers
    state["next_product_id"] += args.new_products
    state["next_order_id"] += args.new_orders
    state["next_payment_id"] += args.new_orders
    state["next_batch"] = batch + 1
    save_json(STATE_FILE, state)
    save_json(ORDERS_INDEX_FILE, orders_index)
    save_json(PAYMENTS_INDEX_FILE, payments_index)


def main():
    parser = argparse.ArgumentParser(description="Simulate a source system for the commerce data vault demo.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Generate the initial full load.")
    p_init.add_argument("--customers", type=int, default=200)
    p_init.add_argument("--products", type=int, default=80)
    p_init.add_argument("--orders", type=int, default=400)
    p_init.set_defaults(func=run_init)

    p_inc = sub.add_parser("increment", help="Generate one incremental batch (new rows + CDC updates).")
    p_inc.add_argument("--new-customers", type=int, default=10)
    p_inc.add_argument("--new-products", type=int, default=3)
    p_inc.add_argument("--new-orders", type=int, default=40)
    p_inc.add_argument("--customer-updates", type=int, default=8)
    p_inc.add_argument("--product-updates", type=int, default=4)
    p_inc.add_argument("--order-updates", type=int, default=15)
    p_inc.add_argument("--payment-updates", type=int, default=10)
    p_inc.set_defaults(func=run_increment)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
