"""
云计算课设 - B-1 并行矩阵乘法（方向B备用）

通信模式：Scatter 分发行块 → 局部计算 → Gather 收集结果
"""
from mpi4py import MPI
import numpy as np
import time

comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()

N = 8  # 矩阵规模，测试时改为 800

# ──────── 串行版本（仅在 rank=0 运行）────────
def matmul_serial(A, B):
    """串行矩阵乘法 O(n³)"""
    n = A.shape[0]
    C = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            for k in range(n):
                C[i, j] += A[i, k] * B[k, j]
    return C

# ──────── MPI 并行版本 ────────
if rank == 0:
    # 主节点：生成矩阵
    A = np.random.rand(N, N)
    B = np.random.rand(N, N)

    # 串行计算
    start = time.time()
    C_serial = matmul_serial(A, B)
    serial_time = time.time() - start
    print(f"串行耗时: {serial_time:.4f}s")

    # 准备分发的数据：按行分割 A
    rows_per_proc = N // size
    scattered_rows = np.zeros((rows_per_proc, N)) if rank != 0 else None
else:
    A = None
    B = None
    scattered_rows = np.zeros((rows_per_proc, N))

# Scatter：将 A 矩阵的行分发给所有进程
# 【通信原语说明】Scatter：根进程将数据分块发送给所有进程，各进程收到自己的那一块
A_local = np.zeros((rows_per_proc, N))
comm.Scatter(A, A_local, root=0)  # ← Scatter：分发

# Bcast：将 B 矩阵广播给所有进程
# 【通信原语说明】Bcast：根进程将同一份数据发送给所有进程
B_local = np.zeros((N, N)) if rank != 0 else B
comm.Bcast(B, root=0)  # ← Bcast：广播

# 局部矩阵乘法
C_local = np.zeros((rows_per_proc, N))
for i in range(rows_per_proc):
    for j in range(N):
        for k in range(N):
            C_local[i, j] += A_local[i, k] * B_local[k, j]

# Gather：收集各进程的计算结果
# 【通信原语说明】Gather：所有进程将数据发送给根进程，根进程按序拼接
C_parallel = None
if rank == 0:
    C_parallel = np.zeros((N, N))
comm.Gather(C_local, C_parallel, root=0)  # ← Gather：收集

if rank == 0:
    parallel_time = time.time() - start if 'start' in dir() else 0
    print(f"并行耗时: {parallel_time:.4f}s")

    # 验证结果一致性
    if np.allclose(C_serial, C_parallel, atol=1e-8):
        print("✅ 串行和并行结果一致")
    else:
        print("❌ 结果不一致")
        print("最大差异:", np.max(np.abs(C_serial - C_parallel)))
