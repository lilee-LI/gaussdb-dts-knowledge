---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/ddes/adapter/ss_transaction.cpp"
description: "绑定到 src/gausskernel/ddes/adapter/ss_transaction.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
file: "src/gausskernel/ddes/adapter/ss_transaction.cpp"
last_verified: "ed99bbde53"
content_sha256: "c5fdf3292530a25d1e8bbe2bd89bd220a3ed1c9ab98d3fff6c02ae44000766d2"
---

# L3 文件知识 · src/gausskernel/ddes/adapter/ss_transaction.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-DMS-003] 备机快照 localxmin 赋值、reform 期 2PC 预扫描与实时构建指针校验
- **文件**：`src/gausskernel/ddes/adapter/ss_transaction.cpp`
- **路径**：`src/gausskernel/ddes/adapter/ss_transaction.cpp`
- **符号**：`SSGetSnapshotDataFromMaster, dms_snapshot.localxmin, RecentGlobalXmin, RecentGlobalDataXmin, SSCanFetchLocalSnapshotTxnRelatedInfo, SSGetStandbyRealtimeBuildPtr, SSReformInfo.new_bitmap`
- **约束**：SSGetSnapshotDataFromMaster 必须依据 dms_snapshot.localxmin 设置 RecentGlobalXmin/RecentGlobalDataXmin（非 normal 时用 FirstNormalTransactionId），不能沿用旧的 u_sess 值；SSCanFetchLocalSnapshotTxnRelatedInfo 对 SS_IN_REFORM && role==STARTUP 返回 true；SSGetStandbyRealtimeBuildPtr 在索引 rtBuildCtrl[srcId] 前必须确认 srcId 位在 SSReformInfo.new_bitmap 中。
- **研发检查**：修改该文件时核对快照 xmin 来源、reform/startup 早退条件以及实时构建消息的 bitmap 成员校验。
- **负对照（防误报）**：SS_NORMAL_PRIMARY 以及 switchover 时按 snapshot_available 决定是既有正常逻辑，不要删除。
- **见证**：`src/gausskernel/ddes/adapter/ss_transaction.cpp:67 SSGetSnapshotDataFromMaster`
- **证据**：DTS-DMS_ONDEMAND-a50d8d4ec1, DTS-DMS_ONDEMAND-5c1506fe3e, DTS-DMS_ONDEMAND-07d7a0eb5b, DTS-DMS_ONDEMAND-4800db1bcc, DTS-DMS_ONDEMAND-8a0af607ab
