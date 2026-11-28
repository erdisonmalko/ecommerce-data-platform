from common.spark import deduplicate_latest, split_valid_and_quarantined
from pyspark.sql import DataFrame, functions as F


def transform_customers(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    normalized_df = (
        df
        .withColumn("email", F.lower(F.trim(F.col("email"))))
        .withColumn("country", F.upper(F.trim(F.col("country"))))
    )

    invalid_condition = (
        F.col("customer_id").isNull()
        | F.col("first_name").isNull()
        | F.col("last_name").isNull()
        | F.col("email").isNull()
        | F.col("country").isNull()
    )

    quarantine_reason = (
        F.when(F.col("customer_id").isNull(), F.lit("Missing customer_id"))
        .when(F.col("first_name").isNull(), F.lit("Missing first_name"))
        .when(F.col("last_name").isNull(), F.lit("Missing last_name"))
        .when(F.col("email").isNull(), F.lit("Missing email"))
        .when(F.col("country").isNull(), F.lit("Missing country"))
    )
    valid_df, quarantine_df = split_valid_and_quarantined(
        normalized_df,
        invalid_condition,
        quarantine_reason,
    )
    return deduplicate_latest(valid_df, "customer_id"), quarantine_df


def transform_products(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    normalized_df = (
        df
        .withColumn("product_name", F.trim(F.col("product_name")))
        .withColumn("category", F.upper(F.trim(F.col("category"))))
    )

    invalid_condition = (
        F.col("product_id").isNull()
        | F.col("product_name").isNull()
        | (F.trim(F.col("product_name")) == "")
        | F.col("category").isNull()
        | (F.trim(F.col("category")) == "")
        | F.col("price").isNull()
        | (F.col("price") <= 0)
    )

    quarantine_reason = (
        F.when(F.col("product_id").isNull(), F.lit("Missing product_id"))
        .when(
            F.col("product_name").isNull() | (F.trim(F.col("product_name")) == ""),
            F.lit("Missing product_name")
        )
        .when(
            F.col("category").isNull() | (F.trim(F.col("category")) == ""),
            F.lit("Missing category")
        )
        .when(F.col("price").isNull(), F.lit("Missing price"))
        .when(F.col("price") <= 0, F.lit("Invalid price"))
    )
    valid_df, quarantine_df = split_valid_and_quarantined(
        normalized_df,
        invalid_condition,
        quarantine_reason,
    )
    return deduplicate_latest(valid_df, "product_id"), quarantine_df


def transform_orders(
    orders_df: DataFrame,
    customers_df: DataFrame,
    products_df: DataFrame,
) -> tuple[DataFrame, DataFrame]:
    customers_df = customers_df.select(
        F.col("customer_id").alias("_customer_id")
    ).dropDuplicates()
    products_df = products_df.select(
        F.col("product_id").alias("_product_id")
    ).dropDuplicates()

    normalized_df = orders_df.withColumn(
        "order_date",
        F.to_date(F.col("order_date")),
    )
    validated_df = (
        normalized_df
        .join(
            customers_df,
            normalized_df.customer_id == customers_df._customer_id,
            "left",
        )
        .join(
            products_df,
            normalized_df.product_id == products_df._product_id,
            "left",
        )
    )

    invalid_condition = (
        F.col("order_id").isNull()
        | F.col("customer_id").isNull()
        | F.col("product_id").isNull()
        | F.col("quantity").isNull()
        | (F.col("quantity") <= 0)
        | F.col("order_date").isNull()
        | F.col("_customer_id").isNull()
        | F.col("_product_id").isNull()
        | F.col("unit_price").isNull()
        | (F.col("unit_price") <= 0)
    )

    quarantine_reason = (
        F.when(F.col("order_id").isNull(), F.lit("Missing order_id"))
        .when(F.col("customer_id").isNull(), F.lit("Missing customer_id"))
        .when(F.col("product_id").isNull(), F.lit("Missing product_id"))
        .when(F.col("quantity").isNull(), F.lit("Missing quantity"))
        .when(F.col("quantity") <= 0, F.lit("Invalid quantity"))
        .when(F.col("order_date").isNull(), F.lit("Missing or invalid order_date"))
        .when(F.col("_customer_id").isNull(), F.lit("Customer does not exist"))
        .when(F.col("_product_id").isNull(), F.lit("Product does not exist"))
        .when(F.col("unit_price").isNull(), F.lit("Missing unit_price"))
        .when(F.col("unit_price") <= 0, F.lit("Invalid unit_price"))
    )
    valid_df, quarantine_df = split_valid_and_quarantined(
        validated_df,
        invalid_condition,
        quarantine_reason,
    )
    valid_df = valid_df.drop("_customer_id", "_product_id")
    quarantine_df = quarantine_df.drop("_customer_id", "_product_id")
    return deduplicate_latest(valid_df, "order_id"), quarantine_df
