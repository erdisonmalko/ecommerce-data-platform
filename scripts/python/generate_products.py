import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from faker import Faker


fake = Faker()


CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home",
    "Sports",
    "Books"
]


def generate_products(records):

    products = []

    for product_id in range(1, records + 1):

        products.append(
            {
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
        )

    return products


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--records",
        type=int,
        default=5000
    )

    parser.add_argument(
        "--output",
        default="data/raw/products.json"
    )

    args = parser.parse_args()


    products = generate_products(
        args.records
    )


    Path(args.output).parent.mkdir(
        parents=True,
        exist_ok=True
    )


    with open(args.output, "w") as file:
        json.dump(products, file)


    print(
        f"Generated {len(products)} products"
    )


if __name__ == "__main__":
    main()