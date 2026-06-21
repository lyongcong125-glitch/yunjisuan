# 云计算技术课程设计

---

## 目录

- [项目简介](#项目简介)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [部署架构](#部署架构)
- [前置准备](#前置准备)
- [第一部分：云计算平台搭建](#第一部分云计算平台搭建)
  - [1.1 本地联调](#11-本地联调)
  - [1.2 推送镜像到 SWR](#12-推送镜像到-swr)
  - [1.3 创建 CCE 集群](#13-创建-cce-集群)
  - [1.4 部署应用到集群](#14-部署应用到集群)
  - [1.5 配置持久化存储 PVC](#15-配置持久化存储-pvc)
  - [1.6 配置 ConfigMap Volume](#16-配置-configmap-volume)
  - [1.7 HPA 弹性伸缩](#17-hpa-弹性伸缩)
- [第二部分：Spark 大数据分析](#第二部分spark-大数据分析)
  - [2.1 环境准备：Spark Operator](#21-环境准备spark-operator)
  - [2.2 A-0：WordCount 验证](#22-a-0wordcount-验证)
  - [2.3 A-1：数据清洗](#23-a-1数据清洗)
  - [2.4 A-2：SQL 统计分析](#24-a-2sql-统计分析)
  - [2.5 A-3：性能对比与 Amdahl 分析](#25-a-3性能对比与-amdahl-分析)
- [性能对比结果](#性能对比结果)
- [常见问题排查](#常见问题排查)
- [清理资源](#清理资源)

---

## 项目简介

在华为云 CCE 上搭建 Kubernetes 集群，部署 Flask + Redis + Nginx 容器化 Web 应用，实现持久化存储、ConfigMap 配置管理和 HPA 弹性伸缩。在此基础上安装 Spark Operator 并通过 SparkApplication CR 提交 PySpark 作业，完成豆瓣电影数据集的清洗、SQL 统计分析和 Pandas vs PySpark 性能对比实验。

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 容器化 | Docker (多阶段构建) + Docker Compose |
| 编排 | Kubernetes v1.35 (华为云 CCE Standard) |
| 镜像仓库 | 华为云 SWR |
| 后端 | Python Flask + gunicorn + Redis |
| 前端 | Nginx 反向代理 + 静态页面 |
| 存储 | 华为云 EVS (csi-disk PVC) |
| 大数据 | PySpark 3.4 + Spark Operator v2.5.0 |
| 可视化 | matplotlib (Pandas vs PySpark 性能对比) |

---

## 项目结构

```
├── backend/                          Flask 后端 API
│   ├── app.py                        /api/ping 健康检查接口
│   ├── requirements.txt              flask/redis/pandas/requests/gunicorn
│   └── Dockerfile                    多阶段构建 (Builder → Runtime)
│
├── frontend/                         Nginx 前端
│   ├── Dockerfile                    nginx:1.25-alpine
│   ├── nginx.conf                    反向代理到后端 Service
│   └── static/index.html             含两人学号姓名
│
├── k8s/                              Kubernetes 资源 YAML
│   ├── backend-deployment.yaml       副本=2, ConfigMap+Secret 注入
│   ├── redis-deployment.yaml         副本=1, PVC 挂载 /data
│   ├── frontend-deployment.yaml      ConfigMap Volume 挂载 nginx.conf
│   ├── service.yaml                  backend LoadBalancer + frontend LB + redis ClusterIP
│   ├── configmap.yaml                REDIS_HOST/PORT 非敏感配置
│   ├── secret.yaml                   Redis 密码 (base64)
│   ├── pvc.yaml                      10Gi csi-disk
│   ├── hpa.yaml                      min=1, max=4, CPU>60%
│   └── nginx-configmap.yaml          Volume 挂载用 nginx 配置
│
├── spark/                            PySpark 分析脚本
│   ├── wordcount.py                  A-0 环境验证示例
│   ├── data_clean.py                 A-1 数据清洗 (两种策略)
│   ├── sql_analysis.py               A-2 4 个 SQL 查询
│   ├── perf_compare.py               A-3 PySpark 版性能测试
│   ├── pandas_local.py               A-3 Pandas 单机版
│   ├── plot_a3.py                    A-3 对比图 + Amdahl 双折线图
│   └── Dockerfile.spark              含数据集+脚本的 Spark 镜像
│
├── docker-compose.yml                本地联调 (backend + frontend + redis)
├── deploy.sh                         CloudShell 一键部署脚本
├── 实验报告.md                        完整实验报告
└── README.md                         本文件
```

---

## 部署架构

```
用户 → EIP (123.249.88.121:31520) → NodePort → backend-svc → backend Pods (gunicorn)
                                       ↓
                                   redis-svc (ClusterIP) → Redis Pod
                                       ↓
                              frontend-svc → Nginx Pod (ConfigMap Volume)
```

---

## 前置准备

| # | 操作 | 说明 |
|---|------|------|
| 1 | 注册华为云 | https://www.huaweicloud.com |
| 2 | 完成实名认证 | 需要身份证信息 |
| 3 | 申请"智能基座"代金券 | 课程代码 **SCAI004712** |
| 4 | 创建 AK/SK 访问密钥 | 控制台 → 我的凭证 → 访问密钥 |
| 5 | 开通 SWR / CCE / ELB 服务 | 用代金券按需开通 |
| 6 | 安装 Docker Desktop | https://www.docker.com |
| 7 | 安装 kubectl + Helm | `winget install Helm.Helm` |

> 代金券审批约 1-2 天，建议提前申请。

---

## 第一部分：云计算平台搭建

### 1.1 本地联调

```bash
# 构建并启动
docker compose up -d --build

# 验证后端 API
curl http://localhost:5000/api/ping
# → {"status":"ok","redis":"connected","student":"2023112472_郭智超","teammate":"2023112493_张宁宁"}

# 验证前端页面
curl http://localhost:8080

# 查看后端日志
docker compose logs backend
```

### 1.2 推送镜像到 SWR

```bash
# 构建后端和前端镜像
docker build -t backend:v1 ./backend
docker build -t frontend:v1 ./frontend

# 登录 SWR（替换 <AK> <SK> <ORG>）
docker login -u cn-north-4@<AK> -p <SK> swr.cn-north-4.myhuaweicloud.com

# 打标签并推送
docker tag backend:v1 swr.cn-north-4.myhuaweicloud.com/<ORG>/backend:v1
docker push swr.cn-north-4.myhuaweicloud.com/<ORG>/backend:v1
docker tag frontend:v1 swr.cn-north-4.myhuaweicloud.com/<ORG>/frontend:v1
docker push swr.cn-north-4.myhuaweicloud.com/<ORG>/frontend:v1
```

> **注意**: 如果推送报 `Invalid image, fail to parse 'manifest.json'`，请使用以下方式构建：
>
> ```bash
> docker buildx build --provenance=false -t backend:v1 ./backend --load
> docker buildx build --provenance=false -t frontend:v1 ./frontend --load
> ```

### 1.3 创建 CCE 集群

1. 登录华为云 CCE 控制台
2. 创建集群：

| 参数 | 配置 |
|------|------|
| 集群类型 | CCE Standard |
| 版本 | ≥ 1.27 |
| 网络模型 | Yangtse CNI (容器隧道网络) |
| 容器网段 | 自动设置 |
| Master 实例 | 单实例 |

3. 添加 Worker 节点：

| 参数 | 配置 |
|------|------|
| 节点数 | 2（Spark 任务需额外补 1-2 个 8GB 节点） |
| 规格 | c9.large.2 (2vCPU/4GB) |
| 操作系统 | Huawei Cloud EulerOS 2.0 |
| 登录方式 | 密码设置（可选） |
| 弹性公网 IP | 暂不使用 |

4. 配置 CloudShell：

```bash
# 确认节点就绪
kubectl get nodes -o wide
```

### 1.4 部署应用到集群

将所有 `<YOUR_ORG>` 替换为你的 SWR 组织名，然后：

**方式 A：使用 deploy.sh（推荐）**

```
将 deploy.sh 上传到 CloudShell → bash deploy.sh
```

**方式 B：逐个 apply**

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/nginx-configmap.yaml
kubectl apply -f k8s/redis-deployment.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
```

**验证部署：**

```bash
kubectl get pods
kubectl get svc
# 如果 LoadBalancer 的 EXTERNAL-IP 一直 <pending>，
# 给任一节点绑定弹性公网 IP，用 NodePort 访问：
curl http://<EIP>:<NodePort>/api/ping
# → {"redis":"connected","status":"ok","student":"2023112472_郭智超","teammate":"2023112493_张宁宁"}
```

### 1.5 配置持久化存储 PVC

```bash
# PVC 已在上一步创建，验证状态
kubectl get pvc
# redis-data-pvc   Bound   10Gi   RWO   csi-disk

# 写入测试数据
kubectl exec -it <redis-pod> -- redis-cli SET testkey "hello"

# 删除 Pod 触发重建
kubectl delete pod <redis-pod>

# 重建后验证数据持久化
kubectl exec -it <new-redis-pod> -- redis-cli GET testkey
# → "hello"
```

### 1.6 配置 ConfigMap Volume

```bash
# 查看挂载的 nginx 配置
kubectl exec -it <frontend-pod> -- cat /etc/nginx/conf.d/default.conf
# → proxy_pass http://backend-svc:5000;

# 修改 ConfigMap 端口验证
kubectl edit configmap nginx-config
# 将 5000 改为 5001

# 重启前端 Pod 使配置生效（subPath 方式不支持热更新）
kubectl rollout restart deployment frontend

# 验证文件更新
kubectl exec -it <new-frontend-pod> -- cat /etc/nginx/conf.d/default.conf
# → proxy_pass http://backend-svc:5001;
```

### 1.7 HPA 弹性伸缩

```bash
# 确认 metrics-server 可用
kubectl top nodes

# 创建 HPA（已包含在 deploy.sh 中）
kubectl get hpa

# 压测（替换 EIP 和 NodePort）
for i in {1..10000}; do
  curl -s -o /dev/null http://<EIP>:<NodePort>/api/ping &
done

# 监控 Pod 数量变化
kubectl get pods -w
```

> 如果 metrics-server 不可用（HPA 未触发），报告中分析扩容延迟原因、冷却时间意义和降本价值即可。

---

## 第二部分：Spark 大数据分析

### 2.1 环境准备：Spark Operator

```bash
# 1. 推送 Spark Operator 镜像到 SWR
docker load -i 离线包/spark/spark-operator-2.5.0.tar
docker tag ghcr.io/kubeflow/spark-operator/controller:2.5.0 \
  swr.cn-north-4.myhuaweicloud.com/<ORG>/spark-operator:2.5.0
docker push swr.cn-north-4.myhuaweicloud.com/<ORG>/spark-operator:2.5.0

# 2. 安装 CRD
kubectl create -f sparkoperator.k8s.io_sparkapplications.yaml --save-config=false
kubectl create -f sparkoperator.k8s.io_scheduledsparkapplications.yaml --save-config=false

# 3. 部署 Operator
kubectl apply -f spark-operator-deployment.yaml

# 4. 调整启动参数（关键！默认参数不可用）
kubectl patch deployment spark-operator -n spark-operator --type=json -p='[
  {"op":"replace","path":"/spec/template/spec/containers/0/args",
   "value":["controller","start","--namespaces","default"]}
]'

# 5. 创建 ServiceAccount
kubectl create serviceaccount spark -n default
kubectl create clusterrolebinding spark-role \
  --clusterrole=edit --serviceaccount=default:spark
```

### 2.2 A-0：WordCount 验证

```bash
# 确保 Spark 节点资源充足（建议 2vCPU/8GB 节点）
# 提交 WordCount
kubectl create -f spark-wordcount.yaml

# 监控 Pod，当 Driver + Executor 都 Running 时截图
kubectl get pods -w

# 完成后查看状态
kubectl describe sparkapplication pyspark-analysis | grep -A20 "Status:"
# → State: COMPLETED

# 查看日志
kubectl logs pyspark-analysis-driver --tail=10
```

### 2.3 A-1：数据清洗

```bash
# 构建含数据集的 Spark 镜像
docker buildx build --provenance=false -t spark-data:v1 -f spark/Dockerfile.spark . --load
docker tag spark-data:v1 swr.cn-north-4.myhuaweicloud.com/<ORG>/spark-data:v1
docker push swr.cn-north-4.myhuaweicloud.com/<ORG>/spark-data:v1

# 提交清洗作业
kubectl create -f /tmp/a1-job.yaml
kubectl logs spark-a1-clean-driver | grep -v "INFO\|WARN\|DEBUG"
```

**执行效果：** 加载 117,156 行豆瓣电影数据，统计各字段缺失值；采用两种策略处理（删除缺失率 >50% 的 `summary` 列 + 其余 string 字段用 "Unknown" 填充）。

### 2.4 A-2：SQL 统计分析

执行 4 个查询：GROUP BY 聚合、ORDER BY Top-N、时间维度趋势、窗口函数。

```bash
kubectl create -f /tmp/a2-job.yaml
kubectl logs spark-a2-sql-driver | grep -v "INFO\|WARN\|DEBUG"
```

### 2.5 A-3：性能对比与 Amdahl 分析

```bash
# 本地执行 Pandas 版
cd d:\VSC\Docker\keshe
python spark/pandas_local.py

# PySpark 1 Executor
kubectl create -f /tmp/a3-1.yaml
kubectl logs spark-a3-1-driver | grep "耗时"

# PySpark 2 Executors
kubectl create -f /tmp/a3-2.yaml
kubectl logs spark-a3-2-driver | grep "耗时"

# 生成对比图
python spark/plot_a3.py
```

---

## 性能对比结果

| 方式 | 运行时间 | 加速比（vs Pandas） |
|------|---------|-------------------|
| Pandas 单机 | **0.61s** | 1.00x |
| PySpark（1 Executor） | **9.16s** | 0.067x |
| PySpark（2 Executors） | **9.43s** | 0.065x |

**Amdahl 分析：** 估算可并行比例 f≈0.85，串行固定开销（JVM 启动 + 序列化 + 调度 ≈ 8-9s）主导总耗时。小数据量（5.8 万行）不适合 Spark 并行，Pandas 单机更优。

---

## 常见问题排查

| 问题 | 原因 | 解决 |
|------|------|------|
| `SWR manifest 解析失败` | Docker BuildKit 生成的 attestation 不兼容 | `docker buildx build --provenance=false` |
| `Invalid image, fail to parse 'manifest.json'` | 同上 | 用 `--provenance=false` 构建后推送 |
| `ELB 自动创建 pending` | 华为云安全策略限制 | 用 ECS 绑定 EIP + NodePort 替代 |
| `Pod Pending: Insufficient memory` | 节点内存不足 | 增加 2vCPU/8GB 节点 |  
| `ImagePullBackOff` | SWR 镜像私有，需认证 | 创建 `swr-secret` 并配置 `imagePullSecrets` |
| `Spark Operator CrashLoopBackOff` | 启动参数错误 | 调整为 `controller start --namespaces default` |
| `CRD annotation 超限` | kubectl apply 写入过大 annotation | 用 `kubectl create --save-config=false` |
| `metrics-server 不可用` | CCE 安全策略 | 报告中分析 HPA 原理代替实测 |

---

## 清理资源

实验结束后释放华为云资源以避免代金券超额：

```bash
# 1. 删除 CCE 集群（勾选"释放关联资源"）
# 2. 释放弹性公网 IP
# 3. 删除 ELB（如有残留）
# 4. 删除 OBS 桶（如创建了）
```

**按此顺序：** ECS 节点 → CCE 集群 → EIP → ELB → OBS
