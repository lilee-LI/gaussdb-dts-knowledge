---
type: "FileKnowledge"
title: "L3 文件知识 · src/common/backend/catalog/index.cpp"
description: "绑定到 src/common/backend/catalog/index.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "tablecmds_ddl"
file: "src/common/backend/catalog/index.cpp"
last_verified: "ed99bbde53"
content_sha256: "efb7f5f844438b0faaf21db6049156fad78f84644a4fecfe9c8aa30fc2b7f527"
---

# L3 文件知识 · src/common/backend/catalog/index.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-TABL-004] 分区索引并发交换锁级别与 lastscan 统计字段
- **文件**：`src/common/backend/catalog/index.cpp`
- **路径**：`src/common/backend/catalog/index.cpp`
- **符号**：`index_concurrently_part_swap, index_concurrently_swap, reindex_index, AccessExclusiveLock, ShareUpdateExclusiveLock, PartIdGetParentId, PgStat_TableCounts, t_lastscan, lastscan, ReindexRelation`
- **约束**：分区索引并发交换 index_concurrently_part_swap 必须对 old/new 父索引及分区持 AccessExclusiveLock，而 reindex_index 处理单个分区索引时需用 ShareUpdateExclusiveLock；index_concurrently_swap/part_swap 复制统计时字段是 t_counts.t_lastscan 且要同时同步 pgstat 表项 lastscan，ReindexRelation 需在重建前保存 index_unique 以免释放后解引用。
- **研发检查**：修改分区索引并发重建、交换或统计复制时，确认锁强度与 lastscan/t_lastscan 字段对应，并检查 index tuple 生命周期。
- **负对照（防误报）**：普通整索引 concurrent reindex 继续使用其既有锁协议是预期，不应无差别提升为 AccessExclusiveLock。
- **见证**：`src/common/backend/catalog/index.cpp:2007 index_concurrently_part_swap`
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-8919fa77c6, DTS-TABLECMDS_DDL-6391850ad2, DTS-TABLECMDS_DDL-1d06e514e5
