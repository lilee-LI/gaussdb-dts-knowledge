---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/process/threadpool/knl_thread.cpp"
description: "绑定到 src/gausskernel/process/threadpool/knl_thread.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
file: "src/gausskernel/process/threadpool/knl_thread.cpp"
last_verified: "ed99bbde53"
content_sha256: "407c7c2a60ec39bdec9c0a4e81f8754f2a064d47a870ea9d31f6143c1c362b8e"
---

# L3 文件知识 · src/gausskernel/process/threadpool/knl_thread.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-THRE-004] 线程级上下文初始化遗漏导致跨会话残留
- **文件**：`src/gausskernel/process/threadpool/knl_thread.cpp`
- **路径**：`src/gausskernel/process/threadpool/knl_thread.cpp`
- **符号**：`knl_t_utils_init, knl_t_xlog_init, knl_t_postgres_init, KnlTPublicationInit, knlTSPQCxtInit, holdLoadPluginLock, inRedoExtendSegment, firstTimeSendConninfo, spq_in_processing`
- **约束**：knl_t_*_init 中新增的线程字段（SPQ/XLog/publication/utils）必须显式置 false/0；会话级 GUC 如 max_stack_depth_bytes 已迁至 u_sess，不应在 knl_t_postgres_init 再写 t_thrd。
- **研发检查**：对比 knl_t_*_init 与 t_thrd 结构体新增字段，确认均有初始化且未把会话级 GUC 放回线程级。
- **负对照（防误报）**：由 postmaster 全局设置且线程启动后只读的常量字段，无需在每次线程 init 重置。
- **见证**：`src/gausskernel/process/threadpool/knl_thread.cpp:1096 knl_t_utils_init`
- **证据**：DTS-THREADPOOL-fef6355cec, DTS-THREADPOOL-f2e9811864, DTS-THREADPOOL-4ed1ca2310, DTS-THREADPOOL-078cd82511, DTS-THREADPOOL-afa989e2d0
