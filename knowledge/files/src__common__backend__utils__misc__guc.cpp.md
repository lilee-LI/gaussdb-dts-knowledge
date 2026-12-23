---
type: "FileKnowledge"
title: "L3 文件知识 · src/common/backend/utils/misc/guc.cpp"
description: "绑定到 src/common/backend/utils/misc/guc.cpp 的局部约束（1 条约束）。"
tags:
  - "gaussdb"
  - "tier/l3-file"
  - "domain/threadpool"
timestamp: "2026-12-23T01:37:03+00:00"
schema_version: 1
tier: "L3_file"
domain: "threadpool"
domains:
  - "threadpool"
file: "src/common/backend/utils/misc/guc.cpp"
last_verified: "ed99bbde53"
content_sha256: "8b583e6a7edc111a0b69cfffbbafae8cab6c11461217befd27d9b0fa9a9bfa52"
---

# L3 文件知识 · src/common/backend/utils/misc/guc.cpp

> 仅当精确触及该文件时按需挂载。

## 变更联动矩阵（改 A 必同步检查 B/C/D）

### [FIL-THRE-001] guc.cpp 巨型配置文件处理与 GUC 回调的并发/内存/锁红线
- **模式键**：`guc_callback_and_config_safety`
- **来源域**：`threadpool`
- **文件**：`src/common/backend/utils/misc/guc.cpp`
- **路径**：`src/common/backend/utils/misc/guc.cpp`
- **符号**：`set_config_option, InitConfigureNamesString, BeginReportingGUCOptions, show_tcp_keepalives_idle, replace_config_value`
- **改动触发点**：在 guc.cpp 中新增 GUC 项、修改配置文件重写逻辑或调整连接阶段 GUC_REPORT 行为时。
- **联动/约束**：guc.cpp 是全仓最高频的并发配置中枢，改动时须同时守住 3 条红线：① 字符串/列表类 GUC 解析与重写配置文件必须做长度边界校验并在异常分支释放配置文件锁；② 连接/重连高频调用的 set_config_option / show_* / check_variable_value_info 必须核对动态内存释放，避免长连接池场景缓慢泄漏；③ GUC_REPORT 上报与兼容模式选项联动时必须保证事务上下文就绪。
- **自检清单**：改动 guc.cpp 时核对是否引入 static 缓冲、未释放的 strdup/palloc、无事务查系统表以及配置文件写锁的异常释放路径。
- **豁免/边界（防误报）**：只读静态常量表项（无动态内存分配、不查 syscache）不受此限制。
- **历史佐证（仅作示例）**：历史高频踩坑点：gsql 反复重连内存泄漏、BeginReportingGUCOptions 连接 B 库 core、shared_preload_libraries 重复追加与多值重启 core、replace_config_value 长度与锁释放遗漏。
- **见证**：`src/common/backend/utils/misc/guc.cpp:8095 set_config_option`
- **证据**：DTS-THREADPOOL-570ba68b98, DTS-THREADPOOL-d7416402ae, DTS-THREADPOOL-88b2c2d648, DTS-THREADPOOL-d2394b6c8a, DTS-THREADPOOL-cab8b1b673
