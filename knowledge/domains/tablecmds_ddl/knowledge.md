---
type: "DomainKnowledge"
title: "L2 责任田知识 · tablecmds_ddl"
description: "tablecmds_ddl 责任田知识（6 条约束，5 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L2_domain"
domain: "tablecmds_ddl"
last_verified: "ed99bbde53"
content_sha256: "92604948ba783b5a8da95e0c73a3f4742416ff7c1c2130fd43f84de4d404dbf7"
evidence_ids:
  - "DTS-TABLECMDS_DDL-380abb0dea"
  - "DTS-TABLECMDS_DDL-e157dbecca"
  - "DTS-TABLECMDS_DDL-2fa1ec6adb"
  - "DTS-TABLECMDS_DDL-6391850ad2"
  - "DTS-TABLECMDS_DDL-ec4ebc1d2c"
  - "DTS-TABLECMDS_DDL-f719cef962"
  - "DTS-TABLECMDS_DDL-c33938eeb0"
  - "DTS-TABLECMDS_DDL-2a7d236a84"
  - "DTS-TABLECMDS_DDL-f6e7cfe2e9"
  - "DTS-TABLECMDS_DDL-8dbc33b7aa"
  - "DTS-TABLECMDS_DDL-6e8f02f3cc"
  - "DTS-TABLECMDS_DDL-1d06e514e5"
  - "DTS-TABLECMDS_DDL-2fc65f0f11"
  - "DTS-TABLECMDS_DDL-661811eb6c"
  - "DTS-TABLECMDS_DDL-0da2e04438"
  - "DTS-TABLECMDS_DDL-7436e1cbef"
  - "DTS-TABLECMDS_DDL-70be0dddf2"
  - "DTS-TABLECMDS_DDL-623efdb73e"
  - "DTS-TABLECMDS_DDL-8299f58521"
  - "DTS-TABLECMDS_DDL-30efa49896"
  - "DTS-TABLECMDS_DDL-b1db900d11"
  - "DTS-TABLECMDS_DDL-127eefd7cc"
  - "DTS-TABLECMDS_DDL-c327145822"
  - "DTS-TABLECMDS_DDL-90258b5e0b"
  - "DTS-TABLECMDS_DDL-a943dd7151"
  - "DTS-TABLECMDS_DDL-54a66623d6"
  - "DTS-TABLECMDS_DDL-ed85fbe832"
  - "DTS-TABLECMDS_DDL-7e8f72d08c"
  - "DTS-TABLECMDS_DDL-4ebd232745"
  - "DTS-TABLECMDS_DDL-e0a4925a79"
  - "DTS-TABLECMDS_DDL-8eeec8f530"
  - "DTS-TABLECMDS_DDL-b372df81e4"
  - "DTS-TABLECMDS_DDL-8919fa77c6"
  - "DTS-TABLECMDS_DDL-315df77d06"
  - "DTS-TABLECMDS_DDL-2bc1b621c3"
  - "DTS-TABLECMDS_DDL-d36f56fc40"
  - "DTS-TABLECMDS_DDL-ecfc504975"
  - "DTS-TABLECMDS_DDL-7914224bb1"
  - "DTS-TABLECMDS_DDL-19e3f4caba"
  - "DTS-TABLECMDS_DDL-863ac3619e"
  - "DTS-TABLECMDS_DDL-d962c4bdb2"
  - "DTS-TABLECMDS_DDL-3b19b4076c"
  - "DTS-TABLECMDS_DDL-d683bcb5b4"
  - "DTS-TABLECMDS_DDL-c7608820e1"
  - "DTS-TABLECMDS_DDL-97e9e6ae66"
  - "DTS-TABLECMDS_DDL-36fa0a84fa"
  - "DTS-TABLECMDS_DDL-cdc368587d"
  - "DTS-TABLECMDS_DDL-10d71a23e4"
  - "DTS-TABLECMDS_DDL-c945aff921"
  - "DTS-TABLECMDS_DDL-8aa54693d5"
  - "DTS-TABLECMDS_DDL-89c035b7bb"
  - "DTS-TABLECMDS_DDL-cb23dfabb4"
  - "DTS-TABLECMDS_DDL-084dc95144"
  - "DTS-TABLECMDS_DDL-1ce8473ffc"
  - "DTS-TABLECMDS_DDL-59169edc02"
  - "DTS-TABLECMDS_DDL-e3d4a7464e"
  - "DTS-TABLECMDS_DDL-eef59c0735"
  - "DTS-TABLECMDS_DDL-1408a19b79"
  - "DTS-TABLECMDS_DDL-80eb8cd77c"
  - "DTS-TABLECMDS_DDL-d0b229ec13"
synthesis_meta: {"duration_ms": 149789, "model_usage": {"deepseek-v4.1-flash[1m]": {"cacheCreationInputTokens": 0, "cacheReadInputTokens": 0, "canonicalModel": "deepseek-v4.1-flash[1m]", "contextWindow": 1000000, "costBasis": "unknown", "costUSD": 0.995905, "inputTokens": 60346, "maxOutputTokens": 32000, "outputTokens": 27767, "provider": "firstParty", "thinkingTokens": 0, "webSearchRequests": 0}}, "source": "claude_cli", "total_cost_usd": 0.995905, "usage": {"cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 0}, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "fallback_credit": null, "inference_geo": "", "input_tokens": 60346, "iterations": [], "output_tokens": 27767, "output_tokens_details": {"thinking_tokens": 0}, "server_tool_use": {"web_fetch_requests": 0, "web_search_requests": 0}, "service_tier": "standard", "speed": "standard"}}
---

# L2 责任田知识 · tablecmds_ddl

> 精确落到该责任田模块时引用。

## 核心约束（Dev / Review）

### [DOM-TABL-001] 二级分区表索引重建必须选择子分区 OID 列表
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/catalog/index.cpp`
- **符号**：`ATExecAddIndex, tryReusePartedIndex, RelationIsSubPartitioned, relationGetPartitionOidList, RelationGetSubPartitionOidList, GetGlobalIndexTuplesForSubPartition, list_free_ext, releasePartitionOidList`
- **约束**：对二级分区表枚举分区做本地索引重建/复用索引时，ATExecAddIndex 与 tryReusePartedIndex 必须先按 RelationIsSubPartitioned(rel) 选择 RelationGetSubPartitionOidList，否则会把一级分区 OID 当作叶子分区；所有使用 relationGetPartitionOidList 返回值的调用方还必须判空并用 list_free_ext 释放。
- **研发检查**：检查新增或修改的 relationGetPartitionOidList 调用点是否同时具备二级分区分支、空列表判空和匹配的 list_free_ext 释放。
- **负对照（防误报）**：仅一级分区表继续使用 relationGetPartitionOidList 是正确的；releasePartitionOidList 适用于分区缓存返回的列表而非这里新分配的 OID 列表。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:9612 ATExecAddIndex`
- **证据**：DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-084dc95144

### [DOM-TABL-002] FIRST/AFTER 重排 attnum 必须全目录同步
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`AlterColumnToFirstAfter, UpdateVarattnoAfterAddColumn, UpdatePgStatisticFirstAfter, UpdatePgStatisticExtFirstAfter, UpdatePgIndexFirstAfter, UpdatePgTriggerFirstAfter, UpdatePgDescriptionFirstAfter, UpdatePgRlspolicyFirstAfter, NewColumnValue, ATExecAlterColumnType, ATExecAddColumn`
- **约束**：ALTER TABLE ADD/MODIFY COLUMN ... FIRST|AFTER 会整体重排 pg_attribute 的 attnum，必须同步更新所有持有 attnum 的目录与内部节点（pg_index、pg_trigger、pg_description、pg_rlspolicy、pg_statistic、pg_statistic_ext 以及 NewColumnValue 中待更新 attnum），并利用 is_updated 避免重复处理。漏更会导致查询或优化器 core。
- **研发检查**：新增支持 FIRST/AFTER 的元数据或 catalog 字段时，确认其是否加入 attnum 偏移更新列表及 NewColumnValue.is_updated 去重。
- **负对照（防误报）**：普通 ADD COLUMN 不改变既有列 attnum 时不应触发这些全表 catalog 扫描更新。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:511 AlterColumnToFirstAfter`
- **证据**：DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-8aa54693d5

### [DOM-TABL-003] 分区索引可用性 relcache 缓存与失效联动
- **路径**：`src/common/backend/utils/cache/relcache.cpp, src/common/backend/utils/cache/partcache.cpp, src/common/backend/utils/cache/knl_globaltabdefcache.cpp, src/common/backend/catalog/index.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`rd_ind_partition_all_usable, PartCheckPartitionedIndexAllUsable, RelationInitIndexAccessInfo, RelationReloadIndexInfo, CopyRelationData, ATExecUnusableIndexPartition, ATExecUnusableAllIndexOnPartition, CacheInvalidateRelcacheByRelid, CacheInvalidateRelcache, reindex_index, reindexPartIndex, ATExecCmd, PARTITION_DDL_CMD, sqlcmd_partition_index_ddl_cmd`
- **约束**：分区索引可用性缓存在 rd_ind_partition_all_usable，初始化、重载和复制 relcache 时必须通过 PartCheckPartitionedIndexAllUsable 重算（段页式返回 false）；ATExecUnusable*、reindex_index/reindexPartIndex 等修改可用性或分区索引的路径必须主动发送 CacheInvalidateRelcache(ByRelid) 失效消息，否则优化器或 PBE 会读到过期 usable 标记。
- **研发检查**：修改分区索引 unusable 状态、reindex、ATExecCmd 分区索引 DDL 或 relcache 复制逻辑时，确认缓存字段重算与失效消息同时覆盖。
- **负对照（防误报）**：非分区索引将 rd_ind_partition_all_usable 置 true 是 trivial 正常路径；段页式分区索引返回 false 是刻意降级，不应视为缓存缺陷。
- **见证**：`src/common/backend/utils/cache/relcache.cpp:3026 rd_ind_partition_all_usable`
- **证据**：DTS-TABLECMDS_DDL-cdc368587d, DTS-TABLECMDS_DDL-10d71a23e4

### [DOM-TABL-004] 表达式索引不可变性与索引表达式求值链契约
- **路径**：`src/gausskernel/optimizer/commands/indexcmds.cpp, src/gausskernel/optimizer/plan/planner.cpp, src/common/backend/catalog/index.cpp, src/common/backend/utils/cache/relcache.cpp, src/common/backend/parser/parse_expr.cpp, src/gausskernel/runtime/executor/execExpr.cpp, src/gausskernel/runtime/executor/execQual.cpp`
- **符号**：`CheckMutability, expression_planner, FormIndexDatum, ComputeIndexAttrs, ExecPrepareExprList, ExecPrepareCheck, ExecInitExprListByFlatten, eval_index_const_expressions, RelationGetIndexExpressions, AddDefaultExprNode, get_user_from_index_expressions`
- **约束**：CheckMutability(Expr*, bool isExprIndex) 与 expression_planner(Expr*, bool isExprIndex) 的 isExprIndex 必须沿索引表达式准备链一致传递（ComputeIndexAttrs、FormIndexDatum 均传 true），FormIndexDatum 执行前还要再次拒绝可变函数；同时 b 兼容初始化下 RelationGetIndexExpressions 需走 eval_index_const_expressions，AddDefaultExprNode 需重置 change_user=false，避免错误记录表达式索引函数属主。
- **研发检查**：检查新增或修改的 expression_planner、ExecPrepareExprList、CheckMutability 调用点，确认索引表达式路径传 true 且 FormIndexDatum 保留不可变校验和用户追踪上下文初始化。
- **负对照（防误报）**：普通 CHECK、默认值等非索引表达式调用 CheckMutability 或 expression_planner 时不启用 isExprIndex 是预期语义，不是遗漏索引校验。
- **见证**：`src/gausskernel/optimizer/commands/indexcmds.cpp:2311 CheckMutability`
- **证据**：DTS-TABLECMDS_DDL-f719cef962, DTS-TABLECMDS_DDL-f6e7cfe2e9

### [DOM-TABL-005] 段页式行存表空间/压缩/回收站互斥约束
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/gausskernel/storage/access/common/reloptions.cpp`
- **符号**：`DefineRelation, CheckSegmentIsInLimitTablespace, CheckSegmentCompressOption, ValidateSegmentOption, atexecset_table_space_internal, copy_relation_data, TableSpaceUsageManager::IsExceedMaxsize, SEGMENT_PAGE, enable_recyclebin, COMPRESS_TYPE_NONE`
- **约束**：SEGMENT_PAGE 行存表的约束必须在创建、分区定义和搬移入口统一拦截：DefineRelation 对分区与 intervalTablespaces 逐项 CheckSegmentIsInLimitTablespace、CheckSegmentCompressOption 拒绝非 COMPRESS_TYPE_NONE、enable_recyclebin=on 禁止创建；ALTER TABLE SET TABLESPACE 的有限表空间检查需在 copy_relation_data 中以 IsExceedMaxsize 和 l_isLimit 判定。
- **研发检查**：新增段页式支持路径或表空间、压缩、回收站组合时，确认创建、分区、搬移三处校验都覆盖且错误发生在数据复制前。
- **负对照（防误报）**：非段页式普通行存/列存或非 limited 表空间不受这些限制；段页式与 enable_recyclebin 互斥属于特性约束而非误报。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:2190 DefineRelation`
- **证据**：DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-19e3f4caba, DTS-TABLECMDS_DDL-8eeec8f530

### [DOM-TABL-006] 视图 dropped 列与依赖重建校验契约
- **路径**：`src/common/backend/parser/parse_relation.cpp, src/common/backend/utils/adt/ruleutils.cpp, src/common/backend/utils/cache/lsyscache.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`ValidateDependView, CheckPgRewriteWithDroppedColumn, ReplaceViewQueryFirstAfter, CommandCounterIncrement, get_rte_attribute_name, get_attname, get_relid_attribute_name, get_variable, CheckFuncExpr, UpdatePgrewriteForView, ATExecAddColumn, GetPgObjectValid`
- **约束**：视图定义在列被 DROP 或依赖函数重建后必须通过 ValidateDependView/CheckPgRewriteWithDroppedColumn 校验，并在 ReplaceViewQueryFirstAfter 后执行 CommandCounterIncrement；反解视图时 get_variable 需显式允许 dropped 属性（get_rte_attribute_name(..., true)/get_attname(..., allowDropped)），ATExecAddColumn 的 pg_object 校验需传 get_rel_relkind 而非固定 OBJECT_TYPE_VIEW。
- **研发检查**：修改列删除、视图反解、依赖函数重建或 ATExecAddColumn 视图校验路径时，确认 allowDropped 传播、CommandCounterIncrement 及真实 relkind 传入。
- **负对照（防误报）**：正常未删除列的视图反解不应任意访问 dropped 属性；只有内部反解/校验路径显式传 allowDropped 才是预期。
- **见证**：`src/common/backend/parser/parse_relation.cpp:92 ValidateDependView`
- **证据**：DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-7436e1cbef

## 高危测试配方（Test Agent）

### [TR-001] column-store + CONSTR_IDENTITY + TRUNCATE + D 兼容 identity 序列
- **通道 (`runtime_lane`)**：`sql regression / kernel single-node`
- **前置条件**：DB_IS_CMPT(D_FORMAT)；创建带 identity 列的 column store 表，序列名匹配 *_seq_identity；插入若干行。
- **边界构造**：CREATE TABLE ... WITH (ORIENTATION=COLUMN) 且含 GENERATED ... AS IDENTITY；TRUNCATE TABLE；查询序列 last_value 与 nextval 结果。
- **判定预言机 (`oracle`)**：CStoreSupportConstraint 允许 CONSTR_IDENTITY；truncate 后序列 last_value 等于 start_value 而非 min_value，下一行 identity 值回到起始值。
- **证据**：DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-ec4ebc1d2c

### [TR-002] 二级分区表 + tryReusePartedIndex/ATExecAddIndex + relationGetPartitionOidList 判空
- **通道 (`runtime_lane`)**：`ddl regression`
- **前置条件**：创建含一级、二级分区的表并建本地索引；覆盖子分区为空或仅部分分区有定义的场景。
- **边界构造**：ALTER TABLE ADD INDEX / CREATE INDEX 触发 ATExecAddIndex；复用同名索引触发 tryReusePartedIndex；relationGetPartitionOidList 返回空列表。
- **判定预言机 (`oracle`)**：二级分区表选择 RelationGetSubPartitionOidList，空列表不触发空指针，列表用 list_free_ext 释放，每个叶子分区均生成或重建索引。
- **证据**：DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-084dc95144

### [TR-003] 分区表 + DROP INDEX CONCURRENTLY / REINDEX INDEX PARTITION / REINDEX CONCURRENTLY + 并发 INSERT + SPLIT PARTITION 逻辑订阅
- **通道 (`runtime_lane`)**：`concurrency / runtime_lane`
- **前置条件**：分区表及分区索引已存在，另一会话持续 INSERT/UPDATE；逻辑复制订阅连接同库。
- **边界构造**：并发执行 DROP INDEX CONCURRENTLY、REINDEX INDEX ... PARTITION、分区表 CONCURRENTLY 建索引交换与 ALTER TABLE SPLIT PARTITION。
- **判定预言机 (`oracle`)**：无 core/死锁；交换持 AccessExclusiveLock、分区 reindex 持 ShareUpdateExclusiveLock；pgstat lastscan 正确更新；split partition 插入的 XLH_INSERT_SPLIT_PARTITION 记录不被逻辑解码重复订阅。
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-8919fa77c6, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-d962c4bdb2

### [TR-004] 视图内连接 DROP COLUMN + FIRST/AFTER + pg_statistic/pg_statistic_ext + B 库 describe
- **通道 (`runtime_lane`)**：`regression / upgrade`
- **前置条件**：创建含内连接和函数依赖的视图；基表存在统计信息；分别在普通模式和 B 兼容模式执行。
- **边界构造**：ALTER TABLE DROP COLUMN 后 SELECT * FROM view、pg_get_tabledef/pg_get_viewdef；ALTER TABLE ADD/MODIFY COLUMN ... FIRST|AFTER；B 库 describe pg_catalog.pg_tables。
- **判定预言机 (`oracle`)**：视图校验返回预期错误或自动修复且无 core；重排后 pg_index、pg_trigger、pg_description、pg_rlspolicy、pg_statistic、pg_statistic_ext 的 attnum 全部同步；allowDropped 路径不崩溃。
- **证据**：DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-7436e1cbef

### [TR-005] SEGMENT_PAGE 行存 + limited tablespace（含分区/interval 表空间）+ compresstype + enable_recyclebin
- **通道 (`runtime_lane`)**：`ddl / kernel feature_combo`
- **前置条件**：开启 enable_segment 或显式段页式存储；创建 limited tablespace；分别设置 enable_recyclebin=on 与非 NONE compresstype。
- **边界构造**：CREATE TABLE ... TABLESPACE limited_ts；分区表及 interval 分区指定 limited tablespace；ALTER TABLE SET TABLESPACE limited_ts；WITH (compresstype=1)；enable_recyclebin=on 创建 astore 段页式表。
- **判定预言机 (`oracle`)**：创建、分区定义、搬移分别由 CheckSegmentIsInLimitTablespace、CheckSegmentCompressOption、recyclebin 互斥检查报错且提示明确；copy_relation_data 在复制前以 IsExceedMaxsize/l_isLimit 拦截，不产生部分复制或 core。
- **证据**：DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-19e3f4caba, DTS-TABLECMDS_DDL-8eeec8f530

## 误报豁免（Exclusions）

- **[EXC-001] pgstat lastscan 与 t_lastscan 双字段命名并非笔误**：PgStat_TableCounts 内字段刻意命名为 t_lastscan，而共享统计表项 PgStat_StatTabEntry 使用 lastscan；两者分别属于 IPC 消息计数结构和全局表项，不可强行统一为同一字段。
  - **证据**：DTS-TABLECMDS_DDL-6391850ad2
- **[EXC-002] dolphin 模式下的索引兼容性放行**：dolphin（B 兼容）模式下 auto_increment 列允许出现在非唯一/非主键索引，且 include 列交集比较刻意忽略 nulls_ordering；这些是兼容性放行，不是唯一性校验缺失或比较遗漏。
  - **证据**：DTS-TABLECMDS_DDL-e0a4925a79, DTS-TABLECMDS_DDL-315df77d06
- **[EXC-003] 原地升级期间 DMS 段页式旁路属于升级专用路径**：共享存储原地升级期间强制 permanent 表使用 SEGMENT_PAGE，并在 DefineRelation 跳过普通 ENABLE_DMS 非段页式限制，是升级专用路径，不应按普通用户建表约束判为越权或遗漏校验。
  - **证据**：DTS-TABLECMDS_DDL-1408a19b79
