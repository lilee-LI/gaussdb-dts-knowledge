---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_callback.cpp"
description: "绑定到 src/gausskernel/ddes/adapter/ss_dms_callback.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
file: "src/gausskernel/ddes/adapter/ss_dms_callback.cpp"
last_verified: "ed99bbde53"
content_sha256: "c7838b2155d6a6ebf0bd02624709b0382f8908dcfce0ed90a37dcfa5b41a6ee6"
---

# L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_callback.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-DMS-001] DMS 回调分配器绑定与 BufferTag 参数长度契约
- **文件**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **符号**：`CBDrcMemAlloc, CBDrcMemFree, CBDMSMemAlloc, CBDMSMemFree, DmsInitCallback, AllocSizeIsValid, palloc_huge, DMSDrcContext, CBGetBufInfo, DMS_RESID_SIZE, BufferTag`
- **约束**：CBDrcMemAlloc 必须按 AllocSizeIsValid(size) 分支到 MemoryContextAlloc 或 palloc_huge(DMSDrcContext, size)，且 DmsInitCallback 必须把 dms_malloc_prot/dms_free_prot 指向 CBDrcMemAlloc/CBDrcMemFree 而不是 CBDMSMemAlloc/CBDMSMemFree；CBGetBufInfo 的 memcpy_s 长度必须用 sizeof(BufferTag) 而非 DMS_RESID_SIZE。
- **研发检查**：检查该文件时确认 CBDrcMemAlloc 大小分支、DmsInitCallback 四个 malloc/free 回调配对以及 CBGetBufInfo 的拷贝长度。
- **负对照（防误报）**：drc_malloc_prot/drc_free_prot 复用 CBDrcMemAlloc/CBDrcMemFree 是设计如此，不要改成其它分配器。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:1294 CBDrcMemAlloc`
- **证据**：DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a, DTS-DMS_ONDEMAND-7f9df1f2e0
