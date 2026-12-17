---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/process/postmaster/postmaster.cpp"
description: "绑定到 src/gausskernel/process/postmaster/postmaster.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
file: "src/gausskernel/process/postmaster/postmaster.cpp"
last_verified: "ed99bbde53"
content_sha256: "a9ca483127de75d5ea96c159ba287792cce8a5565cc46c9a34baf2478c229415"
---

# L3 文件知识 · src/gausskernel/process/postmaster/postmaster.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-DMS-005] SSCountAndPrintChildren 排除 CMA 进程与 startup 重启门控
- **文件**：`src/gausskernel/process/postmaster/postmaster.cpp`
- **路径**：`src/gausskernel/process/postmaster/postmaster.cpp`
- **符号**：`SSCountAndPrintChildren, CurCMAProcCount, cmAgentAllProcs, ServerLoop, realtime_build_in_reform, PostmasterStateMachine, PM_WAIT_REFORM, NODESTATE_PROMOTE_APPROVE`
- **约束**：SSCountAndPrintChildren 必须按 CurCMAProcCount 遍历 cmAgentAllProcs[i]->pid 并从计数中扣除 CMA 进程；ServerLoop 在 SSRecoveryInfo.realtime_build_in_reform 为真时不得拉起 STARTUP；PostmasterStateMachine 对双集群备集群 NODESTATE_PROMOTE_APPROVE 保持 PM_RUN。
- **研发检查**：修改 postmaster 子进程计数、startup 拉起或状态机时，检查 CMA 排除逻辑、realtime_build_in_reform 门控与双集群状态分支。
- **负对照（防误报）**：CMA 进程出现在 backend_list 中属于正常现象，忽略它们是有意设计，不是泄漏。
- **见证**：`src/gausskernel/process/postmaster/postmaster.cpp:11465 SSCountAndPrintChildren`
- **证据**：DTS-DMS_ONDEMAND-8e552868a4, DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-147691ea9c
