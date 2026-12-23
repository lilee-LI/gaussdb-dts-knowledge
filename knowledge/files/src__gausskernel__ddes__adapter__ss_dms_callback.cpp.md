---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_callback.cpp"
description: "绑定到 src/gausskernel/ddes/adapter/ss_dms_callback.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-23T01:37:03+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
domains:
  - "dms_ondemand"
file: "src/gausskernel/ddes/adapter/ss_dms_callback.cpp"
last_verified: "ed99bbde53"
content_sha256: "e0088327e9f9638506c0757f59ff2d89bd99168510ae573ebdc23913a05a0a7d"
---

# L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_callback.cpp

> 仅当精确触及该文件时按需挂载。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [FIL-DMS-001] ss_dms_callback.cpp 核心回调入口的分配器绑定、参数长度与状态门控红线
- **模式键**：`dms_reform_failover_lifecycle`
- **来源域**：`dms_ondemand`
- **文件**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **符号**：`DmsInitCallback, CBDrcMemAlloc, CBDrcMemFree, CBGetBufInfo, CBReformStartNotify, CBSwitchoverDemote, CBOndemandRedoPageForStandby`
- **改动触发点**：在 ss_dms_callback.cpp 中修改内存分配回调、BufferTag 拷贝、或新增/调整 DMS 回调处理逻辑时。
- **联动/约束**：ss_dms_callback.cpp 是 DMS 库回调用到 openGauss 内核的总入口，必须守住 3 条文件级红线：① DmsInitCallback 的 dms_malloc_prot/dms_free_prot 与 drc_malloc_prot/drc_free_prot 必须统一绑定到支持大内存 palloc_huge 分支的 CBDrcMemAlloc/CBDrcMemFree（严禁误绑无大内存支持的 CBDMSMemAlloc）；② 回调中涉及 BufferTag/resid 拷贝必须严格按 sizeof(BufferTag) 而非缓冲区最大宏 DMS_RESID_SIZE；③ 所有 reform/switchover/备机读回调入口必须先判 SS_IN_REFORM 与角色状态并遵守固定状态写入顺序。
- **自检清单**：改动 ss_dms_callback.cpp 时逐项核对四个 malloc/free 回调配对、memcpy_s 源/目标长度宏以及回调入口的 reform 状态早退。
- **豁免/边界（防误报）**：drc_malloc_prot/drc_free_prot 与 dms_malloc_prot/dms_free_prot 复用同一套 CBDrcMemAlloc/CBDrcMemFree 是设计如此，不可拆分回 CBDMSMemAlloc。
- **历史佐证（仅作示例）**：历史高频踩坑点：DMS 申请大内存启动失败、CBGetBufInfo 误用 DMS_RESID_SIZE 越界拷贝、CBSwitchoverDemote/CBReformStartNotify 顺序错乱导致 core。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:2707 DmsInitCallback`
- **证据**：DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a, DTS-DMS_ONDEMAND-7f9df1f2e0, DTS-DMS_ONDEMAND-4a73c44359, DTS-DMS_ONDEMAND-f8c51c94bd
