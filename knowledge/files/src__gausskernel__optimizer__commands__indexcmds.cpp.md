---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/optimizer/commands/indexcmds.cpp"
description: "绑定到 src/gausskernel/optimizer/commands/indexcmds.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "tablecmds_ddl"
file: "src/gausskernel/optimizer/commands/indexcmds.cpp"
last_verified: "ed99bbde53"
content_sha256: "c64a6dc249ec8949be900a9c2c06ce87841271594e73b4140a80d98fe5b6b6d8"
---

# L3 文件知识 · src/gausskernel/optimizer/commands/indexcmds.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-TABL-003] DefineIndex 早退上下文与访问方法/INCLUDE 检查
- **文件**：`src/gausskernel/optimizer/commands/indexcmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/indexcmds.cpp`
- **符号**：`DefineIndex, SetUserIdAndSecContext, missing_ok, idxname, get_relname_relid, RelationIsPartitioned, bm25, equalIncludeIndex, listIntersectionIncludeIndex, list_intersection, ExtractSubPartitionIdf`
- **约束**：DefineIndex 的早退路径（missing_ok 且索引已存在，或 missing_ok 但 stmt->idxname 为空）必须判空 idxname 并恢复 SetUserIdAndSecContext；bm25 不支持检查必须是 == 0（分区表和 ustore 均报错），dolphin 下 include 列交集比较需忽略 nulls_ordering；ExtractSubPartitionIdf 继承 tablespace 必须用 pstrdup 而非 strdup。
- **研发检查**：审查 DefineIndex 所有 return/报错分支的权限上下文恢复、bm25/分区/ustore 布尔极性及 include 列比较路径，并检查分区索引表空间字符串分配方式。
- **负对照（防误报）**：非 dolphin 模式用 list_intersection 比较 include 列（含 nulls_ordering）是原有正确语义；非 bm25 分区表允许建索引不是漏拦。
- **见证**：`src/gausskernel/optimizer/commands/indexcmds.cpp:709 DefineIndex`
- **证据**：DTS-TABLECMDS_DDL-90258b5e0b, DTS-TABLECMDS_DDL-89c035b7bb, DTS-TABLECMDS_DDL-2fc65f0f11, DTS-TABLECMDS_DDL-661811eb6c, DTS-TABLECMDS_DDL-315df77d06, DTS-TABLECMDS_DDL-e3d4a7464e
