---
type: "DomainKnowledge"
title: "L2 责任田知识 · dms_ondemand"
description: "dms_ondemand 责任田知识（6 条约束，5 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/dms_ondemand"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L2_domain"
domain: "dms_ondemand"
last_verified: "ed99bbde53"
content_sha256: "4d6dd4c1bc0bd9a0e42aca4b5199361360699e26f1bf091aa133f0ecc51965be"
evidence_ids:
  - "DTS-DMS_ONDEMAND-8e552868a4"
  - "DTS-DMS_ONDEMAND-da29dc8618"
  - "DTS-DMS_ONDEMAND-fd8849bc9e"
  - "DTS-DMS_ONDEMAND-0bc08be2ea"
  - "DTS-DMS_ONDEMAND-37a0727e6e"
  - "DTS-DMS_ONDEMAND-c8dd02ac48"
  - "DTS-DMS_ONDEMAND-8a0af607ab"
  - "DTS-DMS_ONDEMAND-6db85b0a50"
  - "DTS-DMS_ONDEMAND-00e3773aef"
  - "DTS-DMS_ONDEMAND-a17d25668d"
  - "DTS-DMS_ONDEMAND-e4b4e9dc36"
  - "DTS-DMS_ONDEMAND-941ba20134"
  - "DTS-DMS_ONDEMAND-bcad338108"
  - "DTS-DMS_ONDEMAND-a7ed79f63e"
  - "DTS-DMS_ONDEMAND-5ca19b3391"
  - "DTS-DMS_ONDEMAND-3d9ec56119"
  - "DTS-DMS_ONDEMAND-41ca29ebd3"
  - "DTS-DMS_ONDEMAND-ccbe80f44a"
  - "DTS-DMS_ONDEMAND-a50d8d4ec1"
  - "DTS-DMS_ONDEMAND-5c1506fe3e"
  - "DTS-DMS_ONDEMAND-4a73c44359"
  - "DTS-DMS_ONDEMAND-5d03dacca1"
  - "DTS-DMS_ONDEMAND-298f2f656c"
  - "DTS-DMS_ONDEMAND-3355d58398"
  - "DTS-DMS_ONDEMAND-2267325740"
  - "DTS-DMS_ONDEMAND-7ab22b602c"
  - "DTS-DMS_ONDEMAND-9eb63989f1"
  - "DTS-DMS_ONDEMAND-4cfcf03287"
  - "DTS-DMS_ONDEMAND-0b3c596e1e"
  - "DTS-DMS_ONDEMAND-c36364b1ba"
  - "DTS-DMS_ONDEMAND-92970291a6"
  - "DTS-DMS_ONDEMAND-cbbf708358"
  - "DTS-DMS_ONDEMAND-4e9893f926"
  - "DTS-DMS_ONDEMAND-edd95fc5bd"
  - "DTS-DMS_ONDEMAND-184c1cb677"
  - "DTS-DMS_ONDEMAND-f62961f260"
  - "DTS-DMS_ONDEMAND-6d30346834"
  - "DTS-DMS_ONDEMAND-47dcde3ed7"
  - "DTS-DMS_ONDEMAND-fdcb6a4089"
  - "DTS-DMS_ONDEMAND-803a046200"
  - "DTS-DMS_ONDEMAND-550d1dfeb2"
  - "DTS-DMS_ONDEMAND-636fd721c7"
  - "DTS-DMS_ONDEMAND-147691ea9c"
  - "DTS-DMS_ONDEMAND-6f391b0d1c"
  - "DTS-DMS_ONDEMAND-211dba76b8"
  - "DTS-DMS_ONDEMAND-7f9df1f2e0"
  - "DTS-DMS_ONDEMAND-e0bf2f88f7"
  - "DTS-DMS_ONDEMAND-5219061b2b"
  - "DTS-DMS_ONDEMAND-07d7a0eb5b"
  - "DTS-DMS_ONDEMAND-ec7c7ce04a"
  - "DTS-DMS_ONDEMAND-8f1e170229"
  - "DTS-DMS_ONDEMAND-6bcb754afd"
  - "DTS-DMS_ONDEMAND-4800db1bcc"
  - "DTS-DMS_ONDEMAND-7ff21cd4b0"
  - "DTS-DMS_ONDEMAND-f8c51c94bd"
  - "DTS-DMS_ONDEMAND-3a1bd80a5b"
  - "DTS-DMS_ONDEMAND-4da11ac9fb"
  - "DTS-DMS_ONDEMAND-7119d44e32"
  - "DTS-DMS_ONDEMAND-e1212c6170"
  - "DTS-DMS_ONDEMAND-b460379918"
synthesis_meta: {"duration_ms": 140604, "model_usage": {"deepseek-v4.1-flash[1m]": {"cacheCreationInputTokens": 0, "cacheReadInputTokens": 0, "canonicalModel": "deepseek-v4.1-flash[1m]", "contextWindow": 1000000, "costBasis": "unknown", "costUSD": 1.133985, "inputTokens": 67667, "maxOutputTokens": 32000, "outputTokens": 31826, "provider": "firstParty", "thinkingTokens": 0, "webSearchRequests": 0}}, "source": "claude_cli", "total_cost_usd": 1.133985, "usage": {"cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 0}, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "fallback_credit": null, "inference_geo": "", "input_tokens": 67667, "iterations": [], "output_tokens": 31826, "output_tokens_details": {"thinking_tokens": 0}, "server_tool_use": {"web_fetch_requests": 0, "web_search_requests": 0}, "service_tier": "standard", "speed": "standard"}}
---

# L2 责任田知识 · dms_ondemand

> 精确落到该责任田模块时引用。

## 核心约束（Dev / Review）

### [DOM-DMS-001] Reform/Failover checkpoint 门控统一使用 reform_ckpt_status 状态机
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/storage/access/transam/xlog.cpp, src/gausskernel/process/threadpool/knl_instance.cpp`
- **符号**：`SSRecoveryInfo.reform_ckpt_status, CBReformSetDmsRole, FailoverStartNotify, CBReformDoneNotify, StartupXLOG, knl_g_dms_init, NOT_ALLOW_CKPT, ALLOW_CKPT, NOT_ACTIVE`
- **约束**：checkpoint 权限由 SSRecoveryInfo.reform_ckpt_status 控制（不再是 failover_ckpt_status）：demote/failover 开始时必须在切换 SSClusterState 前置 NOT_ALLOW_CKPT，顺序为 IsRecoveryDone -> reform_ckpt_status -> SSClusterState；StartupXLOG 对 failover 和 switchover promoting 都要置 ALLOW_CKPT；CBReformDoneNotify 与 knl_g_dms_init 置 NOT_ACTIVE。漏任一转换会导致 switchover 时 checkpoint 线程 core 或死锁。
- **研发检查**：修改 reform/switchover/failover 状态或 checkpoint 门控时，核对三处写入点、内存屏障顺序以及 xlog.cpp 读取方。
- **负对照（防误报）**：正常启动时 NOT_ACTIVE、恢复尚未退出时禁止 checkpoint 是设计行为，不要误报为 checkpoint 卡住。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:1973 SSRecoveryInfo.reform_ckpt_status`
- **证据**：DTS-DMS_ONDEMAND-4a73c44359

### [DOM-DMS-002] 按需回放页跳过、cleanup 锁、DRC 不可达与页面 rebuild 的耦合契约
- **路径**：`src/gausskernel/storage/access/redo/redo_xlogutils.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp, src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp, src/gausskernel/storage/buffer/bufmgr.cpp, src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **符号**：`OndemandGetCleanupLock, IsHashRedo, IsUBTreeVacuum, XLogBlockGetOperatorBuffer, OndemandPageReplayNeedSkip, RedoForOndemandExtremeRTOQuery, BUF_DIRTY_NEED_FLUSH, SSNeedTerminateRequestPageInReform, dms_drc_accessible, SSBufRebuildOneDrcInternal, XLogRecSetBlockCommonState, hasCSN, OndemandRedoReloadXLogRecord`
- **约束**：SS_IN_ONDEMAND_RECOVERY 下 cleanup 锁范围是 heap2 clean、btree vacuum、hash redo（split/move/squeeze/delete/vacuum）与 ubtree vacuum；RedoForOndemandExtremeRTOQuery 先拿共享锁检查 BUF_DIRTY_NEED_FLUSH 与页 LSN，需回放再升级排他锁，跳过时不得释放锁；AmDmsProcess() && !dms_drc_accessible(DRC_RES_PAGE_TYPE) && in_ondemand_redo 时 ReadBuffer_common/SSNeedTerminateRequestPageInReform 必须直接返回 InvalidBuffer/true；页面加载中 rebuild 的 ctrl_info 要上报 lsn=SS_MAX_UINT64、is_dirty=true；hasCSN 必须在 XLogRecSetBlockCommonState 统一设置，否则重载记录会报 can not find target block-record。
- **研发检查**：改动按需回放加锁、跳过判断、DRC 访问或 parse state 构造时，逐项核对 cleanup 类型、共享锁到排他锁升级、DRC 不可达早退、rebuild 脏页标记与 hasCSN 赋值位置。
- **负对照（防误报）**：普通极致 RTO 的 GetCleanupLock 只覆盖 heap2/btree 并直接拿排他锁是既有路径，不属于缺失 hash/ubtree 处理。
- **见证**：`src/gausskernel/storage/access/redo/redo_xlogutils.cpp:1674 OndemandGetCleanupLock`
- **证据**：DTS-DMS_ONDEMAND-da29dc8618, DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-0bc08be2ea, DTS-DMS_ONDEMAND-3355d58398, DTS-DMS_ONDEMAND-5ca19b3391, DTS-DMS_ONDEMAND-803a046200

### [DOM-DMS-003] 实时构建 hashmap/队列/记录内存生命周期与 checkpoint 交互
- **路径**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/batch_redo.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/spsc_blocking_queue.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp, src/gausskernel/ddes/adapter/ss_dms_callback.cpp`
- **符号**：`PageManagerRedoParseState, PageManagerPruneIfRealtimeBuildFailover, WaitPrimaryDoCheckpointAndAllPRTrackEmpty, OndemandGlobalXLogMemReleaseIfNeed, HashMapManagerMain, SPSCBlockingQueueIsFull, PRRedoItemHashDestory, FreeRedoItem, TrxnManagerPruneIfQueueFullInRealtimeBuild, OnDemandNotifyHashMapPruneIfNeed, IsOndemandExtremeRtoMode, RedoPageManageWaitPrevRecordDispatchFinish, WaitTrxnRedoManagerQueueSync, CBDoCheckpointImmediately, checkPointCopy.redo`
- **约束**：PageManagerRedoParseState 必须先执行 PageManagerPruneIfRealtimeBuildFailover 再取 redoItemHashCtrl->hTab（prune 可能替换/释放该表）；发 prune mark 前用 SPSCBlockingQueueIsFull 防止卡死；OndemandGlobalXLogMemReleaseIfNeed 必须由 HashMapManagerMain 周期调用；DDL 同步等待需 XLByteLE(ddlSyncPtr, ckptRedoPtr) 且 currentHtabBlockNum==0；释放 hashmap/recordbuf 必须走 PRRedoItemHashDestory/pfree 并扣减 curItemRecordBufMemSize；OnDemandNotifyHashMapPruneIfNeed 仅在 IsOndemandExtremeRtoMode 下调用；RedoPageManageWaitPrevRecordDispatchFinish 在 parsestate==NULL 时等待 trxn 队列排空；CBDoCheckpointImmediately 需在 ControlFileLock 下读取 checkPointCopy.redo。
- **研发检查**：修改实时构建 prune/合并/队列满/failover 处理时，检查 prune-before-access 顺序、队列满保护、内存计数回收、DDL 同步双条件及 checkpoint redo 字段与锁。
- **负对照（防误报）**：WaitPrimaryDoCheckpointAndAllPRTrackEmpty 不等待 seg queue 为空是刻意的（seg queue 支持并发修改），不是漏等。
- **见证**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp:1626 PageManagerRedoParseState`
- **证据**：DTS-DMS_ONDEMAND-9eb63989f1, DTS-DMS_ONDEMAND-0b3c596e1e, DTS-DMS_ONDEMAND-f62961f260, DTS-DMS_ONDEMAND-6d30346834, DTS-DMS_ONDEMAND-184c1cb677, DTS-DMS_ONDEMAND-4e9893f926, DTS-DMS_ONDEMAND-edd95fc5bd, DTS-DMS_ONDEMAND-fdcb6a4089, DTS-DMS_ONDEMAND-6bcb754afd, DTS-DMS_ONDEMAND-ec7c7ce04a, DTS-DMS_ONDEMAND-8f1e170229, DTS-DMS_ONDEMAND-3a1bd80a5b, DTS-DMS_ONDEMAND-4da11ac9fb, DTS-DMS_ONDEMAND-a7ed79f63e, DTS-DMS_ONDEMAND-3d9ec56119, DTS-DMS_ONDEMAND-e1212c6170, DTS-DMS_ONDEMAND-47dcde3ed7, DTS-DMS_ONDEMAND-7ab22b602c

### [DOM-DMS-004] Reform 回调顺序、广播/回调表注册与 DMS 分配器绑定
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_reform_common.cpp, src/gausskernel/process/postmaster/postmaster.cpp, src/gausskernel/process/threadpool/knl_instance.cpp, src/gausskernel/ddes/adapter/ss_dms.cpp`
- **符号**：`CBReformStartNotify, SSHandleStartupWhenReformStart, SSWaitStartupExit, ServerLoop, CBReformDoneNotify, CBReformHealthCheck, DMS_REFORM_STEP_RECOVERY_OPENGAUSS, DmsInitCallback, CBDrcMemAlloc, CBDrcMemFree, CBDMSMemAlloc, CBDMSMemFree, ss_dms_func_init, dms_request_imcstore_delta, CBProcessBroadcast, CBGetIMCStoreDelta, realtime_build_in_reform, SSDisasterBroadcastIsExtremeRedo, SSInitReformerControlPages, exrto_list_stable, SSHandleReformFailDuringDemote, switchover_demote_failure_signal_handled`
- **约束**：SSHandleStartupWhenReformStart(rs_cxt) 必须在 reform_info->in_reform=true 之后调用；switchover 时非 reformer 且开启实时构建要停 startup，SS_IN_ONDEMAND_RECOVERY 或实时构建未关闭则保留 startup，ServerLoop 在 realtime_build_in_reform 为真时不得重启 startup；CBReformDoneNotify 在 PM_WAIT_REFORM 或 failover 备机 PM_WAIT_BACKENDS 时置 PM_RUN，双集群完成时广播 is_extreme_redo，SSInitReformerControlPages 不重置 exrto_list_stable；CBReformHealthCheck 必须匹配 DMS_REFORM_STEP_RECOVERY_OPENGAUSS；DmsInitCallback 将 dms_malloc_prot/dms_free_prot 绑定到 CBDrcMemAlloc/CBDrcMemFree（大内存走 palloc_huge），不得绑定 CBDMSMemAlloc；新增跨节点请求（如 IMCStore delta）必须在 ss_dms_func_init 加载符号并在 CBProcessBroadcast/DmsInitCallback 正确注册或移除广播分支；demote 超时要发 PM 信号等待 switchover_demote_failure_signal_handled。
- **研发检查**：修改 reform 回调、广播/符号表、DMS 初始化或 demote 失败处理时，核对调用先后、startup 重启门控、健康检查枚举、分配器函数配对及跨节点消息注册完整性。
- **负对照（防误报）**：USE_ASSERT_CHECKING 下 SSWaitStartupExit 不执行 RTO 超时强退是有意的调试行为，不是死循环缺陷。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:2201 CBReformStartNotify`
- **证据**：DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-5219061b2b, DTS-DMS_ONDEMAND-7119d44e32, DTS-DMS_ONDEMAND-636fd721c7, DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a, DTS-DMS_ONDEMAND-bcad338108, DTS-DMS_ONDEMAND-7ff21cd4b0, DTS-DMS_ONDEMAND-37a0727e6e, DTS-DMS_ONDEMAND-a17d25668d, DTS-DMS_ONDEMAND-e0bf2f88f7

### [DOM-DMS-005] 备机读主节点 redo、实时构建流控与 failover 在 reform 期的早退契约
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp, src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_transaction.cpp, src/gausskernel/ddes/adapter/ss_reform_common.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp`
- **符号**：`SSOndemandRequestPrimaryRedo, CBOndemandRedoPageForStandby, SS_IN_REFORM, ONDEMAND_REDO_FAIL, SSNeedTerminateRequestPageInReform, SSNeedTerminateRequestPageInPrimaryRestart, DmsCheckBufAccessible, SSGetStandbyRealtimeBuildPtr, SSReformInfo.new_bitmap, SSBroadcastRealtimeBuildLogCtrlEnable, OndemandRealtimeBuildHandleFailover, InitSync, pendingOps, ss_failover_dw_init`
- **约束**：SS_IN_REFORM 期间 SSOndemandRequestPrimaryRedo 必须返回 false、CBOndemandRedoPageForStandby 必须返回 ONDEMAND_REDO_FAIL 让备机读在 reform 后重试，避免主节点死锁；SSNeedTerminateRequestPageInPrimaryRestart 必须在 DmsCheckBufAccessible() 为真时终止请求（极性不能取反）；SSGetStandbyRealtimeBuildPtr 必须校验 srcId 在 SSReformInfo.new_bitmap 中，SSBroadcastRealtimeBuildLogCtrlEnable(true) 在 SS_IN_REFORM 时直接返回；OndemandRealtimeBuildHandleFailover 在 pendingOps==NULL 时先 InitSync 再 ss_failover_dw_init。
- **研发检查**：修改备机读请求、realtime build 指针消息或 failover 初始化时，检查 SS_IN_REFORM 早退、bitmap 校验、DmsCheckBufAccessible 极性与 pendingOps 分支。
- **负对照（防误报）**：SS_STANDBY_ONDEMAND_NORMAL 或 SS_PRIMARY_MODE 下 SSOndemandRequestPrimaryRedo 返回 true 是正常路径，不是漏判 reform。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp:537 SSOndemandRequestPrimaryRedo`
- **证据**：DTS-DMS_ONDEMAND-c36364b1ba, DTS-DMS_ONDEMAND-8a0af607ab, DTS-DMS_ONDEMAND-0bc08be2ea, DTS-DMS_ONDEMAND-e4b4e9dc36, DTS-DMS_ONDEMAND-b460379918

### [DOM-DMS-006] 按需回放退出、状态视图与 failover 清理的停机安全契约
- **路径**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp, src/gausskernel/storage/access/transam/extreme_rto/page_redo.cpp, src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp, src/gausskernel/process/postmaster/postmaster.cpp`
- **符号**：`PushToWorkerLsn, ReadPageWorkerStop, LastMarkReachedBeforePageRedoExit, ParallelRedoThreadMain, StopRecoveryWorkers, ondemand_recovery_pause_status, DmsThreadDeinit, ThreadExitCXX, GetOndemandRecoveryStatus, SSCountAndPrintChildren, FailoverCleanBackends, CurCMAProcCount, no_backend_left, failover_to_job`
- **约束**：PushToWorkerLsn 在 ReadPageWorkerStop() 为真时必须先 return 不调用 SendLsnForwarder；page redo worker 必须通过 on_shmem_exit(LastMarkReachedBeforePageRedoExit) 保证异常退出也标记 LastMarkReached；StopRecoveryWorkers 要重置 ondemand_recovery_pause_status=NOT_PAUSE；DmsThreadDeinit 用 PG_TRY/PG_CATCH 兜底 ThreadExitCXX 防重复加锁；GetOndemandRecoveryStatus 仅在按需回放中读取 dispatcher 原子量，否则填 0；SSCountAndPrintChildren 要扣除 CurCMAProcCount 个 CMA 进程；FailoverCleanBackends 在 backendNum==0 && StatementPID==0 持续 60s 后置 no_backend_left/failover_to_job 提前结束。
- **研发检查**：修改恢复退出、状态查询或 failover 清理逻辑时，检查 stop 标志早退、shmem_exit 注册、pause 状态复位、dispatcher 空指针保护、CMA 计数排除与 60s 提前完成条件。
- **负对照（防误报）**：FailoverCleanBackends 在仍有 backend 或 StatementPID 非 0 时继续等到 1200s 是预期行为，不应提前退出。
- **见证**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp:2809 PushToWorkerLsn`
- **证据**：DTS-DMS_ONDEMAND-941ba20134, DTS-DMS_ONDEMAND-cbbf708358, DTS-DMS_ONDEMAND-92970291a6, DTS-DMS_ONDEMAND-fd8849bc9e, DTS-DMS_ONDEMAND-4cfcf03287, DTS-DMS_ONDEMAND-8e552868a4

## 高危测试配方（Test Agent）

### [TR-DMS-001] ondemand_recovery + realtime_build + DDL(drop table) + hashmap_full + failover
- **通道 (`runtime_lane`)**：`共享存储主备集群，开启按需回放与实时构建，主库持续写入并执行 DROP TABLE`
- **前置条件**：备机处于 BUILD_NORMAL；调小 ss_ondemand_recovery_mem_size 使 redoItemHash 达到 g_ondemandXLogParseMemFullValue；触发 prune 后执行 DROP TABLE，再触发主节点 failover。
- **边界构造**：ss_ondemand_recovery_mem_size 接近最小值；parseManager.memctl.usedblknum 在阈值附近；batch 队列接近 SPSCBlockingQueueIsFull；DDL sync LSN 与 ckptRedoPtr 相等/略小；trxn queue 满。
- **判定预言机 (`oracle`)**：不卡在 WaitPrimaryDoCheckpointAndAllPRTrackEmpty/StartSendMarkToBatchRedo/DispatchXactRecord；hashmap 被 prune 且 refcount 归零；无 can not find target block-record PANIC；failover 后恢复成功。
- **证据**：DTS-DMS_ONDEMAND-3d9ec56119, DTS-DMS_ONDEMAND-9eb63989f1, DTS-DMS_ONDEMAND-f62961f260, DTS-DMS_ONDEMAND-4da11ac9fb, DTS-DMS_ONDEMAND-fdcb6a4089, DTS-DMS_ONDEMAND-0b3c596e1e, DTS-DMS_ONDEMAND-6d30346834, DTS-DMS_ONDEMAND-edd95fc5bd

### [TR-DMS-002] ondemand_recovery + VACUUM(hash/btree/ubtree) + heap2 clean + BUF_DIRTY_NEED_FLUSH + concurrent page pin
- **通道 (`runtime_lane`)**：`主节点按需回放期间并发备机读，WAL 含 XLOG_BTREE_VACUUM、XLOG_HASH_*、XLOG_UBTREE_VACUUM 与 heap2 clean`
- **前置条件**：目标页已驻留且 BUF_DIRTY_NEED_FLUSH 置位，页 LSN 不小于对应 xlog LSN；多线程 pin 同一页面同时请求 cleanup 锁；另测 DRC 不可达且 in_ondemand_redo 场景。
- **边界构造**：xlogLsn == pageLsn 与 xlogLsn < pageLsn；BUF_DIRTY_NEED_FLUSH 开/关；cleanup 锁竞争；dms_drc_accessible(DRC_RES_PAGE_TYPE) 为假。
- **判定预言机 (`oracle`)**：OndemandGetCleanupLock 对 heap2 clean/btree vacuum/hash redo/ubtree vacuum 均返回 true；过期 redo 被跳过且无 new lsn is less than past lsn；cleanup 锁不饿死不超时；DRC 不可达时 ReadBuffer_common 返回 InvalidBuffer 而非无限等待。
- **证据**：DTS-DMS_ONDEMAND-da29dc8618, DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-3355d58398, DTS-DMS_ONDEMAND-0bc08be2ea

### [TR-DMS-003] ondemand_realtime_build + switchover/failover + 2PC prepared xact + standby read + checkpoint
- **通道 (`runtime_lane`)**：`共享存储主备集群，开启按需回放与实时构建，存在 prepared 事务并持续备机读`
- **前置条件**：实时构建启用；存在 prepared 2PC 事务；备机读触发主节点 redo；先后执行 switchover 与 failover；期间 checkpoint 与 reform 并发。
- **边界构造**：reform 开始时 startup 仍存活；switchover 时 gxact->inredo 为 false；CBOndemandRedoPageForStandby 遇到 SS_IN_REFORM；reform_ckpt_status 各状态转换；SS_STANDBY_FAILOVER 下读 recovery_xlog_dir。
- **判定预言机 (`oracle`)**：SSHandleStartupWhenReformStart/SSWaitStartupExit/2PC 恢复无 core 或卡住；prepared 事务正确恢复；备机读返回 ONDEMAND_REDO_FAIL 后重试成功而非死锁；checkpoint 线程在状态切换期间安全。
- **证据**：DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-5219061b2b, DTS-DMS_ONDEMAND-7119d44e32, DTS-DMS_ONDEMAND-07d7a0eb5b, DTS-DMS_ONDEMAND-4800db1bcc, DTS-DMS_ONDEMAND-c36364b1ba, DTS-DMS_ONDEMAND-4a73c44359

### [TR-DMS-004] DMS large allocation + query_node_reform_info + get_ondemand_recovery_status + non-ondemand mode
- **通道 (`runtime_lane`)**：`DMS 启动阶段申请大块 DRC 内存；SQL 查询状态视图分别覆盖按需回放中与非按需回放`
- **前置条件**：请求 size 超过 AllocSizeIsValid 阈值；在非按需回放状态调用 get_ondemand_recovery_status；query_node_reform_info 在 redo_start_time/redo_end_time/redo_total_bytes/construct_hashmap 为 0 时调用。
- **边界构造**：size 位于 AllocSizeIsValid 边界；g_dispatcher 未初始化/非按需回放；时间字段为 0；redo_start_time > redo_end_time；record_item_num=0。
- **判定预言机 (`oracle`)**：DMS 启动不因分配失败 FATAL；get_ondemand_recovery_status 返回 0 值且不 core；query_node_reform_info 对 0 时间/字节返回 NULL、xlog_total_bytes 为 INT8，列数一致。
- **证据**：DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a, DTS-DMS_ONDEMAND-4cfcf03287, DTS-DMS_ONDEMAND-2267325740, DTS-DMS_ONDEMAND-5d03dacca1, DTS-DMS_ONDEMAND-4e9893f926

### [TR-DMS-005] ondemand_recovery + shutdown during redo + failover cleanup + reform health check
- **通道 (`runtime_lane`)**：`主节点按需回放期间在回放结束附近发送 shutdown；另触发带 CMA 进程的 failover 并观察 reform 健康检查`
- **前置条件**：page redo workers 活跃；shutdown 请求发生在正常回放结束附近；集群存在 CMA 进程；failover 时 backend 正在退出。
- **边界构造**：PushToWorkerLsn 时 ReadPageWorkerStop() 为真；FailoverCleanBackends 中 backendNum==0 且 StatementPID==0 持续 60s；CBReformHealthCheck 处于 DMS_REFORM_STEP_RECOVERY_OPENGAUSS；DmsThreadDeinit 异常路径。
- **判定预言机 (`oracle`)**：无 StopRecoveryWorkers wait too long 或重复进入锁；worker 退出时 LastMarkReached 被调用；无 backend 时 FailoverCleanBackends 提前置 no_backend_left/failover_to_job；健康检查能上报 recovery 进度；CMA 进程不计为卡住子进程。
- **证据**：DTS-DMS_ONDEMAND-cbbf708358, DTS-DMS_ONDEMAND-941ba20134, DTS-DMS_ONDEMAND-fd8849bc9e, DTS-DMS_ONDEMAND-8e552868a4, DTS-DMS_ONDEMAND-bcad338108

## 误报豁免（Exclusions）

- **[EXC-DMS-001] CBDoCheckpointImmediately 异步 checkpoint 加固定 sleep 是刻意设计**：实时构建请求主机 checkpoint 时故意不传 CHECKPOINT_WAIT，而是 RequestCheckpoint(CHECKPOINT_IMMEDIATE) 后 sleep 并在 ControlFileLock 下读取 checkPointCopy.redo，以避免长时间占用 MES 资源；这不是遗漏等待。
  - **证据**：DTS-DMS_ONDEMAND-7ab22b602c, DTS-DMS_ONDEMAND-47dcde3ed7
- **[EXC-DMS-002] CBInvalidatePage 主机侧忽略 USAGECOUNT 是有意放宽**：主机侧 DRC 回收失效页面时只要求 REFCOUNT==0 且 BufferTag 匹配，不再要求 USAGECOUNT==0，目的是允许 usecount 非 0 的页面被回收，避免 DRC 满；这不是漏判引用。
  - **证据**：DTS-DMS_ONDEMAND-298f2f656c
- **[EXC-DMS-003] DispatchUBTree3/4Record 恒返回 false 是 PCR 暂不支持极致 RTO**：三个 dispatcher 的 g_dispatchTable 为 RM_UBTREE3_ID/RM_UBTREE4_ID 注册的 DispatchUBTree3Record/DispatchUBTree4Record 无条件返回 false，是明确注释的 PCR 暂不支持极致/按需/并行 RTO，不是空实现遗漏。
  - **证据**：DTS-DMS_ONDEMAND-6db85b0a50
