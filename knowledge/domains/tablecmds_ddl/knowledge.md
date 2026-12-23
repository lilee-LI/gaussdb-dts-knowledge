---
type: "DomainKnowledge"
title: "L2 责任田知识 · tablecmds_ddl"
description: "tablecmds_ddl 责任田知识（6 条约束，5 条测试配方，2 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-23T09:13:42+00:00"
schema_version: 5
tier: "L2_domain"
domain: "tablecmds_ddl"
last_verified: "ed99bbde5308942d4eb062e7a851bdb85dda902f"
content_sha256: "83219d99e8cf6174ea6edee738d986731fe499c9f2b9bc6f8356f5289bf922fa"
evidence_ids:
  - "DTS-TABLECMDS_DDL-084dc95144"
  - "DTS-TABLECMDS_DDL-0da2e04438"
  - "DTS-TABLECMDS_DDL-10d71a23e4"
  - "DTS-TABLECMDS_DDL-127eefd7cc"
  - "DTS-TABLECMDS_DDL-1408a19b79"
  - "DTS-TABLECMDS_DDL-19e3f4caba"
  - "DTS-TABLECMDS_DDL-1d06e514e5"
  - "DTS-TABLECMDS_DDL-2a7d236a84"
  - "DTS-TABLECMDS_DDL-2bc1b621c3"
  - "DTS-TABLECMDS_DDL-2fa1ec6adb"
  - "DTS-TABLECMDS_DDL-2fc65f0f11"
  - "DTS-TABLECMDS_DDL-30efa49896"
  - "DTS-TABLECMDS_DDL-315df77d06"
  - "DTS-TABLECMDS_DDL-36fa0a84fa"
  - "DTS-TABLECMDS_DDL-380abb0dea"
  - "DTS-TABLECMDS_DDL-3b19b4076c"
  - "DTS-TABLECMDS_DDL-4ebd232745"
  - "DTS-TABLECMDS_DDL-54a66623d6"
  - "DTS-TABLECMDS_DDL-623efdb73e"
  - "DTS-TABLECMDS_DDL-6391850ad2"
  - "DTS-TABLECMDS_DDL-661811eb6c"
  - "DTS-TABLECMDS_DDL-6e8f02f3cc"
  - "DTS-TABLECMDS_DDL-70be0dddf2"
  - "DTS-TABLECMDS_DDL-7436e1cbef"
  - "DTS-TABLECMDS_DDL-7914224bb1"
  - "DTS-TABLECMDS_DDL-7e8f72d08c"
  - "DTS-TABLECMDS_DDL-863ac3619e"
  - "DTS-TABLECMDS_DDL-8919fa77c6"
  - "DTS-TABLECMDS_DDL-8aa54693d5"
  - "DTS-TABLECMDS_DDL-8eeec8f530"
  - "DTS-TABLECMDS_DDL-97e9e6ae66"
  - "DTS-TABLECMDS_DDL-a943dd7151"
  - "DTS-TABLECMDS_DDL-b1db900d11"
  - "DTS-TABLECMDS_DDL-b372df81e4"
  - "DTS-TABLECMDS_DDL-c327145822"
  - "DTS-TABLECMDS_DDL-c33938eeb0"
  - "DTS-TABLECMDS_DDL-c7608820e1"
  - "DTS-TABLECMDS_DDL-cdc368587d"
  - "DTS-TABLECMDS_DDL-d0b229ec13"
  - "DTS-TABLECMDS_DDL-d36f56fc40"
  - "DTS-TABLECMDS_DDL-d683bcb5b4"
  - "DTS-TABLECMDS_DDL-d962c4bdb2"
  - "DTS-TABLECMDS_DDL-e0a4925a79"
  - "DTS-TABLECMDS_DDL-e3d4a7464e"
  - "DTS-TABLECMDS_DDL-ec4ebc1d2c"
  - "DTS-TABLECMDS_DDL-ecfc504975"
  - "DTS-TABLECMDS_DDL-f6e7cfe2e9"
  - "DTS-TABLECMDS_DDL-f719cef962"
synthesis_meta: {"batch_count": 3, "batch_size": 20, "duration_ms": 316858, "evidence_hashes": {"DTS-TABLECMDS_DDL-0da2e04438": "19632b25960b2dab04d675bd4dd3915b74a28b1024267ab9f3065e73bd8ca769", "DTS-TABLECMDS_DDL-8919fa77c6": "5b56e62336983ab5ca48f1a73c68be2e80356848e608093f97a25158050c0799"}, "latest_update": "reviewed_pattern", "model_usage": {"deepseek-v4.1-flash[1m]": {"cacheCreationInputTokens": 0, "cacheReadInputTokens": 384, "canonicalModel": "deepseek-v4.1-flash[1m]", "contextWindow": 1000000, "costBasis": "unknown", "costUSD": 0.33918700000000007, "inputTokens": 14214, "maxOutputTokens": 32000, "outputTokens": 10717, "provider": "firstParty", "thinkingTokens": 0, "webSearchRequests": 0}}, "rejected_non_learnable": 14, "source": "llm_runner_batched:default", "total_cost_usd": 1.841307, "total_evidence": 60, "truncated_count": 0, "usage": {"cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 0}, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 384, "fallback_credit": null, "inference_geo": "", "input_tokens": 14214, "iterations": [], "output_tokens": 10717, "output_tokens_details": {"thinking_tokens": 0}, "server_tool_use": {"web_fetch_requests": 0, "web_search_requests": 0}, "service_tier": "standard", "speed": "standard"}, "used_evidence": 46}
---

# L2 责任田知识 · tablecmds_ddl

> 精确落到该责任田模块时引用。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [DOM-TABL-001] 建表/改表存储形态×表空间×共享存储/升级态联动矩阵
- **模式键**：`storage_variant_ddl_matrix`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/gausskernel/storage/access/common/reloptions.cpp, src/common/backend/catalog/heap.cpp, src/common/backend/catalog/pg_partition.cpp`
- **符号**：`DefineRelation, AddDefaultOptionsIfNeed, CheckSegmentCompressOption, CheckSegmentStorageOption, CheckSegmentIsInLimitTablespace, atexecset_table_space_internal, copy_relation_data, heap_create, heap_create_with_catalog, ENABLE_DMS, SEGMENT_PAGE, IsInplaceUpgrade`
- **改动触发点**：新增或修改建表存储选项（orientation/storage_type/compression）、段页式开关、回收站、表空间/分区语法、共享存储(DMS)门控或就地升级/initdb 建表入口时触发。
- **联动/约束**：storage_type（行存/列存/USTORE/SEGMENT_PAGE）必须与 orientation、enable_segment、enable_recyclebin、压缩选项、有限表空间、relpersistence、兼容模式及升级态联合校验，不能孤立判断。heap_create、heap_create_with_catalog、DefineRelation 必须共享同一套“存储类型×relpersistence×兼容模式×升级态”判定，所有分区/子分区 tuple 继承相同 storage_type；DMS 对段页式/行存的强制校验需对就地升级显式豁免。建表要覆盖主表、普通分区及 interval 分区的显式表空间，ALTER SET TABLESPACE 在真正拷贝数据前按目标 RelFileNode 再校验一次；升级/initdb 下 relpersistence 可能被静默提升为 permanent，调用方不得继续假设 unlogged 语义。
- **自检清单**：PR 中列出新增存储选项的所有正交组合，确认 DefineRelation、AddDefaultOptionsIfNeed、CheckSegment*、heap_create* 与 copy_relation_data 均已覆盖，并补充段页式+回收站+有限表空间+压缩+分区以及 initdb/就地升级/DMS 开关的负例。
- **豁免/边界（防误报）**：仅涉及非段页式普通行存表且未改变表空间、压缩、回收站、relpersistence、DMS 门控或升级态时，不触发该矩阵。
- **历史佐证（仅作示例）**：历史改动集中在 DefineRelation 的存储类型/DMS 判定、CheckSegmentCompressOption 压缩拦截、atexecset_table_space_internal/copy_relation_data 有限表空间检查，以及 heap_create/heap_create_with_catalog 的升级态存储判定。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:2190 DefineRelation`
- **证据**：DTS-TABLECMDS_DDL-8eeec8f530, DTS-TABLECMDS_DDL-d36f56fc40, DTS-TABLECMDS_DDL-2bc1b621c3, DTS-TABLECMDS_DDL-19e3f4caba, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-1408a19b79, DTS-TABLECMDS_DDL-d0b229ec13

### [DOM-TABL-002] 列顺序/列定义变更的全目录、视图与重写联动清单
- **模式键**：`column_attnum_catalog_cascade`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/utils/adt/ruleutils.cpp, src/common/backend/parser/parse_relation.cpp, src/common/backend/utils/cache/lsyscache.cpp, src/gausskernel/runtime/executor/spi.cpp`
- **符号**：`ATExecAddColumn, AlterColumnToFirstAfter, UpdatePgStatisticFirstAfter, UpdatePgStatisticExtFirstAfter, UpdatePgIndexFirstAfter, UpdatePgPartitionFirstAfter, UpdatePgTriggerFirstAfter, UpdatePgRlspolicyFirstAfter, UpdateVarattnoAfterAddColumn, ATExecAlterColumnType, ATRewriteTableInternal, get_rte_attribute_name, get_attname, CheckPgRewriteWithDroppedColumn, SPI_restore_connection, SPI_restore_connection_on_exception`
- **改动触发点**：执行 ADD/DROP COLUMN、ALTER COLUMN TYPE、MODIFY ... FIRST/AFTER 等会移动 attnum 或重写表数据的 DDL，或 DDL 内调用 SPI/执行器且可能抛错时触发。
- **联动/约束**：attnum 平移不是只改 pg_attribute：必须同步 pg_statistic/pg_statistic_ext、pg_index 的 indkey/indpred、pg_partition、pg_trigger、pg_rlspolicy、pg_attrdef 以及 pg_rewrite 中存储的 varattno。删除列需保留 attisdropped 占位，并保证 ruleutils/parse_relation 反解析允许 dropped 列，否则依赖视图会 core。修改列类型还需保留未变更的列属性（如 attkvtype），避免误清。表重写必须按新列序完整重映射旧数据并处理默认值、NULL 与类型转换边界；内部 SPI/子事务抛错后，异常路径必须恢复 _curid 到已连接栈顶并重置 SPI 执行上下文。
- **自检清单**：凡触碰列顺序或列属性，逐一核对上述目录/规则引用是否有 attnum 重写与缓存失效，并用含内连接视图、统计信息、触发器和 RLS 的表验证 DROP/MODIFY FIRST；为 FIRST/AFTER 重写及含异常中断的 SPI 调用构造回滚用例，确认列序/数据正确且 SPI 连接计数与执行上下文可恢复。
- **豁免/边界（防误报）**：仅重命名列、只改默认值、不改变 attnum 顺序与类型，且不重写表数据/不启停 SPI 的轻量 DDL 不适用。
- **历史佐证（仅作示例）**：历史问题分别暴露了 UpdatePgStatistic*/UpdatePgIndexFirstAfter 等目录遗漏、ATExecAlterModifyColumn 误清 attkvtype、dropped 列导致视图反解析崩溃，以及 ATRewriteTableInternal/SPI 异常路径的上下文残留。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:523 ATExecAddColumn`
- **证据**：DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-7914224bb1, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-e3d4a7464e

### [DOM-TABL-003] 索引状态/定义变更的 pg_index、分区可用性与 relcache 联动
- **模式键**：`index_state_relcache_catalog`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/gausskernel/optimizer/commands/indexcmds.cpp, src/common/backend/catalog/index.cpp, src/common/backend/utils/cache/relcache.cpp, src/common/backend/utils/cache/partcache.cpp, src/common/backend/utils/cache/knl_globaltabdefcache.cpp`
- **符号**：`relation_mark_replica_identity, ATExecSetIndexVisibleState, DefineIndex, CheckRelAutoIncrementIndex, ATExecUnusableIndexPartition, ATExecUnusableAllIndexOnPartition, PartCheckPartitionedIndexAllUsable, RelationInitIndexAccessInfo, RelationReloadIndexInfo, CopyRelationData, rd_ind_partition_all_usable, equalIncludeIndex, listIntersectionIncludeIndex`
- **改动触发点**：修改索引可见性、replica identity、分区不可用状态、include 列/自增列判定或新增索引相关兼容分支时触发。
- **联动/约束**：任何索引状态写入都必须落到正确目录：pg_index 自身 Natts 的 values/nulls/replaces 不可复用 pg_class 数组。分区索引还要维护 pd_part->indisusable 与 relcache 的 rd_ind_partition_all_usable，并在 RelationInitIndexAccessInfo、RelationReloadIndexInfo 与 CopyRelationData 中保持一致。dolphin 兼容模式会改变自增列索引与 include 列比较语义（忽略 nulls_ordering），修改判定时需同步兼容矩阵。
- **自检清单**：修改索引状态或索引定义时，核对 pg_index 字段、分区索引元数据、relcache 缓存字段与 syscache 失效四点，并分别验证普通表、分区表和 dolphin 模式。
- **豁免/边界（防误报）**：仅查询索引或只改索引注释、不改变索引有效性/可见性/分区可用状态时，不触发该联动。
- **历史佐证（仅作示例）**：历史缺陷包括 relation_mark_replica_identity/ATExecSetIndexVisibleState 的数组维度误用、分区索引可用性缓存遗漏，以及 dolphin 下自增列/include 列判定差异。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:22541 relation_mark_replica_identity`
- **证据**：DTS-TABLECMDS_DDL-7e8f72d08c, DTS-TABLECMDS_DDL-4ebd232745, DTS-TABLECMDS_DDL-e0a4925a79, DTS-TABLECMDS_DDL-315df77d06, DTS-TABLECMDS_DDL-cdc368587d

### [DOM-TABL-004] 分区/索引 DDL 的目录元数据、缓存失效与反解析完整性联动
- **模式键**：`partition_index_ddl_catalog_cache_deparse_coupling`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/catalog/index.cpp, src/common/backend/catalog/heap.cpp, src/common/backend/catalog/pg_partition.cpp, src/common/backend/utils/adt/ruleutils.cpp, src/gausskernel/optimizer/plan/setrefs.cpp, src/gausskernel/optimizer/commands/indexcmds.cpp, src/gausskernel/runtime/executor/spi.cpp`
- **符号**：`ATExecCmd, CacheInvalidateRelcache, CacheInvalidateRelcacheByRelid, reindexPartition, reindexPartIndex, addNewPartitionTuplesForPartition, heapAddRangePartition, extract_query_dependencies, GetGlobalIndexTuplesForSubPartition, relationGetPartitionOidList, ExtractSubPartitionIdf, get_agg_expr, get_rule_separator, get_rule_groupingset, CheckPartitionExprKey, PartitionExprKeyInfo, IsTypeAcceptEmptyStr`
- **改动触发点**：新增或修改触发分区/索引 DDL（ADD/DROP PARTITION、REINDEX、索引可用性变更）的 AT_* 命令、目录辅助遍历函数、可反解析语法或 pg_get_tabledef/ruleutils 逻辑时触发。
- **联动/约束**：同一 DDL 必须同时完成三层联动：更新 pg_partition 各级分区/子分区 tuple 与 pg_class 索引状态；在 ATExecCmd 及索引重写路径显式注册目标关系的 relcache 失效；刷新依赖该关系的 PBE/计划缓存中的分区 OID 列表与查询依赖。分区与子分区键表达式元数据（是否表达式、是否函数、表达式串）要逐层写入所有 pg_partition tuple，反解析输出必须能由目录元数据无损重建；聚合 SEPARATOR 常量需正确区分 NULL、auto_explain 脱敏与普通值分支，不能直接解引用可能为空的 Const。relationGetPartitionOidList 对非分区或空子分区可返回 NULL，调用方须将空列表视为合法并保持计数为 0；继承字符串/列表须用 palloc 系内存（如 pstrdup）挂在当前语句/SPI 上下文，禁止 strdup 逃逸，异常路径配合 SPI 上下文重置回收。
- **自检清单**：PR 自检：以“命令→pg_partition/pg_class 字段→显式缓存失效点→PBE/计划依赖刷新→子分区循环是否覆盖→反解析往返”逐项确认；为每个 relationGetPartitionOidList/sublist 遍历补 NULL/空列表分支，核对所有新增分配均为 palloc 系列且异常可清理。
- **豁免/边界（防误报）**：不触碰分区/索引目录、relcache 失效、查询依赖或可反解析语法的普通 DDL（如表注释、无目录副作用的 GUC 设置、内部实现优化）不适用。
- **历史佐证（仅作示例）**：历史案例在 ATExecCmd 为分区 DDL 补充关系级缓存失效、在 reindexPartition/reindexPartIndex 补失效注册、在 heapAddRangePartition 传递分区键表达式信息，以及修复 get_agg_expr 空 separator 反解析和 GetGlobalIndexTuplesForSubPartition 列表判空。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:9500 ATExecCmd`
- **证据**：DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-d0b229ec13, DTS-TABLECMDS_DDL-084dc95144, DTS-TABLECMDS_DDL-e3d4a7464e, DTS-TABLECMDS_DDL-8aa54693d5

## 核心状态机与并发/锁序边界

### [DOM-TABL-005] DDL/系统目录重建的中断回滚、pending 标记与 SPI 异常清理
- **模式键**：`ddl_rollback_reindex_pending_spi_cleanup`
- **路径**：`src/common/backend/catalog/index.cpp, src/common/backend/catalog/indexing.cpp, src/common/backend/utils/cache/relcache.cpp, src/gausskernel/storage/access/transam/xact.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp, src/gausskernel/runtime/executor/spi.cpp`
- **符号**：`reindex_index, ReindexRelation, SetReindexProcessing, ResetReindexPending, ReindexIsProcessingIndex, ApplyUndoActions, TryExecuteUndoActions, ExecuteUndoActions, CatalogCloseIndexes, CatalogIndexInsert, ATRewriteTableInternal, SPI_restore_connection, SPI_restore_connection_on_exception`
- **改动触发点**：实现或修改 reindex/系统目录重建、DDL 错误路径、事务回滚/undo 清理逻辑，或在 DDL 内调用 SPI/执行器且可能抛错时触发。
- **联动/约束**：系统目录索引重建期间必须维护全局 reindex pending 状态与 relcache 索引信息建立顺序，异常路径要统一清标记并恢复目录索引。事务回滚时 undo action 执行需按持久化级别对 transaction slot 与 undo 记录做一致性核对，不能在 slot xid 不匹配时继续回放，避免残留索引项或 undo 指针错位。表重写异常路径必须把 SPI _curid 恢复到已连接栈顶并重置当前 SPI 执行上下文，否则 SPI 栈或匿名事务上下文会残留并持续累积内存。
- **自检清单**：为所有新增 PG_TRY/early return 补全 pending/index/SPI 状态清理，并在 reindex pg_class、子事务回滚、undo 回放、FIRST/AFTER 重写抛错后检查无残留标记、索引一致且 SPI 连接计数可恢复。
- **豁免/边界（防误报）**：普通用户表 DDL 若不重建系统目录索引、无显式 undo/reindex 状态、也不启停 SPI 或子事务，不适用该清理清单。
- **历史佐证（仅作示例）**：历史修复涉及 ReindexRelation 中 pg_class 索引 pending 列表与 ReindexIsProcessingIndex 断言、ApplyUndoActions/TryExecuteUndoActions 的 slot 与 undo 回放校验，以及 ATRewriteTableInternal/SPI 异常路径的上下文清理。
- **见证**：`src/common/backend/catalog/index.cpp:5368 reindex_index`
- **证据**：DTS-TABLECMDS_DDL-ecfc504975, DTS-TABLECMDS_DDL-863ac3619e, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-e3d4a7464e

### [DOM-50b23be649942e] 分区索引重建与交换需要分别核对锁对象和锁模式
- **模式键**：`discovered_476eec42f59dbbc2`
- **路径**：`src/common/backend/catalog/index.cpp`
- **符号**：`index_concurrently_part_swap, reindex_index`
- **改动触发点**：修改按分区重建索引的入口，或调整并发重建中新旧索引分区的交换过程。
- **联动/约束**：按分区重建时，父表和目标索引都要防止与并发删除发生冲突。并发重建的交换阶段还要同时保护新旧父索引及各自的索引分区，直到交换所需的目录操作受锁保护。
- **自检清单**：检查 reindex_index 中 indexPartId 有效时父表和目标索引均使用 ShareUpdateExclusiveLock。检查 index_concurrently_part_swap 在交换前对新旧父索引和新旧索引分区都取得 AccessExclusiveLock。改动锁模式时分别验证并发删除和写入。
- **豁免/边界（防误报）**：普通整索引重建、临时表并行截断有独立的锁分支。交换阶段的排他锁要求不适用于并发重建的所有阶段。
- **历史佐证（仅作示例）**：历史修复分别涉及分区重建与并发删除交错，以及新旧分区交换与 INSERT 交错。
- **见证**：`src/common/backend/catalog/index.cpp:2007 index_concurrently_part_swap`
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-8919fa77c6

## 高危自测/回归场景清单（Test / Self-Check）

### [TST-TABL-001] segment_page + enable_recyclebin + limited tablespace + compression + interval/range/list partition
- **通道 (`runtime_lane`)**：`资源池化/段页式主备或单机 DDL 建表与 ALTER TABLE SET TABLESPACE`
- **前置条件**：enable_segment=on 或显式 storage_type=segment，分别开启/关闭 enable_recyclebin，构造有限容量表空间及 interval 分区表空间。
- **边界构造**：astore 永久行存表、带 compresstype 的段页式表、默认表空间与各分区显式有限表空间、ALTER SET TABLESPACE 到有限/无限表空间。
- **判定预言机 (`oracle`)**：非法组合在元数据写入/数据拷贝前报错且无残留；允许组合创建成功，分区与主表 storage_type/表空间一致，无 core。
- **证据**：DTS-TABLECMDS_DDL-8eeec8f530, DTS-TABLECMDS_DDL-d36f56fc40, DTS-TABLECMDS_DDL-19e3f4caba, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-2bc1b621c3

### [TST-TABL-003] column FIRST/AFTER + dropped column + view join + statistics + trigger/RLS + rewrite error/SPI recovery
- **通道 (`runtime_lane`)**：`普通 DDL 与视图/规则解析路径（含 dolphin 兼容开关），以及正常与注入错误的重写/SPI 路径`
- **前置条件**：建含内连接视图、pg_statistic、触发器、RLS 策略和索引的表，先删除被引用列再新增/移动列；在 DDL 内部触发 SPI 调用并可注入触发器/转换失败或子事务回滚。
- **边界构造**：ADD/MODIFY COLUMN FIRST/AFTER（移到 FIRST 与 AFTER 末尾）、DROP COLUMN 后再查询视图、ALTER COLUMN TYPE、attisdropped 占位列、多级依赖视图、同类型与异类型重写、重写中途抛错后继续执行后续 DDL。
- **判定预言机 (`oracle`)**：视图查询不 core 且报错/重解析行为正确，pg_attribute 与各目录 attnum 同步，pg_statistic/pg_index/pg_trigger/pg_rlspolicy 无错位，attkvtype 不被误重置；重写后列序与数据正确，异常后 SPI 连接计数与执行上下文恢复且长时间循环执行内存不持续上涨。
- **证据**：DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-7914224bb1, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-e3d4a7464e

### [TST-TABL-004] index visible/replica identity/partition unusable/include/auto_increment + dolphin + relcache + partition reindex/PBE
- **通道 (`runtime_lane`)**：`分区表与普通表索引 DDL、relcache 重建/失效路径，含二级子分区与已绑定 PBE 查询`
- **前置条件**：准备分区索引（含部分分区 indisusable 与全局/本地子分区索引）、dolphin 下自增列表和带 include 列索引，并存在已绑定的 PBE 查询计划。
- **边界构造**：ALTER INDEX ... VISIBLE/INVISIBLE、REPLICA IDENTITY、分区索引 unusable 后查询、include 列与 nulls_ordering 差异、dolphin 自增列建非唯一索引、仅重索引单个子分区索引、unusable→usable 恢复、无子分区的分区表、重复绑定同一查询。
- **判定预言机 (`oracle`)**：pg_index 写入正确无越界，rd_ind_partition_all_usable 与分区 pd_part 状态一致，relcache 重载后索引选择正确，dolphin 语义分支符合预期；重索引/恢复后后续执行立即使用新分区索引，无旧分区 OID 列表残留，且不重复注册失效消息。
- **证据**：DTS-TABLECMDS_DDL-7e8f72d08c, DTS-TABLECMDS_DDL-4ebd232745, DTS-TABLECMDS_DDL-e0a4925a79, DTS-TABLECMDS_DDL-315df77d06, DTS-TABLECMDS_DDL-cdc368587d, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-084dc95144

### [TST-TABL-005] compat:B_format × runtime:view_catalog × storage:partition × agg:group_concat/auto_explain
- **通道 (`runtime_lane`)**：`B/非 B 兼容库，二级分区表 ADD PARTITION 后 pg_get_tabledef 反解析往返，以及 explain/auto_explain 开启`
- **前置条件**：创建以 year 等函数为分区键的 range/list 二级分区表（兼容模式为 B）；另准备含 group_concat 且 separator 为 NULL/省略的查询，分别开启/关闭 auto_explain。
- **边界构造**：主分区键/子分区键均为函数表达式；新增分区后立即反解析；空分区与多级子分区并存；separator 为 NULL 常量、空串、特殊字符；auto_explain 脱敏分支；视图依赖聚合表达式。
- **判定预言机 (`oracle`)**：ADD PARTITION 成功且 pg_get_tabledef 返回可重新执行的完整定义，不出现未知错误；反解析不崩溃，auto_explain 输出脱敏后的分隔符，视图定义可重新执行。
- **证据**：DTS-TABLECMDS_DDL-d0b229ec13, DTS-TABLECMDS_DDL-8aa54693d5

### [TST-f0524b57a49b35] 分区索引重建 × 并发删除或写入
- **通道 (`runtime_lane`)**：`双会话，带本地索引的分区表`
- **前置条件**：使用支持对应并发操作的版本。准备两份相同的单层分区表和可用的本地索引，记录已有数据。
- **边界构造**：第一组交错执行 REINDEX INDEX PARTITION 和 DROP INDEX CONCURRENTLY。第二组在 REINDEX CONCURRENTLY 交换索引分区前后向目标分区 INSERT 并提交。保留串行执行作为对照。
- **判定预言机 (`oracle`)**：两组均不得导致进程异常退出。允许符合锁语义的等待或报错。事务结束后目录中不得出现悬空索引引用。写入组确认执行计划实际使用目标索引，再比较索引扫描与顺序扫描的已提交行。
- **模式键**：`discovered_476eec42f59dbbc2`
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-8919fa77c6

## 反直觉禁忌 & 不可动设计（Why-Not / Exclusions）

- **[EXC-TABL-001] Why-Not：不得清除 dropped 列占位或让规则反解析拒绝 dropped 列**：删除列后 pg_attribute 仍保留 attisdropped 占位以维持后续 attnum 稳定，视图/规则可能仍引用旧 attnum；ruleutils/parse_relation 通过 allowDropped 读取占位名是避免依赖查询 core 的必要设计，重构时不能把 dropped 列当作无效元数据删除或一律拒绝。
  - **证据**：DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-97e9e6ae66
- **[EXC-TABL-002] Why-Not：pg_index 元组改写不得复用 pg_class 的 Natts/数组布局**：pg_index 与 pg_class 是不同宽度的系统目录，Datum/null/replaces 数组必须与目标目录 Natts 对齐；把 pg_class 布局复用到 pg_index 的索引状态更新（replica identity、visible）会造成栈写坏或断言，不能因字段相似而共用模板。
  - **证据**：DTS-TABLECMDS_DDL-7e8f72d08c, DTS-TABLECMDS_DDL-4ebd232745
