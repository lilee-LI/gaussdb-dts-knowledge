---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp"
description: "绑定到 src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "dms_ondemand"
file: "src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp"
last_verified: "ed99bbde53"
content_sha256: "80eedc4c78cea9e3aadcf53a73130450144318bdeb16317e34ba1ef2c21a4e75"
---

# L3 文件知识 · src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-DMS-002] 主备重启/按需回放终止页请求的判定条件与极性
- **文件**：`src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp`
- **符号**：`SSNeedTerminateRequestPageInReform, SSNeedTerminateRequestPageInPrimaryRestart, SSOndemandRequestPrimaryRedo, dms_drc_accessible, DmsCheckBufAccessible, in_ondemand_redo`
- **约束**：SSNeedTerminateRequestPageInReform 在 AmDmsProcess() && !dms_drc_accessible(DRC_RES_PAGE_TYPE) && t_thrd.dms_cxt.in_ondemand_redo 时返回 true；SSNeedTerminateRequestPageInPrimaryRestart 必须在 DmsCheckBufAccessible() 为真时返回 true（不是 !DmsCheckBufAccessible()）；SSOndemandRequestPrimaryRedo 在 SS_IN_REFORM 时返回 false。
- **研发检查**：审阅该文件时重点核对 DmsCheckBufAccessible() 的取反方向以及 !dms_drc_accessible 与 in_ondemand_redo 的联合条件。
- **负对照（防误报）**：非 SS_AM_BACKENDS_WORKERS、非 SS_STANDBY_IN_PRIMARY_RESTART 或非段页式物理关系时返回 false 是预期过滤。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp:1089 SSNeedTerminateRequestPageInReform`
- **证据**：DTS-DMS_ONDEMAND-0bc08be2ea, DTS-DMS_ONDEMAND-e4b4e9dc36, DTS-DMS_ONDEMAND-c36364b1ba
