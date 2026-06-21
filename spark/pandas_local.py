"""
云计算课设 - A-3 性能对比：Pandas 本地版
查询：按类型 GROUP BY 统计 count + avg_rating（对标 A-2 查询1）
"""
import pandas as pd
import time

start = time.time()

# 读 CSV（用本地路径）
df = pd.read_csv("douban_movies.csv", on_bad_lines="skip")

# 清理：去掉空值
df = df.dropna(subset=["genres", "rating_score"])
df["rating_score"] = pd.to_numeric(df["rating_score"], errors="coerce")
df = df.dropna(subset=["rating_score"])

# GROUP BY 聚合（对标 A-2 查询1）
result = df.groupby("genres").agg(
    count=("rating_score", "count"),
    avg_rating=("rating_score", "mean"),
    max_rating=("rating_score", "max")
).reset_index().sort_values("count", ascending=False)

elapsed = time.time() - start

print(result.head(15))
print(f"\n>>> Pandas 单机耗时: {elapsed:.2f}s")
print(f">>> 总记录数: {len(df)}, 类型数: {len(result)}")
