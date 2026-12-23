# 历史 DTS 大数据统计挖掘报告（0 LLM）

- 扫描原始记录：**180** 条（清洗剔除 **21** 条笔误/低级编码/无信号噪声）
- 唯一有效可学 Commit：**154** 条（A 级工单增强：0，B 级 commit_only：154）
- 发现共变耦合文件对：**61** 对 | 高危特性正交组合：**14** 组 | L3 核心大文件候选：**25** 个

## 1. 高频共变耦合文件对（变更联动矩阵统计骨架）

| 文件 A | 文件 B | 共变次数 | P(B\|A) | P(A\|B) | 涉及模块 |
|---|---|---:|---:|---:|---|
| `src/gausskernel/ddes/adapter/ss_dms_callback.cpp` | `src/gausskernel/process/postmaster/postmaster.cpp` | 7 | 29% | 70% | dms_ondemand, threadpool |
| `src/gausskernel/ddes/adapter/ss_dms_callback.cpp` | `src/gausskernel/process/threadpool/knl_instance.cpp` | 7 | 29% | 47% | dms_ondemand, threadpool |
| `src/gausskernel/process/postmaster/postmaster.cpp` | `src/gausskernel/process/threadpool/knl_instance.cpp` | 6 | 60% | 40% | dms_ondemand, threadpool |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp` | `src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp` | 6 | 29% | 55% | dms_ondemand, threadpool |
| `src/gausskernel/process/threadpool/knl_instance.cpp` | `src/gausskernel/storage/access/transam/xlog.cpp` | 6 | 40% | 60% | dms_ondemand, threadpool |
| `src/gausskernel/process/tcop/postgres.cpp` | `src/gausskernel/process/threadpool/knl_session.cpp` | 6 | 67% | 50% | dms_ondemand, tablecmds_ddl, threadpool |
| `src/gausskernel/ddes/adapter/ss_dms_callback.cpp` | `src/gausskernel/storage/access/transam/xlog.cpp` | 5 | 21% | 50% | dms_ondemand, threadpool |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp` | `src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp` | 5 | 62% | 24% | dms_ondemand, threadpool |
| `src/gausskernel/ddes/adapter/ss_reform_common.cpp` | `src/gausskernel/process/threadpool/knl_instance.cpp` | 4 | 57% | 27% | dms_ondemand, threadpool |
| `src/common/backend/utils/adt/ruleutils.cpp` | `src/gausskernel/optimizer/commands/tablecmds.cpp` | 4 | 80% | 12% | tablecmds_ddl, threadpool |
| `src/gausskernel/ddes/adapter/ss_dms_bufmgr.cpp` | `src/gausskernel/storage/buffer/bufmgr.cpp` | 3 | 60% | 50% | dms_ondemand, threadpool |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/batch_redo.cpp` | `src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp` | 3 | 100% | 14% | dms_ondemand, threadpool |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp` | `src/gausskernel/storage/access/transam/ondemand_extreme_rto/xlog_read.cpp` | 3 | 14% | 100% | dms_ondemand, threadpool |
| `src/gausskernel/process/postmaster/postmaster.cpp` | `src/gausskernel/storage/access/transam/xlog.cpp` | 3 | 30% | 30% | dms_ondemand, threadpool |
| `src/gausskernel/ddes/adapter/ss_dms_callback.cpp` | `src/gausskernel/ddes/adapter/ss_reform_common.cpp` | 3 | 12% | 43% | dms_ondemand, threadpool |

## 2. 核心文件雷区热力榜（客观决定 L3 归属）

| 源码文件 | 有效 DTS 数 | 所属模块 | 推荐单建 L3 |
|---|---:|---|---|
| `src/gausskernel/optimizer/commands/tablecmds.cpp` | 34 | tablecmds_ddl | 是 |
| `src/gausskernel/ddes/adapter/ss_dms_callback.cpp` | 24 | dms_ondemand, threadpool | 是 |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/page_redo.cpp` | 21 | dms_ondemand, threadpool | 是 |
| `src/common/backend/utils/misc/guc.cpp` | 19 | threadpool | 是 |
| `src/gausskernel/process/threadpool/knl_instance.cpp` | 15 | dms_ondemand, threadpool | 是 |
| `src/gausskernel/process/threadpool/knl_session.cpp` | 12 | dms_ondemand, threadpool | 是 |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/redo_utils.cpp` | 11 | dms_ondemand | 是 |
| `src/gausskernel/process/postmaster/postmaster.cpp` | 10 | dms_ondemand, threadpool | 是 |
| `src/gausskernel/storage/access/transam/xlog.cpp` | 10 | dms_ondemand, threadpool | 是 |
| `src/gausskernel/process/tcop/postgres.cpp` | 9 | tablecmds_ddl, threadpool | 是 |
| `src/gausskernel/ddes/adapter/ss_transaction.cpp` | 8 | dms_ondemand | 是 |
| `src/gausskernel/storage/access/transam/ondemand_extreme_rto/dispatcher.cpp` | 8 | dms_ondemand, threadpool | 是 |

## 3. 特性 × 特性正交爆雷矩阵（高危自测权威排名）

| 特性维度 A | 特性维度 B | 历史爆雷次数 | 涉及模块 |
|---|---|---:|---|
| `ha:dms_shared_storage` | `runtime:threadpool` | 18 | dms_ondemand, threadpool |
| `ha:reform_failover` | `runtime:threadpool` | 12 | dms_ondemand, threadpool |
| `ha:ondemand_rto` | `runtime:threadpool` | 5 | dms_ondemand, threadpool |
| `ha:dms_shared_storage` | `storage:segment_page` | 5 | dms_ondemand, tablecmds_ddl |
| `compat:B_format` | `runtime:guc_config` | 5 | threadpool |
| `compat:B_format` | `runtime:threadpool` | 5 | threadpool |
| `runtime:threadpool` | `storage:cstore_imcs` | 4 | dms_ondemand, threadpool |
| `runtime:view_catalog` | `storage:cstore_imcs` | 4 | tablecmds_ddl, threadpool |
| `ha:ondemand_rto` | `storage:ustore` | 3 | dms_ondemand |
| `ha:dms_shared_storage` | `storage:partition` | 3 | dms_ondemand, tablecmds_ddl |
| `ha:reform_failover` | `storage:partition` | 3 | dms_ondemand, tablecmds_ddl |
| `runtime:view_catalog` | `storage:partition` | 3 | tablecmds_ddl |
| `compat:B_format` | `runtime:view_catalog` | 3 | tablecmds_ddl, threadpool |
| `compat:B_format` | `runtime:stream_spq` | 3 | threadpool |
