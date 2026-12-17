---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp"
description: "绑定到 src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
file: "src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp"
last_verified: "ed99bbde53"
content_sha256: "663daa1f76dfc7406b7996a329819ab36b3a22e197fa8e62e6e7d27ec5e1f248"
---

# L3 文件知识 · src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-DMS-004] 按需回放共享内存槽位显式初始化与全局空闲槽归还
- **文件**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp`
- **路径**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp`
- **符号**：`OndemandXLogMemCtlInit, OndemandXLogParseBufferDestory, ParseBufferDesc, OndemandGlobalXLogMemReleaseIfNeed, RedoMemManager, firstreleaseslot, AtomicCompareExchangeBuffer`
- **约束**：OndemandXLogMemCtlInit 必须逐个把槽位内 ParseBufferDesc->state 清零，因为 ondemandXLogMem 共享内存不保证初始为 0；OndemandXLogParseBufferDestory 不得对 OndemandRecoveryShmemSize() 整体 memset；OndemandGlobalXLogMemReleaseIfNeed 由 HashMapManagerMain 调用并通过 CAS 原子归还到全局 firstreleaseslot。
- **研发检查**：改动按需回放共享内存初始化/销毁时，检查每槽描述符初始化、移除大块 memset 及空闲链表原子交接。
- **负对照（防误报）**：初始化时 memctl->firstfreeslot=InvalidBuffer、通过 memslot[i-1].freeNext 建链是既有设计。
- **见证**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp:84 OndemandXLogMemCtlInit`
- **证据**：DTS-DMS_ONDEMAND-550d1dfeb2, DTS-DMS_ONDEMAND-184c1cb677
