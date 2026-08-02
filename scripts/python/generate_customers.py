from datetime import datetime
import json
from pathlib import Path


customers = [
    {
        "customer_id": 1,
        "first_name": "John",
        "last_name": "Smith",
        "country": "USA",
        "created_at": datetime.now().isoformat()
    },
    {
        "customer_id": 2,
        "first_name": "Anna",
        "last_name": "Brown",
        "country": "UK",
        "created_at": datetime.now().isoformat()
    }
]


output = Path("data/customers.json")

output.parent.mkdir(
    exist_ok=True
)


with open(output, "w") as f:

    json.dump(
        customers,
        f,
        indent=4
    )


print(
    f"Generated {len(customers)} customers"
)