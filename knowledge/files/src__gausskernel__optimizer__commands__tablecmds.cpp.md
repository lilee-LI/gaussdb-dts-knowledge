---
type: "FileKnowledge"
title: "L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp"
description: "绑定到 src/gausskernel/optimizer/commands/tablecmds.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-23T08:07:30+00:00"
schema_version: 1
tier: "L3_file"
domain: "tablecmds_ddl"
domains:
  - "tablecmds_ddl"
file: "src/gausskernel/optimizer/commands/tablecmds.cpp"
last_verified: "ed99bbde53"
content_sha256: "648c75c21490df22fec6a043e4b19729ed68c3b91c1d976e8991c30d9d913f4b"
---

# L3 文件知识 · src/gausskernel/optimizer/commands/tablecmds.cpp

> 仅当精确触及该文件时按需挂载。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [FIL-TABL-001] tablecmds.cpp 文件级清单：每条 ALTER 路径过五维正交矩阵与多阶段校验点
- **模式键**：`tablecmds_ddl_orthogonal_matrix_stage_guard`
- **来源域**：`tablecmds_ddl`
- **文件**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/catalog/heap.cpp, src/common/backend/catalog/index.cpp, src/common/backend/utils/adt/ruleutils.cpp, src/gausskernel/storage/access/common/reloptions.cpp`
- **符号**：`DefineRelation, ATExecCmd, ATPrepAddColumn, ATExecAddColumn, ATExecAddIndex, ATExecChangeOwner, ATExecIMCSTORED, ATExecUNIMCSTORED, ATExecModifyPartitionIMCSTORED, ATExecModifyPartitionUNIMCSTORED, tryReusePartedIndex, checkSplitPointForSplit, CStoreSupportConstraint, ExecuteTruncateGuts, RemoveRelations, RangeVarCallbackForAlterRelation, CheckClassFormPermission, ATRewriteTableInternal, AlteredTableInfo, atexecset_table_space_internal, copy_relation_data, SendImcstoredRequest`
- **改动触发点**：在 tablecmds.cpp 中新增或修改任一 ATExec*/ATPrep* 分支、ALTER TABLE 子命令、TRUNCATE/DROP 处理路径、对象回调、DefineRelation 通用逻辑或需要向备节点/并行 DDL 传播时触发。
- **联动/约束**：tablecmds.cpp 是 DDL 的总汇聚点，单个 ATExec 分支往往同时牵动多套正交维度：表形态（普通/分区/子分区）、存储形态（行存/ustore/列存/段页式）、对象种类（表/索引/视图/序列/mlObject）、兼容模式与 namespace 权限、主备/HTAP 运行态。任何分支都必须显式回答这五个维度是否适用，并检查是否联动外部文件（列存约束白名单、reloptions 解析、heap/index 的建索引与存储判定、pg_object 有效性、IMCS 状态机）。DDL 分散在 DefineRelation、ATPrep*、ATExec* 与 copy_relation_data 多阶段，同一约束可能因 storage_type 动态推导、ALTER 改表空间或并行/主备执行而绕过前置校验；新增约束需在元数据落盘前和实际操作（拷贝/发送）前各设检查点，并在 ATExecCmd 统一前置/后置逻辑中声明目录副作用、显式缓存失效目标与是否进入 ATRewriteTableInternal，同时同步主备/并行传播命令。不能因为改动只在一个函数内就假定隔离。
- **自检清单**：PR 自检：在改动处附一张五维表（形态/存储/对象/权限/Failover）标明适用性与处理代码位置，并画出该 DDL 的 prep→exec→post/copy/传播全链路；按“命令类型→目录表→relcache/计划失效→是否重写→异常清理”补全所有新增分支，再与 heap/index/ruleutils 侧改动交叉核对。任一维度标为适用但未改动时说明理由。
- **豁免/边界（防误报）**：提交仅修改 tablecmds.cpp 之外的判定函数且未被该文件调用，或仅改纯注释、日志及与 DDL 元数据/存储操作无关的局部工具函数时不适用本清单，但仍需确认其是否被现有 AT_* 路径复用。
- **历史佐证（仅作示例）**：历史修复在 ATExecAddColumn、ATExecAddIndex、tryReusePartedIndex、ATExecIMCSTORED、checkSplitPointForSplit、RemoveRelations 等多处分别暴露了分区/存储/权限/运行态维度的漏改；段页式有限表空间校验在 DefineRelation 与 atexecset_table_space_internal/copy_relation_data 之间迁移，ATExecIMCSTORED/ATExecModifyPartitionIMCSTORED 需同步主备发送参数。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:2190 DefineRelation`
- **证据**：DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-7436e1cbef, DTS-TABLECMDS_DDL-30efa49896, DTS-TABLECMDS_DDL-b1db900d11, DTS-TABLECMDS_DDL-a943dd7151, DTS-TABLECMDS_DDL-c33938eeb0, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-54a66623d6, DTS-TABLECMDS_DDL-8eeec8f530, DTS-TABLECMDS_DDL-d36f56fc40, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-1408a19b79, DTS-TABLECMDS_DDL-d0b229ec13
