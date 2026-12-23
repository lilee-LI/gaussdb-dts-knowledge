---
type: "GlobalKnowledge"
title: "L1 通用知识（Global）"
description: "全仓生效的本仓私有约束（5 条核心约束）。"
tags:
  - "gaussdb"
  - "tier/l1-global"
timestamp: "2026-12-22T16:04:59+00:00"
schema_version: 2
tier: "L1_global"
last_verified: "ed99bbde53"
content_sha256: "00d6f04d4316be16653aa55fb73648c94ec46a5582c12457a19d23754548dbf7"
---

# L1 通用知识（Global）

> 全仓生效的本仓私有约束，编码/Review/挖洞默认加载。

## 核心约束（Dev / Review）

### [GLB-001] 全局/线程/会话上下文字段的初始化与跨会话隔离契约
- **模式键**：`knl_context_init_and_session_isolation`
- **跨模块来源**：`dms_ondemand, tablecmds_ddl, threadpool`
- **路径**：`src/gausskernel/process/threadpool/knl_instance.cpp, src/gausskernel/process/threadpool/knl_session.cpp, src/gausskernel/ddes/adapter/ss_reform_common.cpp, src/common/backend/catalog/heap.cpp`
- **符号**：`knl_g_dms_init, knl_session_init, knl_u_imcstore_init, g_instance.dms_cxt.SSRecoveryInfo, u_sess->attr.attr_common.IsInplaceUpgrade`
- **改动触发点**：当新增或使用 g_instance/t_thrd/u_sess 结构体字段，或在会话/线程切换、DDL 建表、reform 状态迁移路径上读写这些字段时。
- **联动/约束**：任何全局、线程或会话级字段必须在对应 knl_*_init 中显式赋初值，并在进入新会话/线程或异常退出路径上重置。未初始化或跨会话残留的值会被后续逻辑当作有效状态使用，导致状态机误判或 core。
- **自检清单**：检查新增字段是否同时加入初始化函数、会话/线程 reset 路径和所有早退分支，并用 grep 确认没有字段只在部分路径被赋值。
- **豁免/边界（防误报）**：纯局部变量或由同一函数调用者保证先写后读的临时字段，无需加入全局/会话初始化。
- **历史佐证（仅作示例）**：例如 knl_g_dms_init 的 reform_ckpt_status、knl_session_init 的 pinnedRowGroups、heap_create_with_catalog 的 IsInplaceUpgrade 分支。
- **见证**：`src/gausskernel/process/threadpool/knl_instance.cpp:216 knl_g_dms_init`
- **证据**：DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-7ff21cd4b0, DTS-THREADPOOL-b649bc8191, DTS-TABLECMDS_DDL-1408a19b79

### [GLB-002] 资源池化 Reform/Failover/Switchover 状态机与早退门控契约
- **模式键**：`dms_reform_failover_lifecycle`
- **跨模块来源**：`dms_ondemand, threadpool`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_reform_common.cpp, src/gausskernel/storage/access/transam/xlog.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp`
- **符号**：`SSClusterState, reform_ckpt_status, SS_IN_REFORM, SS_STANDBY_FAILOVER, SS_PERFORMING_SWITCHOVER, CBReformStartNotify, CBReformDoneNotify, CBSwitchoverDemote`
- **改动触发点**：当在 ENABLE_DMS 共享存储模式下处理 reform/failover/switchover/按需回放的状态判断、回调处理或早退分支时。
- **联动/约束**：集群状态迁移必须遵循 SharedRecoveryInProgress → reform_ckpt_status → dms_role 的固定写入顺序，且每个回调入口先校验状态极性与节点角色。旧状态分支必须显式早退，而不能假设前置条件已成立而继续执行后续逻辑。
- **自检清单**：审查每个 SS_* 状态判断时核对 reform_ckpt_status/SSClusterState 的极性与赋值顺序，并确认在 startup 线程残留、节点角色不匹配等场景下存在明确早退。
- **豁免/边界（防误报）**：仅在单机或非 DMS 模式 (ENABLE_DMS 为假) 下运行的普通恢复路径，不要求走 reform 状态门控。
- **历史佐证（仅作示例）**：例如 FailoverStartNotify 的变量设置顺序、CBSwitchoverDemote 的降备超时处理、CBReformStartNotify 中 SSHandleStartupWhenReformStart 的调用时机。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:432 SSClusterState`
- **证据**：DTS-THREADPOOL-4a73c44359, DTS-DMS_ONDEMAND-07d7a0eb5b, DTS-THREADPOOL-57e758a4b2, DTS-DMS_ONDEMAND-5219061b2b

### [GLB-003] 异常退出与并发路径下的锁/内部容器/内存成对释放契约
- **模式键**：`lock_and_resource_cleanup_on_exit`
- **跨模块来源**：`dms_ondemand, tablecmds_ddl, threadpool`
- **路径**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp, src/gausskernel/storage/cstore/cstore_am.cpp, src/gausskernel/runtime/executor/spi.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`PRRedoItemHashDestory, hash_destroy, UnlockRowGroups, SPI_restore_connection_on_exception, MemoryContextResetAndDeleteChildren`
- **改动触发点**：当在 PG_CATCH 异常退出、Cancel/Ctrl-C、线程退出、并发 DDL/Redo 或任何提前 return 分支上持有锁、哈希表、OID 列表或 palloc 内存时。
- **联动/约束**：所有获取的 LWLock/CleanupLock/RowGroup 锁、hash_destroy、list_free 与内存上下文必须在每条退出路径上成对释放。仅释放外层控制结构而不销毁其内部哈希，或仅清理父状态而不递归释放子节点，都会造成泄漏、锁残留或重入问题。
- **自检清单**：对每个新增分配/加锁点列出全部 return 与 PG_CATCH 路径，确认释放顺序与获取顺序相反且内部容器被递归销毁。
- **豁免/边界（防误报）**：由 ResourceOwner 在事务结束统一回收的短生命周期内存，或明确持有到调用者生命周期结束的锁，不要求在局部退出路径重复释放。
- **历史佐证（仅作示例）**：例如 PageManagerMergeHashMapInRealtimeBuild 漏 hash_destroy、CStoreAbortCU 未 UnlockRowGroups、SPI_restore_connection_on_exception 未重置 execCxt。
- **见证**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp:1304 PRRedoItemHashDestory`
- **证据**：DTS-DMS_ONDEMAND-ec7c7ce04a, DTS-THREADPOOL-b649bc8191, DTS-TABLECMDS_DDL-e3d4a7464e

### [GLB-004] 系统表元组修改与 Relcache/GSC 失效联动契约
- **模式键**：`catalog_metadata_and_cache_sync`
- **跨模块来源**：`dms_ondemand, tablecmds_ddl`
- **路径**：`src/common/backend/catalog/index.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp, src/common/backend/utils/cache/relcache.cpp, src/gausskernel/storage/ipc/sinval.cpp, src/common/backend/utils/cache/knl_globalsysdbcache.cpp`
- **符号**：`CacheInvalidateRelcache, CacheInvalidateRelcacheByRelid, Natts_pg_index, Natts_pg_class, SSSendDropDbMsg, RelationReloadIndexInfo`
- **改动触发点**：当修改 pg_attribute/pg_index/pg_class/pg_rewrite 等系统表元组、重排列顺序或可见性/可用性、或删除数据库与索引时。
- **联动/约束**：必须使用与目标系统表匹配的 Natts_pg_* 数组长度并保留非目标既有字段，同时更新全部关联目录，并在修改后主动发送 CacheInvalidateRelcache 或 GSC 失效通知。缺失失效消息会使其他会话与备机长期使用过期元数据。
- **自检清单**：检查 tuple 数组是否与目标表 Natts 一致、是否保留未修改列，以及每条 DDL 分支是否调用对应的 CacheInvalidateRelcache 或 GSC 通知。
- **豁免/边界（防误报）**：只读查询系统表、不写入元组也不改变缓存可见性的路径无需发送失效消息。
- **历史佐证（仅作示例）**：例如 ATExecSetIndexVisibleState 的 Natts 数组错用、reindex_index 未注册失效、NotifyGscDropDB 未广播备机。
- **见证**：`src/common/backend/catalog/index.cpp:588 Natts_pg_index`
- **证据**：DTS-DMS_ONDEMAND-211dba76b8, DTS-TABLECMDS_DDL-4ebd232745, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-cdc368587d

### [GLB-005] A/B/D 兼容模式语义分支与初始化契约
- **模式键**：`compat_mode_semantic_branch`
- **跨模块来源**：`tablecmds_ddl, threadpool`
- **路径**：`src/common/backend/utils/misc/guc.cpp, src/common/backend/catalog/pg_set.cpp, src/gausskernel/optimizer/commands/sequence/sequence.cpp, src/common/backend/utils/cache/relcache.cpp, src/gausskernel/optimizer/commands/tablecmds.cpp`
- **符号**：`DB_IS_CMPT, b_format_behavior_compat_options, GetDatabaseCompatibility, B_FORMAT_OPT_ENABLE_MULTI_CHARSET, assign_collation_connection, pg_any_to_client`
- **改动触发点**：当新增或修改在 DDL、索引、identity 序列、字符集/排序、GUC 上报、视图描述与用户变量路径上共享的通用逻辑时。
- **联动/约束**：B(dolphin)/D(shark)/A 兼容模式在这些路径上存在独立语义分支，通用逻辑必须在入口显式校验 DB_IS_CMPT/b_format/d_format 并分别处理。缺失分支时不得默认套用其他模式的初始值或比较规则。
- **自检清单**：检查函数是否遗漏 DB_IS_CMPT 等兼容模式判断、是否存在明确的默认行为，并确认字符集与大小写比较使用 pg_strcasecmp 等模式安全 API。
- **豁免/边界（防误报）**：对所有兼容模式语义完全一致的纯内存算法，不要求强行加入兼容模式判断。
- **历史佐证（仅作示例）**：例如 ResetSequenceTuple 对 D 模式 _seq_identity 的 start_value 处理、GetPgObjectValid 对视图类型缺失元组的兜底、pg_any_to_client 的 SQL_ASCII 校验。
- **见证**：`src/common/backend/utils/misc/guc.cpp:9341 DB_IS_CMPT`
- **证据**：DTS-TABLECMDS_DDL-7436e1cbef, DTS-THREADPOOL-5680cf8431, DTS-TABLECMDS_DDL-ec4ebc1d2c, DTS-THREADPOOL-88b2c2d648
