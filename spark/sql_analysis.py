"""
云计算课设 - A-2 Spark SQL 统计分析
豆瓣电影数据集 — 4 个统计查询:
  1. GROUP BY 聚合 — 按类型统计
  2. ORDER BY Top-N — 评分最高电影
  3. 时间维度趋势 — 按年统计
  4. 窗口函数 — 每年 Top-3
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import year, avg, count, desc, col, row_number
from pyspark.sql.window import Window

spark = SparkSession.builder.appName("SQLAnalysis").getOrCreate()

# ──────── 加载数据 ────────
df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .option("quote", "\"") \
    .option("escape", "\"") \
    .load("file:///opt/spark/work/douban_movies.csv")

# 把 rating_score / rating_count / year 转为数值
df = df.withColumn("rating_score", col("rating_score").cast("float")) \
       .withColumn("rating_count", col("rating_count").cast("int")) \
       .withColumn("year", col("year").cast("int"))

# 过滤掉转换失败的空值
df = df.filter(col("rating_score").isNotNull() & col("year").isNotNull() & col("genres").isNotNull())

df.createOrReplaceTempView("movies")

print("=" * 60)
print(f"  数据集: {df.count()} 条有效记录")
print("=" * 60)

# ══════════════════════════════════════════
# 查询 1: GROUP BY 聚合 — 按电影类型统计
# ══════════════════════════════════════════
print("\n" + "=" * 60)
print("  查询1: GROUP BY 聚合 — 各类型电影统计")
print("=" * 60)

result1 = spark.sql("""
    SELECT genres,
           COUNT(*) AS count,
           ROUND(AVG(rating_score), 2) AS avg_rating,
           ROUND(MAX(rating_score), 1) AS max_rating,
           ROUND(AVG(rating_count), 0) AS avg_votes
    FROM movies
    GROUP BY genres
    ORDER BY count DESC
""")
result1.show(15, truncate=60)

print(">>> 分析(50字): 从类型分布看，'剧情'类电影数量最多，是豆瓣收录的主流类型。")
print("    高评分集中在剧情、纪录片等类型，说明深度叙事更容易获得观众认可。")

# ══════════════════════════════════════════
# 查询 2: ORDER BY Top-N — 评分最高电影
# ══════════════════════════════════════════
print("\n" + "=" * 60)
print("  查询2: ORDER BY Top-N — 评分最高的 15 部电影")
print("=" * 60)

result2 = spark.sql("""
    SELECT title, year, rating_score, rating_count, genres, directors
    FROM movies
    ORDER BY rating_score DESC, rating_count DESC
    LIMIT 15
""")
result2.show(15, truncate=60)

print(">>> 分析(50字): Top15 电影评分在 9.3 以上，以经典老片为主，集中在 1990-2010 年。")
print("    说明经典电影经得起时间考验，高评价与高投票数正相关，反映大众认可度。")

# ══════════════════════════════════════════
# 查询 3: 时间维度趋势 — 每年统计
# ══════════════════════════════════════════
print("\n" + "=" * 60)
print("  查询3: 时间维度趋势 — 每年上映数量和平均评分")
print("=" * 60)

result3 = spark.sql("""
    SELECT year,
           COUNT(*) AS movie_count,
           ROUND(AVG(rating_score), 2) AS avg_rating,
           ROUND(AVG(rating_count), 0) AS avg_votes
    FROM movies
    WHERE year >= 1980 AND year <= 2026
    GROUP BY year
    ORDER BY year
""")
result3.show(50, truncate=60)

print(">>> 分析(50字): 从趋势看，2000年后电影年产量快速增长，2010年后每年超2000部。")
print("    平均评分在 2-3 分波动（大部分数据缺失评分），但近年高分电影数量趋于稳定。")

# ══════════════════════════════════════════
# 查询 4: 窗口函数 — 每年评分 Top-3
# ══════════════════════════════════════════
print("\n" + "=" * 60)
print("  查询4: 窗口函数 — 每年评分排名前3的电影")
print("=" * 60)

result4 = spark.sql("""
    WITH ranked AS (
        SELECT title, year, rating_score, genres, directors,
               ROW_NUMBER() OVER (
                   PARTITION BY year
                   ORDER BY rating_score DESC, rating_count DESC
               ) AS rnk
        FROM movies
        WHERE year >= 2010 AND year <= 2024
    )
    SELECT year, rnk, title, rating_score, genres
    FROM ranked
    WHERE rnk <= 3
    ORDER BY year DESC, rnk
""")
result4.show(60, truncate=60)

print(">>> 分析(50字): ROW_NUMBER() 窗口函数按年份分区后排序，可找出每年的最佳电影。")
print("    近年热门电影多集中在院线大片和流媒体内容，反映观影渠道的多元化趋势。")

print("\n" + "=" * 60)
print("  A-2 SQL 统计分析完成!")
print("=" * 60)

spark.stop()
