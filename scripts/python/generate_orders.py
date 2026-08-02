import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path


def generate_orders(
    records,
    customers,
    products
):

    orders = []

    for order_id in range(1, records + 1):

        orders.append(
            {
                "order_id": order_id,

                "customer_id": random.randint(
                    1,
                    customers
                ),

                "product_id": random.randint(
                    1,
                    products
                ),

                "quantity": random.randint(
                    1,
                    5
                ),

                "order_date": datetime.now(
                    timezone.utc
                ).date().isoformat()
            }
        )

    return orders


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--records",
        type=int,
        default=100000
    )

    parser.add_argument(
        "--customers",
        type=int,
        default=10000
    )

    parser.add_argument(
        "--products",
        type=int,
        default=5000
    )

    parser.add_argument(
        "--output",
        default="data/raw/orders.json"
    )

    args = parser.parse_args()


    orders = generate_orders(
        args.records,
        args.customers,
        args.products
    )


    Path(args.output).parent.mkdir(
        parents=True,
        exist_ok=True
    )


    with open(args.output, "w") as file:
        json.dump(orders, file)


    print(
        f"Generated {len(orders)} orders"
    )


if __name__ == "__main__":
    main()