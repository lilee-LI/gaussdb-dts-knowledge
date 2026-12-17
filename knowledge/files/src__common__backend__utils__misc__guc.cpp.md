---
type: "FileKnowledge"
title: "L3 文件知识 · src/common/backend/utils/misc/guc.cpp"
description: "绑定到 src/common/backend/utils/misc/guc.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
file: "src/common/backend/utils/misc/guc.cpp"
last_verified: "ed99bbde53"
content_sha256: "75c9782a893e17ed4ef814e2590017ece84fff28b4dd1be4a0fc12b2cb474788"
---

# L3 文件知识 · src/common/backend/utils/misc/guc.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-THRE-005] replace_config_value 长度校验与配置文件锁释放
- **文件**：`src/common/backend/utils/misc/guc.cpp`
- **路径**：`src/common/backend/utils/misc/guc.cpp`
- **符号**：`replace_config_value, AlterSystemSetConfigFile, ConfFileLock, release_file_lock, MAX_PARAM_LEN, WriteAlterSystemSetGucFile`
- **约束**：PGC_STRING 写入前须校验 strlen(name)+strlen(value)+6 < MAX_PARAM_LEN；校验失败 ereport(ERROR) 前必须 release_file_lock(filelock)，否则 ConfFileLock 永久不释放。
- **研发检查**：检查 replace_config_value 所有错误分支是否释放传入的文件锁，并保持 1024 长度边界的错误信息一致。
- **负对照（防误报）**：正常写出路径由 WriteAlterSystemSetGucFile 负责加解锁，不应在函数内重复释放。
- **见证**：`src/common/backend/utils/misc/guc.cpp:9165 replace_config_value`
- **证据**：DTS-THREADPOOL-1bc47d2d91, DTS-THREADPOOL-47c7468376, DTS-THREADPOOL-eada31bc13
