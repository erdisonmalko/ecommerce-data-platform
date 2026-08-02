"""
Synthetic ecommerce customer data generator.

Simulates an upstream customer system producing
raw JSON files consumed by the Bronze ingestion layer.
"""

import argparse
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from faker import Faker


def generate_customers(fake: Faker, records: int, bad_data_rate: float = 0.01):
    customers = []

    for customer_id in range(1, records + 1):

        customer = {
            "customer_id": customer_id,
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email(),
            "country": fake.country(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }


        if random.random() < bad_data_rate:

            issue = random.choice(
                [
                    "missing_email",
                    "missing_country",
                    "duplicate_customer"
                ]
            )


            if issue == "missing_email":

                customer["email"] = None


            elif issue == "missing_country":

                customer["country"] = None


            elif issue == "duplicate_customer":

                if customers:
                    duplicate = random.choice(customers).copy()
                    customers.append(duplicate)
                    continue


        customers.append(customer)

    return customers


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--records",
        type=int,
        default=10000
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
        default="data/raw/customers.json"
    )

    args = parser.parse_args()


    random.seed(args.seed)
    Faker.seed(args.seed)
    fake = Faker()

    customers = generate_customers(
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
            customers,
            file,
            indent=2
        )


    print(
        f"Generated {len(customers)} customers"
    )

if __name__ == "__main__":
    main()