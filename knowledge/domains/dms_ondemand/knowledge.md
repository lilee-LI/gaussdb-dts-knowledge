---
type: "DomainKnowledge"
title: "L2 责任田知识 · dms_ondemand"
description: "dms_ondemand 责任田知识（4 条约束，4 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/dms_ondemand"
timestamp: "2026-12-23T01:37:03+00:00"
schema_version: 1
tier: "L2_domain"
domain: "dms_ondemand"
last_verified: "ed99bbde53"
content_sha256: "22aa8375a16aec05f69299fb691e4c7dd7de92cdf214865b5c2459ef6fb77e9f"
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
synthesis_meta: {"source": "agent_json:dms_ondemand_v3_playbook.json", "total_evidence": 60, "truncated_count": 0, "used_evidence": 60}
---

# L2 责任田知识 · dms_ondemand

> 精确落到该责任田模块时引用。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [DOM-DMS-003] 按需回放页跳过、Cleanup 锁覆盖范围与页面 Rebuild / 2PC / 快照联动清单
- **模式键**：`dms_reform_failover_lifecycle`
- **路径**：`src/gausskernel/storage/access/redo/redo_xlogutils.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp, src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp, src/gausskernel/ddes/adapter/ss_transaction.cpp`
- **符号**：`OndemandGetCleanupLock, RedoForOndemandExtremeRTOQuery, SSBufRebuildOneDrcInternal, SSGetSnapshotDataFromMaster, SSCanFetchLocalSnapshotTxnRelatedInfo, XlogReadTwoPhaseData`
- **改动触发点**：修改按需回放页面加锁/跳过逻辑、页面 DRC rebuild、备机获取主机快照或资源池化下 2PC 恢复路径时。
- **联动/约束**：页面回放与事务恢复存在 4 处强耦合联动：① SS_IN_ONDEMAND_RECOVERY 下 cleanup 锁必须同时覆盖 heap2 clean、btree vacuum、hash redo 与 ubtree vacuum，且查询触发按需回放应先拿共享锁判 BUF_DIRTY_NEED_FLUSH 与页 LSN、需回放再升级排他锁（跳过时不得误释放锁）；② 页面加载中走 rebuild 必须上报 lsn=SS_MAX_UINT64 与 is_dirty=true，且 parse state 须在统一入口补齐 hasCSN；③ 备机从主机取快照必须正确赋值 u_sess 的 RecentGlobalDataXmin；④ 共享存储 failover/重启的 2PC 预扫描与读 XLOG 必须走 SSXLogReaderAllocate 与 recovery_xlog_dir。
- **自检清单**：改动按需回放锁类型、页 LSN 跳过判断、rebuild 控制信息或 2PC/快照同步时，逐项核对上述 4 处耦合点是否成对覆盖。
- **豁免/边界（防误报）**：普通非按需极致 RTO 的 GetCleanupLock 仅覆盖 heap2/btree 并直接拿排他锁属于既有路径，不应视为缺失 hash/ubtree 分支。
- **历史佐证（仅作示例）**：历史高频踩坑点：按需回放漏适配 cleanup/hash/ubtree 锁、大量线程 pin 同页饿死 cleanup 锁、页面加载中 rebuild 校验失败、主机重启/failover 时 2PC 卡住。
- **见证**：`src/gausskernel/storage/access/redo/redo_xlogutils.cpp:1674 OndemandGetCleanupLock`
- **证据**：DTS-DMS_ONDEMAND-da29dc8618, DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-3355d58398, DTS-DMS_ONDEMAND-5ca19b3391, DTS-DMS_ONDEMAND-5c1506fe3e, DTS-DMS_ONDEMAND-07d7a0eb5b, DTS-DMS_ONDEMAND-4800db1bcc

### [DOM-DMS-004] DMS 跨节点广播/回调注册、状态视图与非按需模式空指针保护清单
- **模式键**：`catalog_metadata_and_cache_sync`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_dms.cpp, src/gausskernel/ddes/adapter/ss_transaction.cpp, src/gausskernel/ddes/adapter/ss_dms_recovery.cpp`
- **符号**：`DmsInitCallback, CBProcessBroadcast, ss_dms_func_init, SSSendSharedInvalidMessages, query_node_reform_info, GetOndemandRecoveryStatus`
- **改动触发点**：新增 DMS 跨节点请求/广播消息类型、新增或修改 reform/按需回放内置状态视图函数时。
- **联动/约束**：新增跨节点通信或监控视图必须成对核对 3 处联动：① 新增 DMS 符号或跨节点请求必须在 ss_dms_func_init、DmsInitCallback 与 CBProcessBroadcast 成对注册，跨节点缓存失效（如 drop database）必须广播到备机清 GSC；② 状态查询视图（query_node_reform_info / GetOndemandRecoveryStatus）必须兼容非按需回放、g_dispatcher 未初始化以及 0 时间/0 字节边界，避免返回乱值或空指针 core；③ 视图列定义 tupdesc 与字段类型（如 INT8）必须与返回值严格对齐。
- **自检清单**：新增跨节点消息时检查发送端/接收端/符号表三处注册；改动内置状态视图时检查非按需模式与 0 值边界保护。
- **豁免/边界（防误报）**：仅在单节点本地读取静态配置的诊断函数无需跨节点广播注册。
- **历史佐证（仅作示例）**：历史高频踩坑点：主机 drop db 备机 GSC 未清理、query_node_reform_info 在实时构建下部分时间字段异常、非按需回放调用状态函数 core。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:2707 DmsInitCallback`
- **证据**：DTS-DMS_ONDEMAND-211dba76b8, DTS-DMS_ONDEMAND-37a0727e6e, DTS-DMS_ONDEMAND-a17d25668d, DTS-DMS_ONDEMAND-5d03dacca1, DTS-DMS_ONDEMAND-2267325740, DTS-DMS_ONDEMAND-4cfcf03287

## 核心状态机与并发/锁序边界

### [DOM-DMS-001] Reform / Failover / Switchover 状态迁移时序、Startup 门控与回调早退边界
- **模式键**：`dms_reform_failover_lifecycle`
- **路径**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp, src/gausskernel/ddes/adapter/ss_reform_common.cpp, src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp, src/gausskernel/process/postmaster/postmaster.cpp`
- **符号**：`CBReformStartNotify, CBReformDoneNotify, CBSwitchoverDemote, SSHandleStartupWhenReformStart, SSWaitStartupExit, SSRecoveryInfo.reform_ckpt_status, SSOndemandRequestPrimaryRedo, SSNeedTerminateRequestPageInReform`
- **改动触发点**：修改资源池化 reform/failover/switchover 回调、checkpoint 门控、startup 进程启停、或备机读主节点 redo/流控广播路径时。
- **联动/约束**：资源池化集群切换必须严格遵守 4 条状态机时序：① 状态写入必须按 IsRecoveryDone → reform_ckpt_status → SSClusterState 顺序，且 SSHandleStartupWhenReformStart 必须在 in_reform=true 之后调用（realtime_build_in_reform 为真时 ServerLoop 禁止重启 startup）；② SS_IN_REFORM 期间，备机读主节点 redo（SSOndemandRequestPrimaryRedo / CBOndemandRedoPageForStandby）与实时构建流控广播必须立即早退返回重试，且节点消息必须校验 srcId 在 SSReformInfo.new_bitmap 内；③ 主备重启/DRC 不可达时的页请求终止条件（SSNeedTerminateRequestPageInReform / DmsCheckBufAccessible）极性严禁取反；④ 降备超时、双集群切换与健康检查必须同步更新 PM 状态机与 CMA 子进程排除计数。
- **自检清单**：审查任意 reform/switchover/failover 改动时，逐项核对状态赋值顺序、in_reform 早退分支、new_bitmap 节点存活校验、DmsCheckBufAccessible 极性与 startup 进程生命周期。
- **豁免/边界（防误报）**：非 ENABLE_DMS 单机或普通正常稳态（SS_PRIMARY_MODE / SS_STANDBY_ONDEMAND_NORMAL）下不走 reform 早退属于预期行为。
- **历史佐证（仅作示例）**：历史高频踩坑点：switchover 时 checkpoint 线程 core、reform 开始时 startup 线程残留导致 core、主机重启期页请求死锁、实时构建流控收到已挂节点消息。
- **见证**：`src/gausskernel/ddes/adapter/ss_dms_callback.cpp:2201 CBReformStartNotify`
- **证据**：DTS-DMS_ONDEMAND-4a73c44359, DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-5219061b2b, DTS-DMS_ONDEMAND-7119d44e32, DTS-DMS_ONDEMAND-0bc08be2ea, DTS-DMS_ONDEMAND-e4b4e9dc36, DTS-DMS_ONDEMAND-8a0af607ab, DTS-DMS_ONDEMAND-c36364b1ba

### [DOM-DMS-002] 按需回放与实时构建的 HashMap / 队列 / Checkpoint / 停机退出生命周期边界
- **模式键**：`dms_reform_failover_lifecycle`
- **路径**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp, src/gausskernel/storage/access/transam/ondemand_extreme_rto/batch_redo.cpp`
- **符号**：`PageManagerRedoParseState, PageManagerPruneIfRealtimeBuildFailover, PRRedoItemHashDestory, WaitPrimaryDoCheckpointAndAllPRTrackEmpty, SPSCBlockingQueueIsFull, PushToWorkerLsn, StopRecoveryWorkers`
- **改动触发点**：修改按需回放或实时构建的 redoItemHash 剪枝/合并、SPSC 队列分发、DDL 同步等待、内存槽位回收或回放线程停机退出路径时。
- **联动/约束**：按需回放/实时构建的高并发管道必须守住 4 条生命周期铁律：① 访问 redoItemHashCtrl->hTab 前必须先执行 PageManagerPruneIfRealtimeBuildFailover（prune 可能替换或销毁哈希表）；② 发送 prune/同步标记前检查 SPSCBlockingQueueIsFull，DDL 同步等待须同时满足 XLByteLE(ddlSyncPtr, ckptRedoPtr) 且 currentHtabBlockNum==0，防止队列满/hashmap 满互锁；③ 销毁哈希表与记录内存必须同步扣减全局内存计数并归还全局空闲槽位；④ 停机/回放结束路径须检查 ReadPageWorkerStop 早退、通过 on_shmem_exit 保证异常退出也上报 LastMarkReached、并重置 pause 状态与防 DmsThreadDeinit 重入加锁。
- **自检清单**：改动实时构建或按需回放管道时，核对 prune-before-access 顺序、队列满保护、内存计数/槽位成对归还以及 worker 异常退出与停机早退分支。
- **豁免/边界（防误报）**：WaitPrimaryDoCheckpointAndAllPRTrackEmpty 不等待 seg queue 为空（支持并发修改）属于刻意设计，不是漏等。
- **历史佐证（仅作示例）**：历史高频踩坑点：DROP TABLE 或 hashmap 满导致按需回放卡死、实时构建内存泄漏与 refcount 不归零、停机时 StopRecoveryWorkers 等待超时或主线程退出双锁重入。
- **见证**：`src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp:1626 PageManagerRedoParseState`
- **证据**：DTS-DMS_ONDEMAND-3d9ec56119, DTS-DMS_ONDEMAND-6bcb754afd, DTS-DMS_ONDEMAND-ec7c7ce04a, DTS-DMS_ONDEMAND-8f1e170229, DTS-DMS_ONDEMAND-4da11ac9fb, DTS-DMS_ONDEMAND-941ba20134, DTS-DMS_ONDEMAND-fd8849bc9e, DTS-DMS_ONDEMAND-cbbf708358

## 高危自测/回归场景清单（Test / Self-Check）

### [TST-DMS-001] ondemand_recovery + realtime_build + DDL(DROP TABLE) + hashmap 满 + failover
- **通道 (`runtime_lane`)**：`shared-storage HA / ondemand`
- **前置条件**：共享存储主备集群开启按需回放与实时构建，调小 ss_ondemand_recovery_mem_size 逼近 prune 阈值。
- **边界构造**：主库持续写入并执行 DROP TABLE 触发 DDL 同步与 hashmap prune，随后触发主节点 failover。
- **判定预言机 (`oracle`)**：不卡在 WaitPrimaryDoCheckpointAndAllPRTrackEmpty / 队列满处，hashmap 正确 prune 且 refcount 归零，failover 后恢复成功无 PANIC。
- **证据**：DTS-DMS_ONDEMAND-3d9ec56119, DTS-DMS_ONDEMAND-6bcb754afd, DTS-DMS_ONDEMAND-4da11ac9fb, DTS-DMS_ONDEMAND-ec7c7ce04a

### [TST-DMS-002] 按需回放 + VACUUM(hash/btree/ubtree) + 并发 page pin + DRC 不可达
- **通道 (`runtime_lane`)**：`shared-storage concurrency`
- **前置条件**：主节点按需回放期间并发备机读，WAL 包含 heap2 clean、btree/hash/ubtree vacuum。
- **边界构造**：多线程同时 pin 同一页面触发 cleanup 锁竞争；模拟 DRC 不可达（!dms_drc_accessible）与主机重启。
- **判定预言机 (`oracle`)**：过期 redo 被安全跳过无 new lsn is less than past lsn；cleanup 锁不饿死；DRC 不可达时快速返回不无限等锁。
- **证据**：DTS-DMS_ONDEMAND-da29dc8618, DTS-DMS_ONDEMAND-00e3773aef, DTS-DMS_ONDEMAND-3355d58398, DTS-DMS_ONDEMAND-0bc08be2ea

### [TST-DMS-003] 实时构建 + switchover/failover + 2PC prepared 事务 + 备机读 + checkpoint
- **通道 (`runtime_lane`)**：`shared-storage HA switchover`
- **前置条件**：存在 prepared 2PC 事务且备机持续读，先后触发 switchover 与 failover，同时与 checkpoint 并发。
- **边界构造**：reform 开始时 startup 仍存活；switchover 降备期间备机发起读请求；failover 后读取 2PC XLOG。
- **判定预言机 (`oracle`)**：无 startup 残留 core、无 checkpoint 线程 core、2PC 事务恢复不卡住、备机读在 reform 后自动重试成功。
- **证据**：DTS-DMS_ONDEMAND-f8c51c94bd, DTS-DMS_ONDEMAND-7119d44e32, DTS-DMS_ONDEMAND-07d7a0eb5b, DTS-DMS_ONDEMAND-4800db1bcc, DTS-DMS_ONDEMAND-4a73c44359, DTS-DMS_ONDEMAND-c36364b1ba

### [TST-DMS-004] DMS 大内存分配 + 非按需模式查询状态视图 + shutdown 停机/CMA failover 清理
- **通道 (`runtime_lane`)**：`shared-storage lifecycle`
- **前置条件**：DRC 申请超过 AllocSizeIsValid 阈值的大内存；集群含 CMA 进程；分别在按需与非按需模式查询状态视图并在回放结束附近发 shutdown。
- **边界构造**：大内存启动；非按需模式调用 query_node_reform_info / get_ondemand_recovery_status；回放期间 shutdown 与无 backend 的 failover 清理。
- **判定预言机 (`oracle`)**：大内存启动成功；状态视图无 core 且 0 值字段合规；停机无双锁重入或等待超时；CMA 不被误判为卡住子进程。
- **证据**：DTS-DMS_ONDEMAND-c8dd02ac48, DTS-DMS_ONDEMAND-ccbe80f44a, DTS-DMS_ONDEMAND-4cfcf03287, DTS-DMS_ONDEMAND-fd8849bc9e, DTS-DMS_ONDEMAND-8e552868a4

## 反直觉禁忌 & 不可动设计（Why-Not / Exclusions）

- **[EXC-DMS-001] CBDoCheckpointImmediately 异步 checkpoint 加固定 sleep 是刻意设计**：实时构建请求主机 checkpoint 刻意不传 CHECKPOINT_WAIT，而是 RequestCheckpoint 后 sleep 并在 ControlFileLock 下读 checkPointCopy.redo，避免长时间占用 MES 资源。
  - **证据**：DTS-DMS_ONDEMAND-7ab22b602c, DTS-DMS_ONDEMAND-47dcde3ed7
- **[EXC-DMS-002] CBInvalidatePage 主机侧忽略 USAGECOUNT 是有意放宽**：主机侧 DRC 回收失效页只要求 REFCOUNT==0 且 BufferTag 匹配，不再要求 USAGECOUNT==0，目的是防止 DRC 满，不是漏判引用。
  - **证据**：DTS-DMS_ONDEMAND-298f2f656c
- **[EXC-DMS-003] DispatchUBTree3/4Record 恒返回 false 是 PCR 暂不支持极致 RTO**：三个 dispatcher 为 RM_UBTREE3_ID/RM_UBTREE4_ID 注册的回调无条件返回 false，属于明确设计边界而非空实现遗漏。
  - **证据**：DTS-DMS_ONDEMAND-6db85b0a50
