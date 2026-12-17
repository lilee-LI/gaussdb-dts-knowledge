---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/process/threadpool/threadpool_sessctl.cpp"
description: "绑定到 src/gausskernel/process/threadpool/threadpool_sessctl.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
file: "src/gausskernel/process/threadpool/threadpool_sessctl.cpp"
last_verified: "ed99bbde53"
content_sha256: "dacde7eb33570a3e54d2cfcfdf2a7838421d8c616474967a1c8ce2a347e7b937"
---

# L3 文件知识 · src/gausskernel/process/threadpool/threadpool_sessctl.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-THRE-002] 空闲事务超时计数不得覆盖 GUC 值
- **文件**：`src/gausskernel/process/threadpool/threadpool_sessctl.cpp`
- **路径**：`src/gausskernel/process/threadpool/threadpool_sessctl.cpp`
- **符号**：`ThreadPoolSessControl::CheckIdleInTransactionSessionTimeout, IdleInTransactionSessionTimeoutCount, IdleInTransactionSessionTimeout, CloseClientSocket`
- **约束**：该函数在超时关闭会话后应自增 IdleInTransactionSessionTimeoutCount，不能自增同名的 GUC 参数 IdleInTransactionSessionTimeout，否则会改写用户会话超时配置。
- **研发检查**：检查超时/清理逻辑中计数器与 GUC 字段名是否区分，禁止对 GUC 值执行 ++。
- **负对照（防误报）**：日志打印中读取 IdleInTransactionSessionTimeout 作为阈值是合法的，不是修改。
- **见证**：`src/gausskernel/process/threadpool/threadpool_sessctl.cpp:842 ThreadPoolSessControl::CheckIdleInTransactionSessionTimeout`
- **证据**：DTS-THREADPOOL-936ce37ba4
