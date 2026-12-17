---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/process/threadpool/threadpool_controler.cpp"
description: "绑定到 src/gausskernel/process/threadpool/threadpool_controler.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
file: "src/gausskernel/process/threadpool/threadpool_controler.cpp"
last_verified: "ed99bbde53"
content_sha256: "5bf4464078d763c0dffafce352da3b0dcaf0e8e949872b36e4391566ae4db4f3"
---

# L3 文件知识 · src/gausskernel/process/threadpool/threadpool_controler.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-THRE-003] CPU/NUMA 探测不得依赖易变的 lscpu 解析
- **文件**：`src/gausskernel/process/threadpool/threadpool_controler.cpp`
- **路径**：`src/gausskernel/process/threadpool/threadpool_controler.cpp`
- **符号**：`ThreadPoolControler::GetCpuAndNumaNum, std::thread::hardware_concurrency, popen, NUMA node(s)`
- **约束**：新版本 lscpu 的 "CPU(s)" 行可能缺失、本地化或与 On-line 行冲突，CPU 总数必须用 std::thread::hardware_concurrency() 获取；lscpu 仅在强制 en_US.UTF-8 时解析 "NUMA node(s)"。
- **研发检查**：修改线程池 CPU/NUMA 计算时避免解析 CPU(s) 文本，并在无 lscpu 时保证 totalCpuNum 有值。
- **负对照（防误报）**：解析 "NUMA node(s)" 属于有意保留的逻辑，不是同类解析错误。
- **见证**：`src/gausskernel/process/threadpool/threadpool_controler.cpp:592 ThreadPoolControler::GetCpuAndNumaNum`
- **证据**：DTS-THREADPOOL-a5957a205b
