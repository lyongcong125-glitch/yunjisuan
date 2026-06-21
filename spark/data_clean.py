"""
云计算课设 - A-1 数据清洗

豆瓣电影数据集
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, when, isnull, isnan, mean, stddev, min as smin, max as smax, round as sround

spark = SparkSession.builder.appName("DataCleaning").getOrCreate()

# ───────── 1. 加载数据 ─────────
df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .option("quote", "\"") \
    .option("escape", "\"") \
    .load("file:///opt/spark/work/douban_movies.csv")

total_before = df.count()
print("\n" + "=" * 60)
print(f"  数据集加载完成: {total_before} 行, {len(df.columns)} 列")
print("=" * 60)

# ───────── 2. Schema ─────────
print("\n【1. 数据 Schema】")
df.printSchema()

# ───────── 3. 前5行 ─────────
print("\n【2. 前 5 行数据】")
df.show(5, truncate=80)

# ───────── 4. 缺失值比例 ─────────
print("\n【3. 各字段缺失值比例】")
null_stats = df.select([
    sround(count(when(isnull(c) | isnan(c), True)) / total_before * 100, 2).alias(c)
    for c in df.columns
])
null_stats.show()

# ───────── 5. 缺失值处理 ─────────
df_clean = df

# 策略1：缺失率 > 50% 的列直接删除
print("\n【4. 缺失值处理策略】")
print(f"\n>> 策略1: dropna 删除缺失比例 > 50% 的列")
columns_to_drop = []
for col_name in df.columns:
    null_ratio = df.filter(isnull(col(col_name))).count() / total_before
    if null_ratio > 0.5:
        columns_to_drop.append(col_name)
        print(f"   - 删除列 '{col_name}'（缺失率 {null_ratio:.2%}），原因：缺失超过一半，无法有效填充")
if columns_to_drop:
    df_clean = df_clean.drop(*columns_to_drop)

# 策略2：数值型字段用均值填充
print(f"\n>> 策略2: fillna 数值型字段用均值填充")
numeric_cols = [c for c, t in df_clean.dtypes if t in ('int', 'bigint', 'float', 'double')]
if numeric_cols:
    for c in numeric_cols:
        null_count = df_clean.filter(isnull(col(c))).count()
        if null_count > 0:
            mean_val = df_clean.select(sround(mean(c), 2)).collect()[0][0]
            df_clean = df_clean.fillna({c: mean_val})
            print(f"   - 列 '{c}': {null_count} 个缺失 → 用均值 {mean_val} 填充")
else:
    # 如果 inferSchema 把所有列读成 string（CSV含多行文本导致）
    print("   - 数值列均被识别为 string 类型（CSV 含多行文本字段），改用过滤空行方式处理")
    # 删掉空行
    df_clean = df_clean.na.drop(how="all")
    print(f"   - 删除全空行: {total_before - df_clean.count()} 行")

# 策略3：类别型字段用 "Unknown" 填充
print(f"\n>> 策略3: fillna 类别型字段（字符串）用 'Unknown' 填充")
string_cols = [c for c, t in df_clean.dtypes if t == 'string']
filled_count = 0
for c in string_cols:
    null_count = df_clean.filter(isnull(col(c))).count()
    if null_count > 0:
        df_clean = df_clean.fillna({c: "Unknown"})
        filled_count += 1
print(f"   - 填充了 {filled_count} 个字符串字段")

# ───────── 6. 清洗前后对比 ─────────
total_after = df_clean.count()
print("\n" + "=" * 60)
print("【5. 清洗前后对比】")
print(f"  清洗前: {total_before} 行, {len(df.columns)} 列")
print(f"  清洗后: {total_after} 行, {len(df_clean.columns)} 列")
print(f"  删除行: {total_before - total_after}")
print(f"  删除列: {len(df.columns) - len(df_clean.columns)} ({', '.join(columns_to_drop) if columns_to_drop else '无'})")
print("=" * 60)

# ───────── 7. 统计信息 ─────────
print("\n【6. 清洗后各字段基本统计信息】")
df_clean.describe().show(truncate=60)

print("\n" + "=" * 60)
print("  A-1 数据清洗完成!")
print("=" * 60)

spark.stop()
