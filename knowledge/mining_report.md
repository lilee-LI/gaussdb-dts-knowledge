# 历史 DTS 事故分析

扫描 180 条记录，过滤 5 条明确噪声，合并后有 **170 个独立事故**。其中 0 个有工单信息，170 个仅有提交记录。
未命中预设标签的记录有 16 条。共发现 52 个重复信号组合，仍有 8 条记录未获得其他事故印证。

共变频率基于入库事故，不能推算产品故障率。特性组合只统计场景文本共现。文件路径与代码标识符仅供检索。候选模式需要核对独立事故、反例和源码。

## 工单信息覆盖

有明确根因的事故 0 个，提供触发条件的 0 个，有复现步骤的 0 个，记录修复方式的 0 个，说明测试缺口的 0 个。

## 文件共变

| 文件 A | 文件 B | 独立事故 | 同改 B 占改 A 的比例 | 提升度 |
|---|---|---:|---:|---:|
| src/gausskernel/ddes/adapter/ss_dms_callback.cpp | src/gausskernel/process/postmaster/postmaster.cpp | 7 | 29% | 4.958 |
| src/gausskernel/ddes/adapter/ss_dms_callback.cpp | src/gausskernel/process/threadpool/knl_instance.cpp | 7 | 29% | 3.306 |
| src/gausskernel/process/postmaster/postmaster.cpp | src/gausskernel/process/threadpool/knl_instance.cpp | 6 | 60% | 6.8 |
| src/gausskernel/process/tcop/postgres.cpp | src/gausskernel/process/threadpool/knl_session.cpp | 6 | 67% | 9.444 |
| src/gausskernel/process/threadpool/knl_instance.cpp | src/gausskernel/storage/access/transam/xlog.cpp | 6 | 40% | 6.8 |
| src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp | src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp | 6 | 29% | 4.416 |
| src/common/backend/utils/adt/ruleutils.cpp | src/gausskernel/optimizer/commands/tablecmds.cpp | 5 | 83% | 3.542 |
| src/gausskernel/ddes/adapter/ss_dms_callback.cpp | src/gausskernel/storage/access/transam/xlog.cpp | 5 | 21% | 3.542 |
| src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp | src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp | 5 | 62% | 5.06 |
| src/common/backend/catalog/heap.cpp | src/gausskernel/optimizer/commands/tablecmds.cpp | 4 | 100% | 4.25 |
| src/gausskernel/ddes/adapter/ss_reform_common.cpp | src/gausskernel/process/threadpool/knl_instance.cpp | 4 | 57% | 6.476 |
| src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp | src/gausskernel/storage/buffer/bufmgr.cpp | 3 | 60% | 14.571 |
| src/gausskernel/ddes/adapter/ss_dms_callback.cpp | src/gausskernel/ddes/adapter/ss_reform_common.cpp | 3 | 12% | 3.036 |
| src/gausskernel/ddes/adapter/ss_reform_common.cpp | src/gausskernel/storage/access/transam/xlog.cpp | 3 | 43% | 7.286 |
| src/gausskernel/process/postmaster/postmaster.cpp | src/gausskernel/storage/access/transam/xlog.cpp | 3 | 30% | 5.1 |

## 场景文本中的特性组合

| 特性 A | 特性 B | 独立事故 | 提升度 |
|---|---|---:|---:|
| 未达到支持度门槛 | | | |

## tablecmds_ddl

| 候选模式 | 来源 | 独立事故 | 代表证据（最多三条） |
|---|---|---:|---|
| 内核全局/线程/会话上下文初始化与复用隔离 | configured | 21 | DTS-TABLECMDS_DDL-6391850ad2, DTS-TABLECMDS_DDL-1408a19b79, DTS-TABLECMDS_DDL-c33938eeb0 |
| 分区/二级分区/段页式/列存多存储形态分支覆盖 | configured | 19 | DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-1408a19b79, DTS-TABLECMDS_DDL-2fa1ec6adb |
| 系统表元组修改、元数据重排与 Relcache/GSC 失效联动 | configured | 16 | DTS-TABLECMDS_DDL-ec4ebc1d2c, DTS-TABLECMDS_DDL-10d71a23e4, DTS-TABLECMDS_DDL-f6e7cfe2e9 |
| 异常退出/并发路径下的锁与内存资源释放及防重入 | configured | 12 | DTS-TABLECMDS_DDL-2fa1ec6adb, DTS-TABLECMDS_DDL-e3d4a7464e, DTS-TABLECMDS_DDL-f719cef962 |
| A/B/D 兼容模式语义与初始化分支契约 | configured | 8 | DTS-TABLECMDS_DDL-380abb0dea, DTS-TABLECMDS_DDL-d0b229ec13, DTS-TABLECMDS_DDL-ec4ebc1d2c |
| heaptupleisvalid × 依赖 | discovered | 2 | DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-c945aff921 |
| checksegmentisinlimittablespace × 有限 | discovered | 2 | DTS-TABLECMDS_DDL-d683bcb5b4, DTS-TABLECMDS_DDL-c7608820e1 |
| shareupdateexclusivelock × concurrently | discovered | 2 | DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-8919fa77c6 |
| validatedependview × 询视 | discovered | 2 | DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-36fa0a84fa |
| reindex_index × reindex | discovered | 2 | DTS-TABLECMDS_DDL-0da2e04438, DTS-TABLECMDS_DDL-863ac3619e |
| isinplaceupgrade × 共享 | discovered | 2 | DTS-TABLECMDS_DDL-c33938eeb0, DTS-TABLECMDS_DDL-1408a19b79 |
| natts_pg_class × natts_pg_index | discovered | 2 | DTS-TABLECMDS_DDL-7e8f72d08c, DTS-TABLECMDS_DDL-4ebd232745 |
| atexecmodifypartitionunimcstored × 列转 | discovered | 2 | DTS-TABLECMDS_DDL-30efa49896, DTS-TABLECMDS_DDL-b1db900d11 |
| partkeyisfunc × 区键 | discovered | 2 | DTS-TABLECMDS_DDL-a943dd7151, DTS-TABLECMDS_DDL-d0b229ec13 |
| relpersistence_permanent × enable_recyclebin | discovered | 2 | DTS-TABLECMDS_DDL-8eeec8f530, DTS-TABLECMDS_DDL-d36f56fc40 |
| attisdropped × attrnumber | discovered | 2 | DTS-TABLECMDS_DDL-ec4ebc1d2c, DTS-TABLECMDS_DDL-36fa0a84fa |
| relationisindex × 分区 | discovered | 2 | DTS-TABLECMDS_DDL-cdc368587d, DTS-TABLECMDS_DDL-10d71a23e4 |
| accessmethod × relationispartitioned | discovered | 2 | DTS-TABLECMDS_DDL-661811eb6c, DTS-TABLECMDS_DDL-2fc65f0f11 |
| indisunique × rd_index | discovered | 2 | DTS-TABLECMDS_DDL-1d06e514e5, DTS-TABLECMDS_DDL-8299f58521 |
| reindexrelation × reindex | discovered | 2 | DTS-TABLECMDS_DDL-1d06e514e5, DTS-TABLECMDS_DDL-863ac3619e |
| compress_type_none × 压缩 | discovered | 2 | DTS-TABLECMDS_DDL-6e8f02f3cc, DTS-TABLECMDS_DDL-19e3f4caba |
| accesssharelock × heaptupleisvalid | discovered | 2 | DTS-TABLECMDS_DDL-127eefd7cc, DTS-TABLECMDS_DDL-ed85fbe832 |
| conflict × errcode | discovered | 2 | DTS-TABLECMDS_DDL-2bc1b621c3, DTS-TABLECMDS_DDL-eef59c0735 |
| attrnumber × invalidoid | discovered | 2 | DTS-TABLECMDS_DDL-ec4ebc1d2c, DTS-TABLECMDS_DDL-54a66623d6 |
| errcode_cache_lookup_failed × heaptupleisvalid | discovered | 2 | DTS-TABLECMDS_DDL-70be0dddf2, DTS-TABLECMDS_DDL-ed85fbe832 |
| 资源池化 DMS Reform/Failover/Switchover 状态机与早退门控 | configured | 2 | DTS-TABLECMDS_DDL-c7608820e1, DTS-TABLECMDS_DDL-1408a19b79 |
| 表达式索引的求值上下文 | configured | 2 | DTS-TABLECMDS_DDL-f719cef962, DTS-TABLECMDS_DDL-f6e7cfe2e9 |

## threadpool

| 候选模式 | 来源 | 独立事故 | 代表证据（最多三条） |
|---|---|---:|---|
| 内核全局/线程/会话上下文初始化与复用隔离 | configured | 48 | DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-7df7d95e84, DTS-THREADPOOL-afa989e2d0 |
| 异常退出/并发路径下的锁与内存资源释放及防重入 | configured | 24 | DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-c1a393d612, DTS-THREADPOOL-ec6f1aa2d5 |
| GUC 校验/赋值回调与配置文件更新安全 | configured | 18 | DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-7df7d95e84, DTS-THREADPOOL-a90117c7ff |
| A/B/D 兼容模式语义与初始化分支契约 | configured | 12 | DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-c1a393d612, DTS-THREADPOOL-88b2c2d648 |
| 资源池化 DMS Reform/Failover/Switchover 状态机与早退门控 | configured | 12 | DTS-THREADPOOL-37a0727e6e, DTS-THREADPOOL-b0a69f6e9f, DTS-THREADPOOL-a17d25668d |
| 分区/二级分区/段页式/列存多存储形态分支覆盖 | configured | 4 | DTS-THREADPOOL-37a0727e6e, DTS-THREADPOOL-b649bc8191, DTS-THREADPOOL-d65e447034 |
| errcode × parameter | discovered | 3 | DTS-THREADPOOL-38a7680cf9, DTS-THREADPOOL-eada31bc13, DTS-THREADPOOL-47c7468376 |
| 系统表元组修改、元数据重排与 Relcache/GSC 失效联动 | configured | 2 | DTS-THREADPOOL-c7a059f94f, DTS-THREADPOOL-e6fa13aeb0 |
| sshandlestartupwhenreformstart × reform | discovered | 2 | DTS-THREADPOOL-f8c51c94bd, DTS-THREADPOOL-57e758a4b2 |
| direction × 扫描 | discovered | 2 | DTS-THREADPOOL-d1fae9abb0, DTS-THREADPOOL-cee1cfe056 |
| initconfigurenamesint × 参数 | discovered | 2 | DTS-THREADPOOL-823c7bb891, DTS-THREADPOOL-584e63c382 |
| beginreportinggucoptions × 连接 | discovered | 2 | DTS-THREADPOOL-88b2c2d648, DTS-THREADPOOL-826fa98ecd |
| initconfigurenamesstring × shared_preload_libraries | discovered | 2 | DTS-THREADPOOL-a90117c7ff, DTS-THREADPOOL-d2394b6c8a |
| has_equal_uservar × parser_cxt | discovered | 2 | DTS-THREADPOOL-46ad779db7, DTS-THREADPOOL-d65e447034 |
| replace_config_value × audit_data_format | discovered | 2 | DTS-THREADPOOL-eada31bc13, DTS-THREADPOOL-47c7468376 |
| check_variable_value_info × 定义 | discovered | 2 | DTS-THREADPOOL-45d580b699, DTS-THREADPOOL-cab8b1b673 |
| sshandlestartupwhenreformstart × startup | discovered | 2 | DTS-THREADPOOL-f8c51c94bd, DTS-THREADPOOL-57e758a4b2 |

## dms_ondemand

| 候选模式 | 来源 | 独立事故 | 代表证据（最多三条） |
|---|---|---:|---|
| 资源池化 DMS Reform/Failover/Switchover 状态机与早退门控 | configured | 54 | DTS-DMS_ONDEMAND-8e552868a4, DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-da29dc8618 |
| 内核全局/线程/会话上下文初始化与复用隔离 | configured | 35 | DTS-DMS_ONDEMAND-8e552868a4, DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-0bc08be2ea |
| 异常退出/并发路径下的锁与内存资源释放及防重入 | configured | 21 | DTS-DMS_ONDEMAND-fd8849bc9e, DTS-DMS_ONDEMAND-ec7c7ce04a, DTS-DMS_ONDEMAND-da29dc8618 |
| XLOG 与 Redo 块级解析覆盖 | configured | 7 | DTS-DMS_ONDEMAND-a7ed79f63e, DTS-DMS_ONDEMAND-e1212c6170, DTS-DMS_ONDEMAND-3d9ec56119 |
| sshandlestartupwhenreformstart × reform | discovered | 2 | DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-5219061b2b |
| ss_in_ondemand_recovery × redo | discovered | 2 | DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-5219061b2b |
| blocksegfullsyncrec × prtrackremoveentry | discovered | 2 | DTS-DMS_ONDEMAND-4da11ac9fb, DTS-DMS_ONDEMAND-3a1bd80a5b |
| pagemanagerpruneifrealtimebuildfailover × 不足 | discovered | 2 | DTS-DMS_ONDEMAND-6d30346834, DTS-DMS_ONDEMAND-6bcb754afd |
| buffer_lock_exclusive × redo | discovered | 2 | DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-c36364b1ba |
| construct_hashmap × query_node_reform_info | discovered | 2 | DTS-DMS_ONDEMAND-5d03dacca1, DTS-DMS_ONDEMAND-2267325740 |
| pagemanagerpruneifrealtimebuildfailover × 放下 | discovered | 2 | DTS-DMS_ONDEMAND-6bcb754afd, DTS-DMS_ONDEMAND-4da11ac9fb |
| ss_ondemand_realtime_build_normal × record | discovered | 2 | DTS-DMS_ONDEMAND-edd95fc5bd, DTS-DMS_ONDEMAND-4e9893f926 |
| ondemand_extreme_rto × redo | discovered | 2 | DTS-DMS_ONDEMAND-3355d58398, DTS-DMS_ONDEMAND-47dcde3ed7 |
| pagemanagerpruneifrealtimebuildfailover × failover | discovered | 2 | DTS-DMS_ONDEMAND-f62961f260, DTS-DMS_ONDEMAND-6d30346834 |
| g_ondemandxlogparsememfullvalue × ss_ondemand_realtime_build_normal | discovered | 2 | DTS-DMS_ONDEMAND-edd95fc5bd, DTS-DMS_ONDEMAND-6d30346834 |
| pg_atomic_read_u32 × pg_atomic_read_u64 | discovered | 2 | DTS-DMS_ONDEMAND-4cfcf03287, DTS-DMS_ONDEMAND-f62961f260 |
| nexthtabctrlfree × ondemand_htab_ctrl_t | discovered | 2 | DTS-DMS_ONDEMAND-ec7c7ce04a, DTS-DMS_ONDEMAND-8f1e170229 |
| dmsdrccontext × 内存 | discovered | 2 | DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a |
| redopagemanagerdistributeblockrecord × 复按 | discovered | 2 | DTS-DMS_ONDEMAND-a7ed79f63e, DTS-DMS_ONDEMAND-3d9ec56119 |
| recentglobalxmin × transactionidisnormal | discovered | 2 | DTS-DMS_ONDEMAND-a50d8d4ec1, DTS-DMS_ONDEMAND-5c1506fe3e |
| lwlockheldbymeinmode × redo | discovered | 2 | DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-3355d58398 |
| sscanfetchlocalsnapshottxnrelatedinfo × 两阶 | discovered | 2 | DTS-DMS_ONDEMAND-4800db1bcc, DTS-DMS_ONDEMAND-07d7a0eb5b |
