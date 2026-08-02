"""
Synthetic ecommerce product data generator.

Simulates an upstream product catalog system producing
raw JSON files consumed by the Bronze ingestion layer.
"""

import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from faker import Faker


CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home",
    "Sports",
    "Books"
]


def generate_products(
    fake: Faker,
    records: int,
    bad_data_rate: float = 0.01
):
    products = []

    for product_id in range(1, records + 1):

        product = {
            "product_id": product_id,
            "product_name": fake.catch_phrase(),
            "category": random.choice(
                CATEGORIES
            ),
            "price": round(
                random.uniform(5, 2500),
                2
            ),
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }


        if random.random() < bad_data_rate:

            issue = random.choice(
                [
                    "missing_product_name",
                    "invalid_price",
                    "missing_category"
                ]
            )


            if issue == "missing_product_name":

                product["product_name"] = None


            elif issue == "invalid_price":

                product["price"] = -1


            elif issue == "missing_category":

                product["category"] = None


        products.append(product)

    return products


def main():

    parser = argparse.ArgumentParser()


    parser.add_argument(
        "--records",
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
        default="data/raw/products.json"
    )


    args = parser.parse_args()


    random.seed(args.seed)
    Faker.seed(args.seed)

    fake = Faker()


    products = generate_products(
        fake,
        args.records,
        args.bad_data_rate
    )


    Path(args.output).parent.mkdir(
        parents=True,
        exist_ok=True
    )


    with open(args.output, "w") as file:

        json.dump(
            products,
            file,
            indent=2
        )


    print(
        f"Generated {len(products)} products"
    )


if __name__ == "__main__":
    main()