---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp"
description: "绑定到 src/gausskernel/optimizer/commands/tablecmds.cpp 的局部约束（3 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L3_file"
domain: "tablecmds_ddl"
file: "src/gausskernel/optimizer/commands/tablecmds.cpp"
last_verified: "ed99bbde53"
content_sha256: "18dc4f3773ae24bebe272357a6e1e56f3093d3b9a5dc9f937fdc489757f37093"
---

# L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp

> 仅当精确触及该文件时按需挂载。

## 核心约束（Dev / Review）

### [FIL-TABL-001] pg_index 元组修改数组必须按 Natts_pg_index 声明
- **文件**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`relation_mark_replica_identity, ATExecSetIndexVisibleState, Natts_pg_index, Natts_pg_class, heap_modify_tuple`
- **约束**：更新 pg_index 元组时，values/nulls/replaces 数组必须按 Natts_pg_index 声明；relation_mark_replica_identity 与 ATExecSetIndexVisibleState 若误用 Natts_pg_class 会越界写栈并损坏元组。
- **研发检查**：任何 heap_modify_tuple 操作 pg_index 的数组声明必须检查 Natts_pg_index，不要复制 pg_class 模板。
- **负对照（防误报）**：更新 pg_class 或 pg_partition 元组时使用各自 Natts_pg_* 长度是正确写法，不应统一改成 Natts_pg_index。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:22541 relation_mark_replica_identity`
- **证据**：DTS-TABLECMDS_DDL-7e8f72d08c, DTS-TABLECMDS_DDL-4ebd232745

### [FIL-TABL-002] HTAP populate 单主校验与升主放行
- **文件**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`ATExecIMCSTORED, ATExecUNIMCSTORED, ATExecModifyPartitionIMCSTORED, ATExecModifyPartitionUNIMCSTORED, AbortIfSinglePrimary, IMCU_CACHE, m_is_promote, ResetInstance, RelHasImcs`
- **约束**：HTAP populate/unpopulate 在主节点执行前必须调用 AbortIfSinglePrimary（无同步备节点直接报错），且备升主后 IMCU_CACHE->m_is_promote 为 true 时即使 RelHasImcs 为假也允许 UNIMCSTORED；ResetInstance(true) 负责置位该标志。
- **研发检查**：修改 IMCSTORED/UNIMCSTORED 分支时核对单主校验和 promote 标志放行，避免升主过程中误报 rel not populated。
- **负对照（防误报）**：正常未 promote 且未 populate 的表执行 UNIMCSTORED 仍应报错，这是特性语义而非冗余校验。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:22902 ATExecIMCSTORED`
- **证据**：DTS-TABLECMDS_DDL-b1db900d11, DTS-TABLECMDS_DDL-30efa49896

### [FIL-TABL-005] ATExecAlterModifyColumn 必须保留既有 attkvtype
- **文件**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`ATExecAlterModifyColumn, AlterTableAlterColumnType, attkvtype`
- **约束**：ATExecAlterModifyColumn 修改列类型时必须保留 pg_attribute.attkvtype 的既有值，不得用 AlterTableAlterColumnType 的 def->kvtype 覆盖；否则 kvtype 丢失或错乱会触发后续核心转储。
- **研发检查**：审查列类型修改路径对 pg_attribute 字段的逐项赋值，确认 modify 时不会回写 kvtype。
- **负对照（防误报）**：新增列或显式定义列存储 kvtype 时设置 kvtype 是正常路径，不适用该保留规则。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:35129 ATExecAlterModifyColumn`
- **证据**：DTS-TABLECMDS_DDL-7914224bb1
