---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/process/threadpool/threadpool_worker.cpp"
description: "绑定到 src/gausskernel/process/threadpool/threadpool_worker.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
file: "src/gausskernel/process/threadpool/threadpool_worker.cpp"
last_verified: "ed99bbde53"
content_sha256: "09e2f6499adf137337283ee7a30f45e8485468b7221e80ba0ae786b651777073"
---

# L3 文件知识 · src/gausskernel/process/threadpool/threadpool_worker.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-THRE-001] Worker 空闲等待标志与 pending 状态机
- **文件**：`src/gausskernel/process/threadpool/threadpool_worker.cpp`
- **路径**：`src/gausskernel/process/threadpool/threadpool_worker.cpp`
- **符号**：`ThreadPoolWorker::ThreadPoolWorker, ThreadPoolWorker::WakeUpToPendingIfFree, ThreadPoolWorker::WaitNextSession, m_thrd_idle_waiting, THREAD_PENDING, THREAD_EXIT`
- **约束**：仅当 worker 真正进入 cond_wait（m_thrd_idle_waiting==true）且 m_currentSession==NULL、非 THREAD_EXIT/THREAD_PENDING 时，WakeUpToPendingIfFree 才能切到 THREAD_PENDING；m_thrd_idle_waiting 必须在 pthread_cond_wait 前后置位/清零，否则并发下会把运行中 worker 误标 pending。
- **研发检查**：修改 worker 状态机时检查 m_thrd_idle_waiting 的置位/清零是否受同一 m_mutex 保护并覆盖所有唤醒路径。
- **负对照（防误报）**：WaitNextSession 在 THREAD_PENDING/THREAD_EXIT 时直接 break 不等待，是设计行为而非竞态。
- **见证**：`src/gausskernel/process/threadpool/threadpool_worker.cpp:80 ThreadPoolWorker::ThreadPoolWorker`
- **证据**：DTS-THREADPOOL-e2534061de
