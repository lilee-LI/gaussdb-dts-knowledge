---
type: "DomainKnowledge"
title: "L2 责任田知识 · threadpool"
description: "threadpool 责任田知识（6 条约束，5 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/threadpool"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L2_domain"
domain: "threadpool"
last_verified: "ed99bbde53"
content_sha256: "38de66bad424726bb08316f50870115e907e690c3cf4dfca8719922b2c640eff"
evidence_ids:
  - "DTS-THREADPOOL-570ba68b98"
  - "DTS-THREADPOOL-afa989e2d0"
  - "DTS-THREADPOOL-d7416402ae"
  - "DTS-THREADPOOL-ec6f1aa2d5"
  - "DTS-THREADPOOL-a90117c7ff"
  - "DTS-THREADPOOL-f2ece59e68"
  - "DTS-THREADPOOL-5507d96ecd"
  - "DTS-THREADPOOL-37a0727e6e"
  - "DTS-THREADPOOL-88b2c2d648"
  - "DTS-THREADPOOL-46ad779db7"
  - "DTS-THREADPOOL-a5957a205b"
  - "DTS-THREADPOOL-e2bf37ae56"
  - "DTS-THREADPOOL-d2394b6c8a"
  - "DTS-THREADPOOL-38a7680cf9"
  - "DTS-THREADPOOL-d65e447034"
  - "DTS-THREADPOOL-c7a059f94f"
  - "DTS-THREADPOOL-a17d25668d"
  - "DTS-THREADPOOL-294812d0ea"
  - "DTS-THREADPOOL-45d580b699"
  - "DTS-THREADPOOL-936ce37ba4"
  - "DTS-THREADPOOL-cab8b1b673"
  - "DTS-THREADPOOL-4a73c44359"
  - "DTS-THREADPOOL-b649bc8191"
  - "DTS-THREADPOOL-e6fa13aeb0"
  - "DTS-THREADPOOL-5160109b25"
  - "DTS-THREADPOOL-afacd6c03a"
  - "DTS-THREADPOOL-12f4b8ecdd"
  - "DTS-THREADPOOL-f2e9811864"
  - "DTS-THREADPOOL-826fa98ecd"
  - "DTS-THREADPOOL-e0bf2f88f7"
  - "DTS-THREADPOOL-22dff78e78"
  - "DTS-THREADPOOL-f8c51c94bd"
  - "DTS-THREADPOOL-65afd2923a"
  - "DTS-THREADPOOL-57e758a4b2"
  - "DTS-THREADPOOL-8be04df6ab"
  - "DTS-THREADPOOL-078cd82511"
  - "DTS-THREADPOOL-fef6355cec"
  - "DTS-THREADPOOL-d1fae9abb0"
  - "DTS-THREADPOOL-85d03f7285"
  - "DTS-THREADPOOL-591498cde9"
  - "DTS-THREADPOOL-a02d3b37e2"
  - "DTS-THREADPOOL-221fa776b4"
  - "DTS-THREADPOOL-fe1087f453"
  - "DTS-THREADPOOL-edec1b6edd"
  - "DTS-THREADPOOL-cee1cfe056"
  - "DTS-THREADPOOL-656e011efd"
  - "DTS-THREADPOOL-3651349b69"
  - "DTS-THREADPOOL-1bc47d2d91"
  - "DTS-THREADPOOL-e2534061de"
  - "DTS-THREADPOOL-823c7bb891"
  - "DTS-THREADPOOL-47c7468376"
  - "DTS-THREADPOOL-eada31bc13"
  - "DTS-THREADPOOL-584e63c382"
  - "DTS-THREADPOOL-5680cf8431"
  - "DTS-THREADPOOL-88d8d07346"
  - "DTS-THREADPOOL-c1a393d612"
  - "DTS-THREADPOOL-b0a69f6e9f"
  - "DTS-THREADPOOL-4ed1ca2310"
  - "DTS-THREADPOOL-7be67ae4b0"
  - "DTS-THREADPOOL-7df7d95e84"
synthesis_meta: {"duration_ms": 123002, "model_usage": {"deepseek-v4.1-flash[1m]": {"cacheCreationInputTokens": 0, "cacheReadInputTokens": 0, "canonicalModel": "deepseek-v4.1-flash[1m]", "contextWindow": 1000000, "costBasis": "unknown", "costUSD": 0.9496800000000001, "inputTokens": 68081, "maxOutputTokens": 32000, "outputTokens": 24371, "provider": "firstParty", "thinkingTokens": 0, "webSearchRequests": 0}}, "source": "claude_cli", "total_cost_usd": 0.9496800000000001, "usage": {"cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 0}, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "fallback_credit": null, "inference_geo": "", "input_tokens": 68081, "iterations": [], "output_tokens": 24371, "output_tokens_details": {"thinking_tokens": 0}, "server_tool_use": {"web_fetch_requests": 0, "web_search_requests": 0}, "service_tier": "standard", "speed": "standard"}}
---

# L2 责任田知识 · threadpool

> 精确落到该责任田模块时引用。

## 核心约束（Dev / Review）

### [DOM-THRE-001] g_instance 与 t_thrd 新增字段必须同步 knl_*_init 初始化
- **路径**：`src/gausskernel/process/threadpool/knl_instance.cpp, src/gausskernel/process/threadpool/knl_thread.cpp, src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp, src/gausskernel/storage/access/transam/xlog.cpp, src/gausskernel/storage/access/datavec/diskannutils.cpp, src/gausskernel/storage/access/datavec/diskannbuild.cpp, src/gausskernel/storage/replication/pgoutput/pgoutput.cpp`
- **符号**：`knl_instance_init, knl_g_dms_init, knl_g_wal_init, knl_g_rackmem_cleaner_init, diskann_pq_inited, pq_inited, reform_ckpt_status, realtime_build_in_reform, disaster_cluster_promoting, rack_available, inRedoExtendSegment, firstTimeSendConninfo, spq_in_processing, fake_session_cnt`
- **约束**：任意模块向 g_instance 子结构或 t_thrd 增加状态字段时，必须同步在 knl_instance_init/knl_g_dms_init/knl_g_wal_init/knl_g_rackmem_cleaner_init/knl_t_*_init 赋初值；否则共享内存启动或 reform 后会读到随机值，典型如 diskann_pq_inited 误用 pq_inited、rack_available 未置 1、reform_ckpt_status 初值缺失。
- **研发检查**：新增 g_instance/t_thrd 字段时搜索并补齐对应 knl_*_init，复用同名标志时确认语义已拆分而非共享。
- **负对照（防误报）**：由 catalog/控制文件持久化并在读取前显式加载的字段，以及仅在函数内使用的局部栈变量，不在 knl_*_init 初始化约束内。
- **见证**：`src/gausskernel/process/threadpool/knl_instance.cpp:1122 knl_instance_init`
- **证据**：DTS-THREADPOOL-ec6f1aa2d5, DTS-THREADPOOL-5507d96ecd, DTS-THREADPOOL-4a73c44359, DTS-THREADPOOL-a17d25668d, DTS-THREADPOOL-f8c51c94bd, DTS-THREADPOOL-8be04df6ab, DTS-THREADPOOL-65afd2923a, DTS-THREADPOOL-5160109b25, DTS-THREADPOOL-85d03f7285, DTS-THREADPOOL-4ed1ca2310, DTS-THREADPOOL-88d8d07346, DTS-THREADPOOL-fe1087f453, DTS-THREADPOOL-b0a69f6e9f, DTS-THREADPOOL-37a0727e6e

### [DOM-THRE-002] ThreadPoolStream 会话初始化必须带 userset 哈希表与 GUC 同步
- **路径**：`src/gausskernel/process/threadpool/threadpool_stream.cpp, src/gausskernel/process/stream/execStream.cpp, src/common/backend/utils/misc/guc.cpp, src/gausskernel/process/tcop/postgres.cpp`
- **符号**：`ThreadPoolStream::InitStream, InitializeGUCOptions, init_set_user_params_htab, read_nondefault_variables, StartupStreamThread, T_VecModifyTable, sync_guc_variable_namelist`
- **约束**：流执行线程/ThreadPoolStream 建立独立会话时，在 InitializeGUCOptions 后必须调用 init_set_user_params_htab 并读回非默认 GUC，否则带 @ 自定义变量语句在 stream 线程失败；需要跨线程生效的会话 GUC 必须加入 sync_guc_variable_namelist，StartupStreamThread 对 T_VecModifyTable 同样要分配事务号。
- **研发检查**：新增流式/并行执行入口时核对 uservar htab、GUC 同步清单与 ModifyTable/VecModifyTable 的事务号分支。
- **负对照（防误报）**：仅在主会话解析、无需下推到 stream worker 执行或读取的 GUC，不必加入 sync_guc_variable_namelist。
- **见证**：`src/gausskernel/process/threadpool/threadpool_stream.cpp:114 ThreadPoolStream::InitStream`
- **证据**：DTS-THREADPOOL-d65e447034, DTS-THREADPOOL-12f4b8ecdd, DTS-THREADPOOL-d1fae9abb0, DTS-THREADPOOL-46ad779db7, DTS-THREADPOOL-edec1b6edd

### [DOM-THRE-003] GUC 回调需线程安全且正确处理事务与资源
- **路径**：`src/common/backend/utils/misc/guc.cpp, src/common/backend/utils/misc/guc/guc_sql.cpp, src/common/backend/utils/misc/guc/guc_storage.cpp`
- **符号**：`show_tcp_keepalives_idle, show_tcp_user_timeout, assign_shared_preload_libraries, check_shared_preload_libraries, BeginReportingGUCOptions, GUC_NO_RESET, show_behavior_compat_options`
- **约束**：线程池并发会话下 GUC show 回调禁止使用 static 缓冲，须用 t_thrd.buf_cxt；shared_preload_libraries 追加 security_plugin 应在 check 阶段完成且 postmaster 下 IsUnderPostmaster 早退，避免重复 append/内存泄漏；BeginReportingGUCOptions 中 show 回调若触发 SearchSysCache 必须先 start_xact_command/finish_xact_command；事务类 GUC 通过 GUC_NO_RESET 禁止 RESET。
- **研发检查**：新增或修改 GUC check/assign/show 回调时确认无 static 状态、无泄漏、必要时开启事务，并检查 GUC_NO_RESET 语义。
- **负对照（防误报）**：仅 postmaster 阶段读取一次且不随会话变化的 GUC 可使用静态值，不受线程池并发 show 约束。
- **见证**：`src/common/backend/utils/misc/guc.cpp:2924 show_tcp_keepalives_idle`
- **证据**：DTS-THREADPOOL-f2ece59e68, DTS-THREADPOOL-584e63c382, DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-a90117c7ff, DTS-THREADPOOL-d2394b6c8a, DTS-THREADPOOL-88b2c2d648, DTS-THREADPOOL-38a7680cf9, DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-826fa98ecd

### [DOM-THRE-004] SQL 插件锁随线程池线程复用必须清理
- **路径**：`src/gausskernel/process/tcop/postgres.cpp, src/gausskernel/process/threadpool/knl_thread.cpp, src/gausskernel/storage/lmgr/proc.cpp`
- **符号**：`LoadSqlPlugin, holdLoadPluginLock, knl_t_utils_init, ProcKill, g_instance.loadPluginLock, DB_CMPT_B`
- **约束**：LoadSqlPlugin 获取 loadPluginLock[DB_CMPT_B] 前须在线程上下文 holdLoadPluginLock 标记；该标记须在 knl_t_utils_init 清零，并在 PG_CATCH 与 ProcKill 时释放锁，否则 autovacuum 或复用工作线程异常退出后锁永久泄漏。
- **研发检查**：检查所有直接调用 pthread_mutex_lock 的路径是否设置持有标记，并在 PG_CATCH/ProcKill 中释放。
- **负对照（防误报）**：正常路径在 PG_END_TRY 后立即解锁并清除标记的写法是合法的，不属于泄漏。
- **见证**：`src/gausskernel/process/tcop/postgres.cpp:8358 LoadSqlPlugin`
- **证据**：DTS-THREADPOOL-078cd82511

### [DOM-THRE-005] DMS 回调 fake session 池使用运行时计数
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_init.cpp, src/gausskernel/storage/lmgr/proc.cpp, src/gausskernel/process/threadpool/knl_instance.cpp`
- **符号**：`CBGetHandle, SSFakeSessionCxt, fake_session_cnt, quickFetchIndex, NUM_DMS_CALLBACK_PROCS, SetWorkThreadpoolConfig, mes_task_worker_max_cnt`
- **约束**：SSFakeSessionCxt.fake_sessions 实际按 InitProcGlobal 分配数量使用，CBGetHandle 的索引取模与循环上限必须用运行时 fake_session_cnt 而非编译期 NUM_DMS_CALLBACK_PROCS；MES 工作线程池配置须从 thread_pool_attr 字符串解析而非固定取全局默认值。
- **研发检查**：修改 fake session 数组大小或 MES 线程池配置时，同步检查 CBGetHandle 边界与初始化处 fake_session_cnt 赋值。
- **负对照（防误报）**：当 fake_session_cnt 尚未赋值（如非 DMS 模式）路径提前返回的代码不属于越界。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:1141 CBGetHandle`
- **证据**：DTS-THREADPOOL-85d03f7285

### [DOM-THRE-006] IMCStore 行组读锁必须随会话/abort 释放
- **路径**：`src/gausskernel/process/threadpool/knl_session.cpp, src/gausskernel/storage/cstore/cstore_am.cpp, src/gausskernel/storage/htap/imcstore_am.cpp`
- **符号**：`knl_u_imcstore_init, pinnedRowGroups, PinnedRowGroup, UnlockRowGroups, CStoreAbortCU, IMCStore::InitScan, IMCStore::LoadCUDesc`
- **约束**：LoadCUDesc 对 rowgroup 加读锁后必须把 PinnedRowGroup 记入 u_sess->imcstore_ctx.pinnedRowGroups；InitScan、查询取消或 CStoreAbortCU 时必须 UnlockRowGroups 并清空列表，否则 Ctrl-C 或重扫后行组锁残留导致后续扫描卡死。
- **研发检查**：任何加 rowgroup 锁的路径确认有对应 pinned 记录，并在 abort/InitScan/会话结束时统一释放。
- **负对照（防误报）**：Delta 表迭代不持有 rowgroup 锁，不应要求 UnlockRowGroups。
- **见证**：`src/gausskernel/process/threadpool/knl_session.cpp:1615 knl_u_imcstore_init`
- **证据**：DTS-THREADPOOL-b649bc8191, DTS-THREADPOOL-37a0727e6e

## 高危测试配方（Test Agent）

### [TR-THRE-001] threadpool + worker pending 状态机 + GUC show/连接复用
- **通道 (`runtime_lane`)**：`threadpool worker / session control 并发通道`
- **前置条件**：开启 thread_pool；并发短连接与长事务混合；高频 connect/disconnect；同时查询 tcp_keepalives_*、tcp_user_timeout、behavior_compat_options。
- **边界构造**：空闲 worker 被 WakeUpToPendingIfFree 与 WaitNextSession 并发操作；连续 100+ 次重连；tcp_user_timeout 取 0/3600000 边界；behavior_compat_options 重复/多值。
- **判定预言机 (`oracle`)**：不出现运行中 worker 被误标 THREAD_PENDING 或重复调度；无内存持续增长；show 返回当前会话正确值；不 core。
- **证据**：DTS-THREADPOOL-e2534061de, DTS-THREADPOOL-f2ece59e68, DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-584e63c382

### [TR-THRE-002] threadpool + max_stack_depth + 递归查询/PLSQL
- **通道 (`runtime_lane`)**：`threadpool worker 会话复用通道`
- **前置条件**：开启 threadpool；在会话内 SET max_stack_depth 为较小值；执行递归 CTE 或深层调用函数后断开；同 worker 再建新会话。
- **边界构造**：max_stack_depth 取 100/1024/2048 kB；默认会话值与 SET 后值交替；同一 worker 连续服务不同会话。
- **判定预言机 (`oracle`)**：超限会话报 stack depth limit exceeded；新会话恢复默认值且不误报；stack_is_too_deep 使用 u_sess->attr.attr_common.max_stack_depth_bytes。
- **证据**：DTS-THREADPOOL-afa989e2d0

### [TR-THRE-003] threadpool + idle_in_transaction_session_timeout + 事务空闲
- **通道 (`runtime_lane`)**：`ThreadPoolSessControl 定时清理通道`
- **前置条件**：设置 idle_in_transaction_session_timeout=1s；会话 BEGIN 后保持空闲；观察超时关闭与 SHOW 参数值。
- **边界构造**：超时值 0 与 1s；多个并发空闲事务会话；超时触发前后查询当前 GUC 值。
- **判定预言机 (`oracle`)**：空闲超时后会话被关闭，IdleInTransactionSessionTimeoutCount 递增，IdleInTransactionSessionTimeout 仍为 1s 未被覆盖。
- **证据**：DTS-THREADPOOL-936ce37ba4

### [TR-THRE-004] SPQ + userset 变量 + 并行扫描 + snapshot/计划复制
- **通道 (`runtime_lane`)**：`SPQ coordinator / stream worker 通道`
- **前置条件**：USE_SPQ 构建；开启 SPQ；执行含 @ 自定义变量语句、TPC-DS Q45 及带 T_SpqIndexOnlyScan 的查询；主备部署。
- **边界构造**：单块/多块表并行扫描；多语句与游标；带 set uservar 的查询；计划含 T_SpqIndexOnlyScan/T_VecModifyTable。
- **判定预言机 (`oracle`)**：不报 dual channel forward direction failed；主备结果一致；含 uservar 的查询 query_dop 降为 1；取消查询不 core。
- **证据**：DTS-THREADPOOL-edec1b6edd, DTS-THREADPOOL-221fa776b4, DTS-THREADPOOL-cee1cfe056, DTS-THREADPOOL-46ad779db7, DTS-THREADPOOL-656e011efd

### [TR-THRE-005] B compatibility + user@host 认证 + trigger definer gs_dump + GUC reporting
- **通道 (`runtime_lane`)**：`B 兼容数据库连接与 gs_dump 通道`
- **前置条件**：创建 B 兼容库；创建带引号关键字或 user@localhost 用户；分别通过 localhost 与 127.0.0.1 连接；用普通用户创建触发器并 gs_dump。
- **边界构造**：database compatibility 为 'B'/'b'；认证地址 127.0.0.1 与 localhost；enable_dump_trigger_definer 开/关；连接时触发 GUC_REPORT 上报。
- **判定预言机 (`oracle`)**：user@localhost 用户可正常连接；gs_dump 输出包含正确 DEFINER 且 owner 不被改变；连接阶段不 core。
- **证据**：DTS-THREADPOOL-c1a393d612, DTS-THREADPOOL-7df7d95e84, DTS-THREADPOOL-afacd6c03a, DTS-THREADPOOL-88b2c2d648

## 误报豁免（Exclusions）

- **[EXC-THRE-001] 事务类 GUC 禁止 RESET 是设计约束**：transaction_read_only/transaction_deferrable/transaction_isolation 显式设置 GUC_NO_RESET，目的是禁止通过 RESET 或函数内 SET LOCAL 改写当前事务语义；不要把缺少 RESET 能力当成缺陷修复。
  - **证据**：DTS-THREADPOOL-38a7680cf9
- **[EXC-THRE-002] max_stack_depth_bytes 放在 u_sess 是线程池有意设计**：max_stack_depth 需按会话生效，迁移到 u_sess->attr.attr_common 是修复线程池复用下设置未生效的预期结果；不要因为 t_thrd.postgres_cxt 不再保存该值而判定为遗漏。
  - **证据**：DTS-THREADPOOL-afa989e2d0
- **[EXC-THRE-003] shared_preload_libraries 强制追加 security_plugin 及 IsUnderPostmaster 早退**：security_plugin 由系统强制追加，且 postmaster 已在 check 阶段处理，IsUnderPostmaster 时直接返回 true 属于有意避免重复 append；移除 GUC_LIST_QUOTE 是为修复多值重启 core，不是配置解析退化。
  - **证据**：DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-a90117c7ff, DTS-THREADPOOL-d2394b6c8a
