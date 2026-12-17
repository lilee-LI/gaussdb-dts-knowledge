# GaussDB DTS 知识蒸馏与分层消费工程规划（从零设计）

> **核心定位**：一个独立的新工程（不沿用旧工程和旧 skill 包袱）。前期按严谨的批量归纳与证伪逻辑从历史 DTS 中学习知识，学习结果按**作用域**沉淀为清晰的**三层知识架构（通用知识 / 责任田知识 / 文件知识）**，按需精准供给**开发 Agent**（编码、PR Review）与**测试 Agent**（边界用例、Bug 挖掘）使用，并可无缝对接已有知识库体系。

---

## 1. 核心理念与原则

1. **只学本仓私有增量**：大模型靠预训练本来就知道的通用 C++/数据库常识不入库；只沉淀依赖 GaussDB/openGauss 私有架构、API、兼容模式、GUC 与历史事故的真实知识。
2. **先归档、再批量学习（拒绝 1 单 1 复述）**：单张 DTS 只作为原始事实归档；按责任田/主题攒够一批后再做批量归纳与提纯，并在归纳时自动判定每条知识的归属层级（通用 / 责任田 / 文件）。
3. **三层按作用域精准挂载**：通用知识全局复用，责任田知识与文件知识只在精确命中模块或文件时才引用，既保证召回又不污染无关任务的上下文。
4. **先证伪、再扩建**：用时间切分（只测未来未见提交）+ 抗随机增量验收（相对裸模型的 `0→1` 跃迁与负样本零误报）验证蒸馏效果，不靠感觉堆条目。

---

## 2. 三层知识架构设计（核心）

学习产出的正式知识不再按复杂工具形态拆分，而是统一按**作用域**分为三层，每层内部只需区分清楚「开发/Review 关注点」「测试/挖洞触发点」与「误报豁免」：

| 层级 | 作用域 | 沉淀什么知识 | 何时引用（加载时机） | 容量与精度控制 |
|---|---|---|---|---|
| **L1 · 通用知识** (`global/`) | 全仓生效 | 跨所有模块都成立的本仓私有共性：高频私有 API 反直觉契约、全局构建/兼容模式（A/B/D）陷阱、跨模块并发/内存/权限铁律、全仓误报豁免 | 编码、PR Review、测试/挖掘 bug 时**默认直接使用** | **严格封顶**（高信噪比、低 token，绝不塞进模块细节） |
| **L2 · 责任田知识** (`domains/<责任田>/`) | 单个责任田/子系统（如 `tablecmds_ddl`、`threadpool`、`dms`、`opfusion`、`cstore`） | 该责任田特有的跨文件耦合联动（改 A 必同步 B/C/D）、局部架构状态机约束、本责任田高危特性交互测试配方与 Oracle、本责任田误报豁免 | **精确落到该责任田模块时**才引用（按目录/模块映射路由） | 按责任田独立打包，每责任田严格控量（约 5–12 条核心约束 + 测试配方） |
| **L3 · 文件知识** (`files/<文件索引>`) | 单个具体源码文件（或核心函数） | 强绑定到该文件的隐性前提、历史高频雷区函数、特殊边界与局部修复禁忌 | **精确触及该文件时**才引用（0-token 精确路径匹配） | 仅对高频出坑文件生成；不触及该文件零加载、零噪音 |

**底层原始事实层（内部原料，不直接给 Agent 读）**：
- `knowledge/evidence/<责任田>.jsonl`：每张 DTS（工单 + 修复 commit）归档为 1 条结构化 `Incident Record`（含 `id / subsystem / commits / commit_date / source_quality / files / symbols / symptom / trigger_conditions / mechanism / fix_shape / oracle`），作为批量学习原料、层级升降级依据和事后溯源底座。

---

## 3. 端到端学习与消费流程

```mermaid
flowchart LR
    A["历史 DTS + Git 仓库"] --> B["Step 1: 采集与时间切分<br/>pipeline/collect.py"]
    B -->|"去噪 + 聚合多MR + train/holdout切分"| C["Step 2: 事实归档<br/>pipeline/extract.py"]
    C -->|"追加原始记录"| D["knowledge/evidence/*.jsonl"]
    D -->|"攒够一批触发批量归纳"| E["Step 3: 批量学习与分层归类<br/>pipeline/synthesize.py"]
    E -->|"四道门禁 + 自动定级"| F1["L1 通用知识<br/>global/"]
    E -->|"四道门禁 + 自动定级"| F2["L2 责任田知识<br/>domains/&lt;责任田&gt;/"]
    E -->|"四道门禁 + 自动定级"| F3["L3 文件知识<br/>files/"]
    F1 & F2 & F3 --> G["Step 4: 分级按需路由<br/>runtime/router.py"]
    G --> H1["开发 Agent<br/>编码 / PR Review"]
    G --> H2["测试 Agent<br/>边界用例 / Bug 挖掘"]
```

### Step 1 · 语料采集、去噪与防泄漏切分（`pipeline/collect.py`）
- 支持从本地 git 仓库（openGauss/GaussDB）抽样，也支持导入标准内部 DTS/Issue JSON。
- 0-token 过滤非内核代码、纯拼写/注释/格式化修改与超大重构；自动合并同一 DTS 的多次返工 MR。
- 按 commit 时间严格切分 `train`（早期）与 `holdout`（近期未见），杜绝数据泄漏。

### Step 2 · 结构化事实归档（`pipeline/extract.py`）
- 根据 `config/domains.yaml` 的责任田目录映射归桶（新增责任田只改配置）。
- 逐单抽取 `Incident Record` 写入 `knowledge/evidence/<责任田>.jsonl`；缺完整 DTS 文本时显式标 `source_quality: commit_only`，严禁脑补触发场景。

### Step 3 · 批量学习与三层归类（`pipeline/synthesize.py`）
- **批量归纳**：每个责任田攒齐 15–30 条 `Incident Record` 后打包归纳（后续增量每满 5 条触发重归纳），避免“1 单 1 条便签”。
- **分层晋升规则**：
  - 仅在单文件内成立的局部雷区 → 落入 **L3 文件知识**；
  - 涉及责任田内多文件联动、局部状态机或责任田特性交互 → 落入 **L2 责任田知识**；
  - 跨 2 个及以上责任田反复出现、或属于全仓公共 API/GUC/兼容模式铁律 → 晋升为 **L1 通用知识**。
- **四道硬门禁**：① 禁通用常识；② 强合并控量；③ 每条必带负对照（防误报）与源码 `witness`（防腐探针）；④ 禁止把全局清单文件当唯一文件绑定。

### Step 4 · 开发 Agent & 测试 Agent 分级消费（`runtime/router.py`）
一套统一的分级路由器，按任务上下文自动组装最小精确知识包（输出结构化 JSON，支持对接现有知识库与外部 Agent）：

- **加载公式**：`实际注入知识 = L1 通用知识（必载） + 命中的 L2 责任田知识（按模块） + 命中的 L3 文件知识（按文件）`
- **开发 Agent 用法**：
  - *编码前*：传入目标责任田/待改文件 → 加载 `L1 + 对应 L2 + 对应 L3` 的研发约束与避坑要点；
  - *PR Review*：传入 `git diff` → 0-token 匹配改动责任田与文件，注入对应约束与误报豁免，无相关变动不塞无关责任田/文件知识。
- **测试 Agent 用法**：
  - *用例生成 / 场景测试*：传入被测责任田/特性 → 加载 `L1 + 对应 L2 + 对应 L3` 的触发条件、特性组合、`runtime_lane` 与 `oracle`；
  - *自动化 Bug 挖掘（如对接 Bug Digger）*：保持信息分层——源码分析阶段只给约束先验（遵守 `strict_blind` 隔离、不增闭合义务、不泄题），复现阶段单独路由触发配方与 Oracle。

---

## 4. 抗随机验收与持续防腐

### 4.1 抗随机增量验收（`eval/run_ab.py`）
- **冻结输入**：固定模型 ID/日期、prompt hash、知识包 hash、时间切分 `holdout` 列表。
- **先单轮固定上下文，再多轮 Agent**：先用单轮固定代码/diff 做低成本高稳定性评测（消除多轮探索轨迹分叉），通过后再跑完整多轮 Agent 验收。
- **双模型各 `k=2` + 盯 `0→1` 跃迁**：对比 `A（裸模型）` vs `B（+分层知识）`，只把“裸模型 `0/2`、加知识后双模型稳定 `2/2` 且明确引用条款”计为有效增量。
- **按需安慰剂 C 臂**：仅对 B 独中题补跑“无关责任田知识”，C 回落即证明是精准分层内容起效而非文本长度噪声。
- **负样本零误报红线**：干净代码上任意条目引发误报立即打回重写或补豁免。

### 4.2 防腐与运营（`pipeline/verify.py` + `pipeline/coverage.py`）
- **`witness` 漂移校验**：自动核查每条知识的源码锚点是否仍成立，内核重构导致失效即标 `stale`。
- **覆盖率账本**：输出 `knowledge/coverage.json`，清晰呈现各责任田的 `evidence 数 / L1-L2-L3 条数 / 空白责任田`。
- **消费侧反馈**：统计每条知识在编码/Review/挖洞中的 `TP / FP`，定期淘汰噪音项、把高频跨模块命中项从 L2 晋升到 L1。

---

## 5. 全新仓库目录结构

```text
gaussdb-dts-knowledge/
├── DESIGN_PLAN.md                 # 本规划文档
├── config/
│   ├── domains.yaml               # 责任田目录映射配置
│   └── symbol_stoplist.txt        # 通用高频符号过滤表
├── pipeline/
│   ├── collect.py                 # 语料采集、去噪、时间切分
│   ├── extract.py                 # 抽取原始 Incident Record
│   ├── synthesize.py              # 批量学习与 L1/L2/L3 分层归类
│   ├── verify.py                  # witness 漂移与 schema 严格校验
│   └── coverage.py                # 责任田覆盖率账本
├── runtime/
│   └── router.py                  # 统一分级路由器（L1 必载 + L2 按责任田 + L3 按文件）
├── eval/
│   ├── run_ab.py                  # 抗随机 A/B (+按需安慰剂 C 臂) 评测器
│   └── score.py                   # 基于 ground-truth diff 的自动计分器
├── knowledge/
│   ├── coverage.json
│   ├── evidence/                  # 原始 DTS 归档：<责任田>.jsonl
│   ├── global/                    # L1 通用知识（编码/Review/挖洞默认直接使用）
│   ├── domains/<责任田>/           # L2 责任田知识（命中责任田时精确引用）
│   └── files/                     # L3 文件知识（命中具体文件时精确引用）
└── tests/                         # 纯临时 fixture 单元测试（Python stdlib 零外部依赖）
```

---

## 6. 分阶段落地路线图

| 阶段 | 交付内容 | 退出门槛（Go / No-Go） |
|---|---|---|
| **M0 · 干净起盘** | 初始化目录骨架、`config/domains.yaml`、`collect.py`、`verify.py` 与单测 | 对 `openGauss-server` 跑出首个试点责任田（推荐 `tablecmds_ddl`）干净的 `train / holdout` 时间切分 |
| **M1 · 单责任田 Pilot 证伪** | 跑通 `extract → synthesize（产出 L1/L2/L3）→ router → 单轮双模型 A/B + 安慰剂臂` | 未见 holdout 上打出明确 `0→1` 跃迁、C 臂回落、负样本 `0 FP` |
| **M2 · 多责任田扩展与双 Agent 对接** | 扩展 `threadpool`、`parser_nodes`、`dms_ondemand`（验证 L2 → L1 跨责任田晋升）；对接开发 Agent、测试 Agent 与你们现有知识库 | 端到端实测跑通，`verify --strict` 全绿，单测全过 |
| **M3 · 真实 DTS 与闭环运营** | 接入完整 DTS 工单文本补厚测试触发面；接入 DB 复现 runner 补齐 `runtime_reproduced`；开启 TP/FP 自动淘汰与层级升降级 | 增量新 DTS 自动归档并在攒满 5 单时平滑触发重学习 |
