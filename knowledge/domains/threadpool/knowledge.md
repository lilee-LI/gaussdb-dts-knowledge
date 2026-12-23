---
type: "DomainKnowledge"
title: "L2 责任田知识 · threadpool"
description: "threadpool 责任田知识（3 条约束，3 条测试配方，3 条误报豁免）。"
tags:
  - "gaussdb"
  - "tier/l2-domain"
  - "domain/threadpool"
timestamp: "2026-12-23T01:37:03+00:00"
schema_version: 1
tier: "L2_domain"
domain: "threadpool"
last_verified: "ed99bbde53"
content_sha256: "af658d03ce1db15d0b3f1d92f0bf7217e5aec1baeb59463eb2c8d2895b2d2a4f"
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
synthesis_meta: {"source": "agent_json:threadpool_v3_playbook.json", "total_evidence": 60, "truncated_count": 0, "used_evidence": 60}
---

# L2 责任田知识 · threadpool

> 精确落到该责任田模块时引用。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [DOM-THRE-001] 新增 g_instance / t_thrd / u_sess 上下文字段的初始化与会话复用联动清单
- **模式键**：`knl_context_init_and_session_isolation`
- **路径**：`src/gausskernel/process/threadpool/knl_instance.cpp, src/gausskernel/process/threadpool/knl_thread.cpp, src/gausskernel/process/threadpool/knl_session.cpp, src/gausskernel/process/threadpool/threadpool_stream.cpp`
- **符号**：`knl_instance_init, knl_g_dms_init, knl_g_rackmem_cleaner_init, knl_session_init, knl_u_imcstore_init, ThreadPoolStream::InitStream`
- **改动触发点**：向 g_instance、t_thrd、u_sess 新增状态字段，或新增流式/并行执行线程（ThreadPoolStream/SPQ）会话入口时。
- **联动/约束**：线程池模式下同一工作线程会连续服务不同会话，任何新增上下文成员必须完成 3 处联动：① 在对应的 knl_instance_init / knl_t_*_init / knl_session_init 显式赋初值（禁止复用旧标志位代替新语义）；② 区分会话级与线程级归属——需要按会话隔离的参数/状态必须放 u_sess 而非 t_thrd，避免跨会话污染；③ 独立流/并行线程建立会话时，在 InitializeGUCOptions 后必须同步初始化 uservar 哈希表（init_set_user_params_htab）、读回非默认 GUC（需跨线程生效的加入 sync_guc_variable_namelist），并对 VecModifyTable 等写算子分配事务号。
- **自检清单**：新增任意 g_instance/t_thrd/u_sess 字段或流线程入口时，逐项核对 knl_*_init 初值、跨会话清理边界以及 sync_guc_variable_namelist / uservar htab 同步。
- **豁免/边界（防误报）**：仅在函数内部使用的栈局部变量，或由控制文件/系统表在读取前显式加载覆盖的持久化字段，无需加入 knl_*_init。
- **历史佐证（仅作示例）**：历史高频踩坑点：knl_instance_init 漏初始化 diskann_pq_inited/rack_available、max_stack_depth 放 t_thrd 导致线程池复用失效、ThreadPoolStream::InitStream 漏 init_set_user_params_htab 导致 SMP 下 @ 变量失败。
- **见证**：`src/gausskernel/process/threadpool/knl_instance.cpp:1122 knl_instance_init`
- **证据**：DTS-THREADPOOL-ec6f1aa2d5, DTS-THREADPOOL-5507d96ecd, DTS-THREADPOOL-afa989e2d0, DTS-THREADPOOL-d65e447034, DTS-THREADPOOL-12f4b8ecdd, DTS-THREADPOOL-46ad779db7

### [DOM-THRE-002] 新增/修改 GUC 校验、赋值与上报回调的线程安全与事务边界清单
- **模式键**：`guc_callback_and_config_safety`
- **路径**：`src/common/backend/utils/misc/guc.cpp, src/common/backend/utils/misc/guc/guc_sql.cpp, src/common/backend/utils/misc/guc/guc_storage.cpp`
- **符号**：`set_config_option, InitConfigureNamesString, InitConfigureNamesBool, BeginReportingGUCOptions, show_tcp_keepalives_idle, GUC_NO_RESET`
- **改动触发点**：新增或修改 GUC 参数的 check/assign/show 回调、GUC_REPORT 上报路径、或 B/D 兼容选项与自定义变量（@var）存储逻辑时。
- **联动/约束**：线程池多会话并发下修改 GUC 必须守住 4 条边界：① show 回调严禁使用 static 缓冲区，必须使用线程局部 t_thrd.buf_cxt，且反复重连/重复设置不得泄漏动态内存；② BeginReportingGUCOptions 等连接阶段上报回调若内部触发 SearchSysCache，必须显式包裹 start_xact_command / finish_xact_command；③ 事务语义类参数须标记 GUC_NO_RESET 防止被 RESET/SET LOCAL 破坏；④ 兼容模式选项与 @ 用户变量存储须核对空值、多值引号解析及内存上下文回收。
- **自检清单**：审查 GUC 回调时检查是否存在 static 局部缓冲、未配对的内存分配、连接阶段无事务上下文查 syscache，以及是否遗漏 GUC_NO_RESET。
- **豁免/边界（防误报）**：仅在 postmaster 启动阶段单线程读取一次、运行期不可变的只读配置不受线程池并发 show 约束。
- **历史佐证（仅作示例）**：历史高频踩坑点：BeginReportingGUCOptions 上报 b_format_behavior_compat_options 触发无事务 core、gsql 反复重连/用户变量存储内存泄漏、shared_preload_libraries 多值重启 core。
- **见证**：`src/common/backend/utils/misc/guc.cpp:8095 set_config_option`
- **证据**：DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-f2ece59e68, DTS-THREADPOOL-88b2c2d648, DTS-THREADPOOL-d2394b6c8a, DTS-THREADPOOL-38a7680cf9, DTS-THREADPOOL-45d580b699, DTS-THREADPOOL-cab8b1b673

## 核心状态机与并发/锁序边界

### [DOM-THRE-003] 线程池会话复用与异常中断（Ctrl-C / PG_CATCH / ProcKill）下的锁与资源清理边界
- **模式键**：`lock_and_resource_cleanup_on_exit`
- **路径**：`src/gausskernel/process/threadpool/knl_session.cpp, src/gausskernel/process/threadpool/knl_thread.cpp, src/gausskernel/storage/cstore/cstore_am.cpp, src/gausskernel/process/tcop/postgres.cpp`
- **符号**：`knl_u_imcstore_init, UnlockRowGroups, CStoreAbortCU, LoadSqlPlugin, ProcKill, errfinish`
- **改动触发点**：在线程池工作线程上获取行组锁、插件互斥锁或绑定会话级临时状态，且存在查询取消、异常跳转或会话切换路径时。
- **联动/约束**：线程池线程不会随单次查询或会话退出而销毁，任何跨函数持有的锁或状态必须显式挂接到线程/会话级追踪表（如 u_sess->imcstore_ctx.pinnedRowGroups 或线程级持锁标记），并在 PG_CATCH、查询 abort/Ctrl-C、重扫 InitScan 与 ProcKill 路径上成对释放与清零，否则异常退出后锁或状态残留会阻塞后续复用该线程的全部会话。
- **自检清单**：对所有非局部加锁与会话级标志，逐条追踪正常返回、PG_CATCH、Ctrl-C abort 与会话切换四条退出路径，确认均已成对释放并清零。
- **豁免/边界（防误报）**：仅在单函数栈内加锁并在所有 return 前立即解锁的短临界区，或由 ResourceOwner 自动回收的标准 LWLock，无需额外挂接会话清理表。
- **历史佐证（仅作示例）**：历史高频踩坑点：IMCStore 行组读锁在 Ctrl-C 后未走 CStoreAbortCU/UnlockRowGroups 释放导致后续扫描卡死、LoadSqlPlugin 持锁异常退出未清理、UserVar 异常路径标志未复位。
- **见证**：`src/gausskernel/process/threadpool/knl_session.cpp:1615 knl_u_imcstore_init`
- **证据**：DTS-THREADPOOL-b649bc8191, DTS-THREADPOOL-37a0727e6e, DTS-THREADPOOL-078cd82511, DTS-THREADPOOL-46ad779db7

## 高危自测/回归场景清单（Test / Self-Check）

### [TST-THRE-001] threadpool 连接复用 + 高频重连 + GUC show/set + 用户自定义变量(@var)
- **通道 (`runtime_lane`)**：`threadpool concurrency`
- **前置条件**：开启 enable_thread_pool；并发执行高频短连接重连、tcp_keepalives_*/behavior_compat_options 查询与 @ 自定义变量赋值。
- **边界构造**：100+ 次连续重连；交替 SET/SHOW 不同会话的 max_stack_depth 与兼容选项；异常中断后同一 worker 承接新会话。
- **判定预言机 (`oracle`)**：无内存持续增长，会话间 max_stack_depth 与用户变量完全隔离，无 core 或 worker 状态卡死。
- **证据**：DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-afa989e2d0, DTS-THREADPOOL-f2ece59e68, DTS-THREADPOOL-45d580b699, DTS-THREADPOOL-cab8b1b673

### [TST-THRE-002] SMP/SPQ 并行流线程 + userset 变量 + cstore/VecModifyTable + Ctrl-C 取消
- **通道 (`runtime_lane`)**：`stream / spq worker`
- **前置条件**：开启并行执行/SMP 或 SPQ；在带 @ 自定义变量和 IMCStore/列存扫描的场景下执行写操作并随机发送 Ctrl-C 取消。
- **边界构造**：含 @var 的多语句与并行扫描；cstore insert 走 VecModifyTable；查询中途取消后立即重扫同一表。
- **判定预言机 (`oracle`)**：流线程正确分配事务号并读取 uservar；取消后 rowgroup 锁与插件锁完全释放，后续查询不卡死不 core。
- **证据**：DTS-THREADPOOL-d65e447034, DTS-THREADPOOL-46ad779db7, DTS-THREADPOOL-b649bc8191, DTS-THREADPOOL-edec1b6edd

### [TST-THRE-003] B/D 兼容库连接 + GUC_REPORT 上报 + shared_preload_libraries 多值重启
- **通道 (`runtime_lane`)**：`compat startup & connection`
- **前置条件**：配置 b_format_behavior_compat_options 与多值 shared_preload_libraries，重启实例并连接 B/D 兼容库。
- **边界构造**：多值插件配置重启；连接阶段触发 BeginReportingGUCOptions；尝试 RESET 事务类 GUC。
- **判定预言机 (`oracle`)**：实例重启与兼容库连接均不 core，事务类 GUC 拒绝 RESET，插件加载不重复追加。
- **证据**：DTS-THREADPOOL-88b2c2d648, DTS-THREADPOOL-d2394b6c8a, DTS-THREADPOOL-a90117c7ff, DTS-THREADPOOL-38a7680cf9

## 反直觉禁忌 & 不可动设计（Why-Not / Exclusions）

- **[EXC-THRE-001] 事务类 GUC 禁止 RESET 是设计约束**：transaction_read_only / transaction_deferrable / transaction_isolation 显式设置 GUC_NO_RESET，防止通过 RESET 或函数内 SET LOCAL 破坏当前事务语义，不可当作功能缺失去放开。
  - **证据**：DTS-THREADPOOL-38a7680cf9
- **[EXC-THRE-002] max_stack_depth_bytes 放在 u_sess 是线程池有意设计**：max_stack_depth 需要按会话生效，迁移到 u_sess->attr.attr_common 是解决线程池会话复用污染的预期架构，不应因为 t_thrd 不再持有该值而误报遗漏。
  - **证据**：DTS-THREADPOOL-afa989e2d0
- **[EXC-THRE-003] shared_preload_libraries 在 IsUnderPostmaster 早退是刻意防重复追加**：security_plugin 已在 postmaster check 阶段强制追加，子进程/会话侧 IsUnderPostmaster 直接早退属于防重复 append 与防泄漏设计，不是遗漏检查。
  - **证据**：DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-a90117c7ff, DTS-THREADPOOL-d2394b6c8a
