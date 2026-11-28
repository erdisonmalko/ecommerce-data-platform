CREATE CATALOG IF NOT EXISTS ecommerce_dev;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.bronze;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.silver;
CREATE SCHEMA IF NOT EXISTS ecommerce_dev.gold;
CREATE VOLUME IF NOT EXISTS ecommerce_dev.bronze.raw;