from __future__ import annotations

from pathlib import Path
from typing import Any

from .db import get_connection, init_db


def bootstrap(db_path: Path) -> None:
    init_db(db_path)


def list_products(db_path: Path) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT id, name, category, price, stock, created_at FROM products ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def add_product(db_path: Path, name: str, category: str, price: float, stock: int) -> None:
    conn = get_connection(db_path)
    with conn:
        conn.execute(
            "INSERT INTO products(name, category, price, stock) VALUES(?, ?, ?, ?)",
            (name.strip(), category.strip(), price, stock),
        )
    conn.close()


def record_sale(db_path: Path, product_id: int, quantity: int) -> tuple[bool, str]:
    conn = get_connection(db_path)
    product = conn.execute(
        "SELECT id, name, price, stock FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if not product:
        conn.close()
        return False, "商品不存在"

    if quantity <= 0:
        conn.close()
        return False, "销售数量必须大于 0"

    if product["stock"] < quantity:
        conn.close()
        return False, f"库存不足：当前仅剩 {product['stock']} 件"

    total = float(product["price"]) * quantity
    with conn:
        conn.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ?",
            (quantity, product_id),
        )
        conn.execute(
            "INSERT INTO sales(product_id, quantity, total_amount) VALUES(?, ?, ?)",
            (product_id, quantity, total),
        )
    conn.close()
    return True, f"销售成功：{product['name']} x{quantity}，金额 ¥{total:.2f}"


def recent_sales(db_path: Path, limit: int = 10) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT s.id, p.name AS product_name, s.quantity, s.total_amount, s.sold_at
        FROM sales s
        JOIN products p ON s.product_id = p.id
        ORDER BY s.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def dashboard_stats(db_path: Path) -> dict[str, Any]:
    conn = get_connection(db_path)
    product_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    inventory_count = conn.execute("SELECT COALESCE(SUM(stock), 0) FROM products").fetchone()[0]
    sales_count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    revenue = conn.execute("SELECT COALESCE(SUM(total_amount), 0) FROM sales").fetchone()[0]
    conn.close()
    return {
        "product_count": product_count,
        "inventory_count": inventory_count,
        "sales_count": sales_count,
        "revenue": float(revenue),
    }
