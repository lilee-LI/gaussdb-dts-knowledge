---
type: "DomainKnowledge"
title: "L2 责任田知识 · tablecmds_ddl"
description: "tablecmds_ddl 责任田知识（4 条约束，5 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/tablecmds_ddl"
timestamp: "2026-12-23T01:13:59+00:00"
schema_version: 1
tier: "L2_domain"
domain: "tablecmds_ddl"
last_verified: "ed99bbde53"
content_sha256: "ddc10b16454b3df6da77d23e4d3554de48e88b6be9673443da894991ee620280"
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
synthesis_meta: {"source": "agent_json:tablecmds_ddl_v3_playbook.json", "total_evidence": 60, "truncated_count": 0, "used_evidence": 60}
---

# L2 责任田知识 · tablecmds_ddl

> 精确落到该责任田模块时引用。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [DOM-TABL-001] 动列定义/列顺序/依赖视图时的全目录同步联动清单
- **模式键**：`catalog_metadata_and_cache_sync`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/parser/parse_relation.cpp, src/common/backend/utils/adt/ruleutils.cpp, src/common/backend/catalog/pg_object.cpp`
- **符号**：`AlterColumnToFirstAfter, UpdateVarattnoAfterAddColumn, UpdatePgIndexFirstAfter, UpdatePgTriggerFirstAfter, UpdatePgStatisticFirstAfter, UpdatePgStatisticExtFirstAfter, ValidateDependView, CheckPgRewriteWithDroppedColumn, CommandCounterIncrement, GetPgObjectValid`
- **改动触发点**：新增或修改 ALTER TABLE ADD/DROP/MODIFY COLUMN、FIRST/AFTER 列重排、或任何改动 pg_attribute/视图依赖关系的 DDL 路径时。
- **联动/约束**：凡改动列顺序或删除/修改列，必须同步检查 4 个联动面：① 全目录 attnum 偏移同步（pg_index、pg_trigger、pg_description、pg_rlspolicy、pg_statistic、pg_statistic_ext 及 NewColumnValue.is_updated 防重）；② 既有列扩展属性（如 attkvtype 等非目标字段）不得被默认定义覆盖；③ 依赖视图必须走 ValidateDependView / CheckPgRewriteWithDroppedColumn 并在重写后执行 CommandCounterIncrement，视图反解路径显式透传 allowDropped；④ pg_object 有效性校验须传真实 relkind 而非写死 OBJECT_TYPE_VIEW。
- **自检清单**：提 MR 前逐项对照上述 4 个联动面：新增 catalog/属性字段是否纳入 FIRST/AFTER 同步列表、视图反解与 pg_object 校验是否兼容 dropped 列与真实 relkind。
- **豁免/边界（防误报）**：普通尾部 ADD COLUMN（不改变既有 attnum 且不影响视图列投影）无需触发全目录 attnum 重排扫描。
- **历史佐证（仅作示例）**：历史高频踩坑点：AlterColumnToFirstAfter 漏更 pg_statistic_ext、ValidateDependView/get_variable 漏透传 allowDropped、ATExecAddColumn 写死 OBJECT_TYPE_VIEW 导致 B 库 describe 失败。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:511 AlterColumnToFirstAfter`
- **证据**：DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-7436e1cbef

### [DOM-TABL-002] 新增/修改表与索引 DDL 必过的「存储形态 × 兼容模式」正交检查矩阵
- **模式键**：`partition_and_storage_variant_dispatch`
- **路径**：`src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/catalog/index.cpp, src/gausskernel/optimizer/commands/indexcmds.cpp, src/common/backend/catalog/heap.cpp`
- **符号**：`DefineRelation, ATExecAddIndex, RelationIsSubPartitioned, RelationGetSubPartitionOidList, relationGetPartitionOidList, CheckSegmentIsInLimitTablespace, CheckSegmentCompressOption, CStoreSupportConstraint, SEGMENT_PAGE`
- **改动触发点**：在 CREATE/ALTER TABLE、CREATE/REINDEX INDEX、EXCHANGE/SPLIT PARTITION 或表空间搬移中新增语法或修改校验/枚举逻辑时。
- **联动/约束**：GaussDB 表与索引 DDL 存在 5 种正交形态，任何新路径必须全覆盖：① 二级分区表枚举叶子分区必须按 RelationIsSubPartitioned 选 RelationGetSubPartitionOidList，且返回值须判空并用 list_free_ext 释放；② 段页式（SEGMENT_PAGE）在建表、分区/interval 表空间、SET TABLESPACE 搬移三处统一拦截 limited tablespace、非 NONE 压缩与 enable_recyclebin 互斥（错误须在 copy_relation_data 前报出）；③ 列存/UStore/IMCS 需单独核对支持约束（如 CStoreSupportConstraint）、EXCHANGE PARTITION 后索引维护与内存生命周期；④ A/B/D 兼容模式需显式核对 identity 序列、分区键表达式（如 B 库 year()）与索引放行差异。
- **自检清单**：逐项勾选「普通行存 / 一级分区 / 二级分区 / 段页式 / 列存&UStore」×「A/B/D 兼容模式」，确认没有把一级分区 API 直接用于二级分区或在数据复制之后才做存储互斥检查。
- **豁免/边界（防误报）**：明确限定仅支持普通行存且在入口已 ereport 拒绝其他存储形态的专用语法，无需在内部重复分发。
- **历史佐证（仅作示例）**：历史高频踩坑点：ATExecAddIndex 二级分区误拿一级分区 OID、DefineRelation/copy_relation_data 漏检段页式 limited tablespace、CStoreSupportConstraint 漏放行 D 兼容 identity、B 库二级分区 year() 分区键建分区后 pg_get_tabledef 报错。
- **见证**：`src/gausskernel/optimizer/commands/tablecmds.cpp:2190 DefineRelation`
- **证据**：DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-084dc95144, DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-d0b229ec13

### [DOM-TABL-003] 索引可用性/重建/表达式求值链与 Relcache 失效联动清单
- **模式键**：`catalog_metadata_and_cache_sync`
- **路径**：`src/common/backend/catalog/index.cpp, src/gausskernel/optimizer/commands/indexcmds.cpp, src/common/backend/utils/cache/relcache.cpp, src/common/backend/utils/cache/partcache.cpp`
- **符号**：`rd_ind_partition_all_usable, PartCheckPartitionedIndexAllUsable, CacheInvalidateRelcache, CacheInvalidateRelcacheByRelid, reindex_index, reindexPartIndex, CheckMutability, expression_planner, FormIndexDatum`
- **改动触发点**：修改索引 unusable/visible 状态、REINDEX / CONCURRENTLY 索引交换、relcache 复制重载、或索引表达式准备与求值链时。
- **联动/约束**：涉及索引元数据与表达式的改动必须成对保证两条链路：① 任何改变分区索引可用性或重建/交换索引的路径，必须同步重算 rd_ind_partition_all_usable（relcache 初始化/重载/复制均须覆盖）并主动发送 CacheInvalidateRelcache(ByRelid)，避免优化器与 PBE 缓存读到过期标记；② 索引表达式准备与求值链（CheckMutability、expression_planner、ComputeIndexAttrs、FormIndexDatum）必须全程透传 isExprIndex=true 并在执行前拦截可变函数，同时 B 兼容初始化需隔离函数属主追踪上下文。
- **自检清单**：检查所有修改索引状态的 DDL 分支是否均触发 relcache 失效消息；检查新增的 expression_planner / CheckMutability 调用点在索引表达式路径是否透传 isExprIndex=true。
- **豁免/边界（防误报）**：普通 CHECK/默认值表达式调用 CheckMutability 时不启用 isExprIndex 是正确语义；段页式分区索引将 rd_ind_partition_all_usable 降级返回 false 亦属刻意设计。
- **历史佐证（仅作示例）**：历史高频踩坑点：reindex_index / reindexPartIndex 漏发失效消息导致 PBE 过期、CopyRelationData 漏重算 usable 标记、FormIndexDatum 表达式索引越界与 B 兼容 gs_init 属主误记。
- **见证**：`src/common/backend/catalog/index.cpp:5368 reindex_index`
- **证据**：DTS-TABLECMDS_DDL-cdc368587d, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-f719cef962, DTS-TABLECMDS_DDL-f6e7cfe2e9

## 核心状态机与并发/锁序边界

### [DOM-TABL-004] 并发索引 DDL、分区拆分与 HTAP 转换的锁级/复制/状态机边界
- **模式键**：`lock_and_resource_cleanup_on_exit`
- **路径**：`src/common/backend/catalog/index.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp, src/gausskernel/storage/access/heap/heapam.cpp, src/gausskernel/process/postmaster/startup.cpp`
- **符号**：`index_concurrently_swap, index_concurrently_part_swap, reindex_index, readTuplesAndInsertInternal, ATExecIMCSTORED, ATExecUNIMCSTORED, AbortIfSinglePrimary`
- **改动触发点**：修改 CONCURRENTLY 建/删/重建索引、SPLIT PARTITION 数据搬迁、或 HTAP IMCSTORED/UNIMCSTORED 主备状态切换逻辑时。
- **联动/约束**：并发 DDL 与存储切换必须守住 3 条运行时边界：① DROP INDEX CONCURRENTLY 与 REINDEX INDEX PARTITION 并发时必须严格校验锁级别与对象存活性，并发交换路径需完整初始化统计结构（避免未初始化字段）；② SPLIT PARTITION 内部数据搬迁写入的元组必须打上专用标记，防止逻辑解码/订阅端重复消费；③ HTAP populate/unpopulate 在主节点须先执行单主可靠性校验（AbortIfSinglePrimary），且备升主场景必须通过 promote 标志放行 UNIMCSTORED 清理。
- **自检清单**：审查并发索引 DDL 的锁级别与并发对象消失判断；审查分区搬迁写 heap 的逻辑解码标记；审查 HTAP 转换在单主与备升主两种拓扑下的状态门控。
- **豁免/边界（防误报）**：非 CONCURRENTLY 且持有 AccessExclusiveLock 的普通表 DDL 不存在并发删索引竞态；未 promote 且未 populate 的表执行 UNIMCSTORED 报错属于预期语义。
- **历史佐证（仅作示例）**：历史高频踩坑点：DROP INDEX CONCURRENTLY 与 REINDEX INDEX PARTITION 并发 core、SPLIT PARTITION 导致逻辑订阅数据重复、备升主后无法执行 UNIMCSTORED。
- **见证**：`src/common/backend/catalog/index.cpp:1626 index_concurrently_swap`
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-6391850ad2, DTS-TABLECMDS_DDL-d962c4bdb2, DTS-TABLECMDS_DDL-30efa49896, DTS-TABLECMDS_DDL-b1db900d11

## 高危自测/回归场景清单（Test / Self-Check）

### [TST-TABL-001] 列存/UStore + 兼容模式(B/D) + identity/分区键表达式 + TRUNCATE/ADD PARTITION
- **通道 (`runtime_lane`)**：`sql regression / multi-compat`
- **前置条件**：分别在 B 兼容与 D 兼容库下，建列存/二级分区表（含 GENERATED AS IDENTITY 或 year() 分区键表达式）并写入数据。
- **边界构造**：执行 TRUNCATE TABLE 验证 identity 序列复位；执行 ADD PARTITION 后调用 pg_get_tabledef；执行 B 库 describe 系统视图。
- **判定预言机 (`oracle`)**：列存允许 D 兼容 CONSTR_IDENTITY 且 truncate 后序列回到 start_value；ADD PARTITION 后 pg_get_tabledef 与 describe 均正常返回无报错。
- **证据**：DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-ec4ebc1d2c, DTS-TABLECMDS_DDL-d0b229ec13, DTS-TABLECMDS_DDL-7436e1cbef

### [TST-TABL-002] 二级分区表 + 本地/全局索引重建 + 空分区列表 + PBE 查询
- **通道 (`runtime_lane`)**：`ddl regression`
- **前置条件**：创建一级/二级分区表及本地/全局索引，覆盖部分一级分区无子分区的边界场景，准备 PBE 预编译查询。
- **边界构造**：执行 ALTER TABLE ADD INDEX、REINDEX INDEX PARTITION、索引 UNUSABLE/USABLE 切换与 PBE 复用查询。
- **判定预言机 (`oracle`)**：二级分区按叶子分区正确建/重建索引，空列表不触发空指针，relcache 失效后 PBE 立即感知最新 usable 状态。
- **证据**：DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-084dc95144, DTS-TABLECMDS_DDL-cdc368587d, DTS-TABLECMDS_DDL-10d71a23e4

### [TST-TABL-003] 并发索引 DDL (DROP/REINDEX CONCURRENTLY) + SPLIT PARTITION + 逻辑订阅
- **通道 (`runtime_lane`)**：`concurrency / logical replication`
- **前置条件**：分区表及分区索引已建立，开启并发 DML 与逻辑复制订阅端。
- **边界构造**：并发执行 DROP INDEX CONCURRENTLY 与 REINDEX INDEX PARTITION；执行 ALTER TABLE SPLIT PARTITION 观察订阅端数据。
- **判定预言机 (`oracle`)**：无 core、无死锁、无内存非法访问；SPLIT PARTITION 搬迁数据不被逻辑订阅端重复接收。
- **证据**：DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-6391850ad2, DTS-TABLECMDS_DDL-d962c4bdb2

### [TST-TABL-004] 段页式(SEGMENT_PAGE) + limited tablespace + 压缩参数 + enable_recyclebin
- **通道 (`runtime_lane`)**：`ddl / storage feature_combo`
- **前置条件**：开启段页式存储，创建带 maxsize 的 limited tablespace，分别组合 compresstype 与 enable_recyclebin=on。
- **边界构造**：通过 CREATE TABLE、分区/interval 表空间、ALTER TABLE SET TABLESPACE 三种入口触发受限表空间与压缩校验。
- **判定预言机 (`oracle`)**：三处入口均在数据复制前统一报错拦截，不产生部分搬移或 core。
- **证据**：DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-3b19b4076c, DTS-TABLECMDS_DDL-59169edc02

### [TST-TABL-005] 内连接/函数依赖视图 + DROP COLUMN + FIRST/AFTER 列重排
- **通道 (`runtime_lane`)**：`ddl regression`
- **前置条件**：创建依赖多表内连接与自定义函数的视图，基表带索引、触发器、统计信息与扩展统计信息。
- **边界构造**：依次执行 DROP COLUMN、重建依赖函数、ADD/MODIFY COLUMN ... FIRST|AFTER，随后查询视图与 pg_get_viewdef。
- **判定预言机 (`oracle`)**：视图校验/反解无 core，attnum 在全部关联目录同步一致。
- **证据**：DTS-TABLECMDS_DDL-97e9e6ae66, DTS-TABLECMDS_DDL-8aa54693d5, DTS-TABLECMDS_DDL-36fa0a84fa, DTS-TABLECMDS_DDL-127eefd7cc

## 反直觉禁忌 & 不可动设计（Why-Not / Exclusions）

- **[EXC-TABL-001] pgstat 的 lastscan 与 t_lastscan 双字段命名是刻意区分而非笔误**：PgStat_TableCounts（IPC 消息计数结构）刻意使用 t_lastscan，共享统计表项 PgStat_StatTabEntry 使用 lastscan，不可在重构时强行统一命名。
  - **证据**：DTS-TABLECMDS_DDL-6391850ad2
- **[EXC-TABL-002] 原地升级期间 DMS 段页式旁路是升级专用路径**：共享存储原地升级期间强制 permanent 表使用 SEGMENT_PAGE 并在 DefineRelation 跳过普通 ENABLE_DMS 限制属于升级专用通道，不可按普通用户建表约束判为越权或遗漏校验。
  - **证据**：DTS-TABLECMDS_DDL-1408a19b79
- **[EXC-TABL-003] 段页式分区索引 rd_ind_partition_all_usable 返回 false 是刻意降级**：非分区索引直接置 true、段页式分区索引降级返回 false 均为设计取舍，不应视为 relcache 缓存缺陷。
  - **证据**：DTS-TABLECMDS_DDL-cdc368587d
