import argparse
import json
import random
from pathlib import Path

from faker import Faker


fake = Faker()


def generate_customers(records: int, bad_data_rate: float = 0.01):

    customers = []

    for customer_id in range(1, records + 1):

        customer = {
            "customer_id": customer_id,
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email(),
            "country": fake.country(),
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
        default="0.01"
    )

    parser.add_argument(
        "--output",
        default="data/raw/customers.json"
    )

    args = parser.parse_args()

    customers = generate_customers(args.records, args.bad_data_rate)


    Path(args.output).parent.mkdir(parents=True, exist_ok=True)


    with open(args.output, "w") as file:
        json.dump(customers, file)


    print(
        f"Generated {len(customers)} customers"
    )


if __name__ == "__main__":
    main()