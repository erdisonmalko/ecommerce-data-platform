"""
Synthetic ecommerce order data generator.

Simulates an upstream order management system producing
raw JSON files consumed by the Bronze ingestion layer.
"""

import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path


def generate_orders(
    records: int,
    customers: int,
    products: int,
    bad_data_rate: float = 0.01
):

    orders = []

    for order_id in range(1, records + 1):

        order = {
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


        if random.random() < bad_data_rate:

            issue = random.choice(
                [
                    "invalid_customer",
                    "invalid_product",
                    "invalid_quantity",
                    "missing_order_date"
                ]
            )


            if issue == "invalid_customer":

                order["customer_id"] = random.randint(
                    customers + 1,
                    customers * 2
                )


            elif issue == "invalid_product":

                order["product_id"] = random.randint(
                    products + 1,
                    products * 2
                )


            elif issue == "invalid_quantity":

                order["quantity"] = 0


            elif issue == "missing_order_date":

                order["order_date"] = None


        orders.append(order)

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
        "--bad-data-rate",
        type=float,
        default=0.01
    )


    parser.add_argument(
        "--seed",
        type=int,
        default=42
    )


    parser.add_argument(
        "--output",
        default="data/raw/orders.json"
    )


    args = parser.parse_args()


    random.seed(args.seed)


    orders = generate_orders(
        args.records,
        args.customers,
        args.products,
        args.bad_data_rate
    )


    Path(args.output).parent.mkdir(
        parents=True,
        exist_ok=True
    )


    with open(args.output, "w") as file:

        json.dump(
            orders,
            file,
            indent=2
        )


    print(
        f"Generated {len(orders)} orders"
    )


if __name__ == "__main__":
    main()