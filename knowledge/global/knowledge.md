---
type: "GlobalKnowledge"
title: "L1 通用知识（Global）"
description: "全仓生效的本仓私有约束（2 条核心约束）。"
tags:
  - "gaussdb"
  - "tier/l1-global"
timestamp: "2026-12-17T09:45:13+00:00"
schema_version: 1
tier: "L1_global"
last_verified: "ed99bbde53"
content_sha256: "79434237e7b8f5d78e056c28ed2b99494e443a88c42901158ef853a87b0c62f2"
---

# L1 通用知识（Global）

> 全仓生效的本仓私有约束，编码/Review/挖洞默认加载。

## 核心约束（Dev / Review）

### [GLB-001] XLOG_MERGE_RECORD 合并 FPI 必须按 blockid 全量解析与校验
- **路径**：`src/common/backend/utils/adt/vector.cpp, src/gausskernel/storage/access/redo/redo_xlog.cpp, src/gausskernel/storage/access/redo/redo_xlogutils.cpp, src/gausskernel/storage/access/transam/xlog.cpp`
- **符号**：`LogNewpageRange, XLOG_MERGE_RECORD, xlog_fpi_parse_to_block, DoRecordCheck, XLogBlockDataCommonRedo`
- **约束**：LogNewpageRange 用 XLogInsert(RM_XLOG_ID, XLOG_FPI | XLOG_MERGE_RECORD) 生成多页合并 FPI；所有 redo 解析/校验路径必须判断 (XLogRecGetInfo(record) & XLR_INFO_MASK) == XLOG_MERGE_RECORD 并遍历 blockid 1..record->max_block_id（同时保留 XLOG_FULL_PAGE_ORIG_BLOCK_NUM=0），否则极致/按需/并行回放会漏块或误校验。
- **研发检查**：改动 xlog_fpi 解析、DoRecordCheck 或 LogNewpageRange 时，确认所有 redo 模式都按 XLOG_MERGE_RECORD 展开全部 block，而非只处理 cur_block_id。
- **负对照（防误报）**：普通单块 XLOG_FPI 不带 XLOG_MERGE_RECORD，仍走单块 cur_block_id 路径是正确行为，不要强行遍历。
- **见证**：`src/common/backend/utils/adt/vector.cpp:1824 LogNewpageRange`
- **证据**：DTS-DMS_ONDEMAND-41ca29ebd3

### [GLB-002] ENABLE_DMS 下跨节点恢复/失效路径必须走 DMS 适配原语
- **路径**：`src/gausskernel/storage/access/transam/twophase.cpp, src/gausskernel/storage/access/transam/xlogutils.cpp, src/gausskernel/storage/ipc/sinval.cpp, src/common/backend/utils/cache/knl_globalsysdbcache.cpp, src/gausskernel/ddes/adapter/ss_transaction.cpp`
- **符号**：`XlogReadTwoPhaseData, XLogRead, SSXLogReaderAllocate, SS_STANDBY_FAILOVER, recovery_xlog_dir, NotifyGscDropDB, SSSendDropDbMsg, SHAREDINVALDB_ID, SSProcessSharedInvalMsg`
- **约束**：共享存储模式下 2PC 读 XLOG 必须用 SSXLogReaderAllocate 且 SS_STANDBY_FAILOVER 时 XLogRead 从 SSRecoveryInfo.recovery_xlog_dir 取文件；主节点 drop database 必须通过 SSSendDropDbMsg 广播 SHAREDINVALDB_ID（SSSendSharedInvalidMessages 阈值改为 SHAREDINVALDB_ID），备机 SSProcessSharedInvalMsg 收到后调用 NotifyGscDropDB 清 GSC，否则备机缓存不一致或 2PC 卡住。
- **研发检查**：新增/修改恢复期 XLOG 读取或跨节点缓存失效逻辑时，检查 ENABLE_DMS/SS_STANDBY_FAILOVER 分支与 SHAREDINVALDB_ID 广播链路是否成对实现。
- **负对照（防误报）**：非 DMS 构建和普通非 failover 恢复继续使用 XLogReaderAllocate 与 SS_XLOGDIR；EnableGlobalSysCache() 为假时 NotifyGscDropDB 直接返回也正确。
- **见证**：`src/gausskernel/storage/access/transam/twophase.cpp:2179 XlogReadTwoPhaseData`
- **证据**：DTS-DMS_ONDEMAND-4800db1bcc, DTS-DMS_ONDEMAND-211dba76b8
