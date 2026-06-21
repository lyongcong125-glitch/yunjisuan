"""
云计算课设 - A-3 性能对比：PySpark 版

查询：按类型 GROUP BY 统计（对标 A-2 查询1）
executor 数量通过 SparkApplication 控制
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, avg, max, round as sround
import time

spark = SparkSession.builder.appName("PerfCompare").getOrCreate()

start = time.time()

df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .option("quote", "\"") \
    .load("file:///opt/spark/work/douban_movies.csv")

df = df.withColumn("rating_score", col("rating_score").cast("float"))
df = df.filter(col("rating_score").isNotNull() & col("genres").isNotNull())

result = df.groupBy("genres").agg(
    count("rating_score").alias("count"),
    sround(avg("rating_score"), 2).alias("avg_rating"),
    max("rating_score").alias("max_rating")
).orderBy(col("count").desc())

# 触发执行（Spark 是延迟执行的）
row_count = result.count()

elapsed = time.time() - start

print("\n" + "=" * 60)
print(f"  PySpark GROUP BY 聚合耗时: {elapsed:.2f}s")
print(f"  总记录数: {df.count()}, 类型数: {row_count}")
print("=" * 60)
print("\n前15行结果:")
result.show(15, truncate=50)

spark.stop()
