"""Демонстраційна точка входу для варіанта 3."""

from __future__ import annotations

import argparse

from .models import Product
from .parallel import process_sum_demo, run_threading_demo
from .store import InventoryStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Демонстрація інтернет-магазину")
    parser.add_argument(
        "--demo",
        choices=("store", "threads", "process"),
        default="store",
    )
    args = parser.parse_args()

    if args.demo == "threads":
        print(run_threading_demo(workers=4, increments=100))
        return
    if args.demo == "process":
        print({"process_sum": process_sum_demo([1, 2, 3, 4])})
        return

    store = InventoryStore(
        [
            Product("A-1", "Ноутбук", "Електроніка", 25_000, 2),
            Product("B-1", "Миша", "Електроніка", 800, 5),
            Product("C-1", "Кава", "Продукти", 250, 10),
        ]
    )
    print(
        {
            "products": len(store.products()),
            "inventory_value": store.inventory_value(),
            "expensive_sku": store.most_expensive().sku,
            "electronics_stock": store.category_stats("Електроніка").stock_units,
        }
    )


if __name__ == "__main__":
    main()
