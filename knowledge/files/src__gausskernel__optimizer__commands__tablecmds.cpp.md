---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp"
description: "绑定到 src/gausskernel/optimizer/commands/tablecmds.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-23T01:13:59+00:00"
schema_version: 1
tier: "L3_file"
domain: "tablecmds_ddl"
domains:
  - "tablecmds_ddl"
file: "src/gausskernel/optimizer/commands/tablecmds.cpp"
last_verified: "ed99bbde53"
content_sha256: "b55358d0483188b04abe8fac531c4d6ff52e1953902d6ccbf98a31a512ecda4a"
---

# L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp

> 仅当精确触及该文件时按需挂载。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [FIL-TABL-001] tablecmds.cpp 巨型文件修改系统表元组与列属性的双重红线
- **模式键**：`catalog_metadata_and_cache_sync`
- **来源域**：`tablecmds_ddl`
- **文件**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`heap_modify_tuple, Natts_pg_index, Natts_pg_class, ATExecAlterModifyColumn, ATExecAddColumn, DefineRelation`
- **改动触发点**：在 tablecmds.cpp 中复制粘贴既有模板来修改 pg_index / pg_attribute / pg_class 元组或新增列选项处理时。
- **联动/约束**：tablecmds.cpp 内大量函数通过复制粘贴 heap_modify_tuple 模板编写，极易埋雷：① values/nulls/replaces 数组长度宏必须与目标系统表严格一致（操作 pg_index 严禁误用 Natts_pg_class，否则静默越界写栈）；② MODIFY/ALTER 列路径写回 pg_attribute 时必须保留未涉及的既有列属性（如 attkvtype 等），并同步检查权限、压缩选项与资源池化升级旁路。
- **自检清单**：在 tablecmds.cpp 每次出现 heap_modify_tuple 时，逐一核对目标 Relation 的系统表名与 Natts_pg_* 宏是否匹配，并确认未修改字段的 replaces[i] 为 false。
- **豁免/边界（防误报）**：操作 pg_class 或 pg_partition 时使用对应 Natts_pg_class / Natts_pg_partition 属于正确写法。
- **历史佐证（仅作示例）**：历史高频踩坑点：pg_index 更新误用 Natts_pg_class 导致栈越界、ATExecAlterModifyColumn 覆盖 attkvtype、DefineRelation/transformTableCompressedOptions 压缩与升级旁路遗漏。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:2135 heap_modify_tuple`
- **证据**：DTS-TABLECMDS_DDL-1408a19b79, DTS-TABLECMDS_DDL-59169edc02, DTS-TABLECMDS_DDL-97e9e6ae66
