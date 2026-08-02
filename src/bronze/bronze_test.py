# Databricks notebook source

from pyspark.sql import SparkSession


def main():

    spark = SparkSession.builder.getOrCreate()

    data = [
        ("customer_1", "Erdison"),
        ("customer_2", "Test")
    ]

    df = spark.createDataFrame(
        data,
        ["customer_id", "name"]
    )

    df.show()


if __name__ == "__main__":
    main()