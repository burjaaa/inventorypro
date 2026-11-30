from datetime import datetime


def notify_low_stock(
    product_id: int,
    product_name: str,
    sku: str,
    current_stock: int,
    min_stock_level: int,
) -> None:
    print("=" * 60)
    print("Low-stock alert!")
    print(f"Time: {datetime.now()}")
    print(f"Product: {product_name} (SKU: {sku}, ID: {product_id})")
    print(f"Current stock: {current_stock}")
    print(f"Minimum stock level: {min_stock_level}")
    print("=" * 60)