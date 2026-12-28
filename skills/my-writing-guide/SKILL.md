---
name: my-writing-guide
description: "完整的写作流水线——从素材到成品。支持研究报告（report）/ 杂志长文（longread）/ 散文文学创作（literature）三种文体。内置写作规范、AI 痕迹检测、五维质量评分。搭配 deep-research skill 使用效果最佳。"
category: productivity
---

# My Writing Guide — 中文写作流水线

把事实素材组织成有结构、有引用、有判断、有人味的长文档。

**核心能力**：
- 三文体支持：report（研究报告，15k-30k字）、longread（杂志长文，6k-12k字）、literature（散文/文学创作，3k-15k字）
- 分章并行写作 → 五道闸门审稿 → AI 痕迹检测 + 灵魂注入
- 文体规范与工序参考文件都在本 skill 目录。用 `read` 工具读取加载结果中 Base directory 下的相对路径（下文简称「本 skill 目录」）。
- 本版本已适配 DeepSeek Harness（DSH）：参考文件用 `read` 读取；并行子任务用同一消息里的多个 `subagent` 调用；向用户确认用 `ask_user_question`。
- **目录约定**：最终报告只放项目根目录 `D:\proj\reports\{filename}.final.md`；所有中间产物放 `tmp\{filename}\`（下文记作 `$work`）。详见「输出路径约定」。

## 🔴 不可违反的硬规则（Hard Rules）

| # | 规则 | 违规后果 |
|---|------|---------|
| 1 | **完整执行工序0→1→2→3→4，不得跳过任何一步**。不可从一个 outline 直接跳到最后写文件 | 用户会批评"你没有调用 my-writing-guide" |
| 2 | **并行写作必须用 DSH 的 `subagent` 并发派发**：在**同一条 assistant 消息**中发出多个独立的 `subagent` 调用，一个 writer 一个调用；无依赖的章节不可串行生成，也不可合并给一个 writer | 并行退化为串行、上下文被挤爆，或章节互相等待而漏写 |
| 3 | **工序1（大纲）完成后必须用 `ask_user_question` 请求用户确认**，得到明确确认后才可以进工序2；空回答或跳过不算确认 | 用户没有机会在写作前纠正方向 |
| 4 | **三种文体均跑满 5 道闸门**（section_editor → transition_editor → intro_conclusion_reviewer → citation_manager → ai_trace_checker）。literature 模式 citation_manager 对纯文学创作可跳过引用去重 | 稿件质量不达标 |

---

## 输入形态

| 输入 | 走法 |
|------|------|
| deep-research 工作目录 `$work`（含 `.research_state.md`） | 工序 0 → 1 → 2 → 3 → 4 |
| 用户文件（brief / 摘录 / PDF 等） | 工序 0 → 1 → 2 → 3 → 4 |
| 现成 outline | 跳过工序 1，直进工序 2 |
| 现成 draft | 跳过工序 1-2，直进工序 3 |
| 只要 outline | 工序 1 完跟用户对齐后停 |
| 没有素材 | 提示用户先提供素材或调用 deep-research |

---

## 工序 0 — 输入勘察

确认三要素：
- **素材**（研究产物、文件或用户提供内容）
- **target_form**（report / longread / literature）
- **filename**（输出文件名前缀）

确定 `filename` 后立即创建工作目录 `$work = D:\proj\reports\tmp\{filename}`（若用户指定了其他工作目录，则用用户指定的）。后续 outline、分章稿、引用、素材笔记、审查记录等中间产物一律写入 `$work`，不要散落到项目根目录。

### target_form 规格

| target_form | 总字数 | 章节数 | 单章字数 | 审稿闸门 |
|---|---|---|---|---|
| `report` 研究报告 | 15k-30k | 6-10 | 2k-4k | 5 道全跑 |
| `longread` 杂志长文 | 6k-12k | 4-7 | 1k-2k | 5 道全跑 |
| `literature` 散文/文学创作 | 3k-15k | 3-8 | 1k-3k | 5 道全跑 |

---

## 工序 1 — 大纲设计

加载参考文件：用 `read` 工具读取本 skill 目录下的 `outline.md`。

**在同一条 assistant 消息中并行发起两个 `subagent` 调用（每个调用一个 worker）：**

1. **requirement_analyst** — 拆解需求：显性+隐性需求、目标读者、scope、不能漏的话题
2. **material_analyst** — 读素材提炼：主题、关键数据、矛盾点、引用池范围

每个 `prompt` 都要自包含角色、任务、输入文件路径和输出要求；`name` 用唯一的小写短名（如 `requirement-analyst`、`material-analyst`）。等待两个子 agent 返回结果，再由我（主 agent）综合产出 `$work\{filename}.outline.md`，包含：
- H4 级别的执行级骨架（每个 H4 是一个具体陈述，不是话题标签）
- 每章字数分配 + 必备元素（表格数、案例数）
- 关键素材引用路径

**落盘后必须用 `ask_user_question` 对齐用户**，例如问「outline 准备好了，要看下再开写，还是直接开始？」，并给出「直接开始写」「先看 / 修改大纲」等选项。收到明确选择后才可以继续；空回答或跳过不是确认。

---

## 工序 2 — 分章写作

加载参考文件：用 `read` 工具读取本 skill 目录下的 `content.md`。

### 文体 Reference 路由

在启动 writer 前，根据 target_form 加载对应的文体规范：

| target_form | 加载文件 | 文风特点 |
|---|---|---|---|
| `report` | `references/research-report.md` | 严谨、客观、精确、逻辑 |
| `longread` | `references/blog-and-media.md` | 可读、有温度、有节奏、价值驱动 |
| `literature` | `references/literary-creation.md` | 意象、韵律、情感、留白 |

启动 writer 前，主 agent 用 `read` 读取对应规范，再把它完整内联到每个 writer 的 `prompt`（不要只让 writer 自己去读）。

### 写作规范（内联到每个 writer 的 prompt）

包括：选词、句式、段落、标点、语气、写作禁忌（见下方「写作禁忌」段）。

### 并行写作（必须用 DSH `subagent` 并发）

- **章节数 ≤ 4**：一轮并行，在同一条 assistant 消息中发出所有 writer 的 `subagent` 调用
- **章节数 ≥ 5**：Round 派发——先写无依赖章节，后写 summary/conclusion 等依赖章节；同一波内无依赖的 writer 仍在同一条 assistant 消息中并发发出
- 每章一个 writer，**永不合并**
- 每个 writer 的 prompt 中内联：voice & tone、引用规则、本章 outline、前一章衔接点、素材路径
- writer 产出 `$work\{filename}_sec{NN}.md`
- 子 agent 并发上限为 8。同一波超过上限时分波，槽位空出后再派下一批；不要因此把多章合并给一个 writer
- `subagent` 立即返回子 agent 名，完成时会收到结果通知；收齐本波结果后才进入下一波或审稿

> ⚠️ **关键：DSH 没有 `delegate_task` 或 `tasks` 数组。并发靠「同一条 assistant 消息里的多个 `subagent` 调用」实现，不要一轮只发一个然后等它结束。**
>
> ✅ 正确：三个 `subagent` 调用写在**同一条** assistant 消息中（示意）：
> ```text
> subagent(description="撰写第1章", name="writer-sec01", prompt="完整 brief...")
> subagent(description="撰写第2章", name="writer-sec02", prompt="完整 brief...")
> subagent(description="撰写第3章", name="writer-sec03", prompt="完整 brief...")
> ```
>
> ❌ 错误：一轮只发一个调用，等结果回来才发下一个——这是串行写作：
> ```text
> subagent(description="撰写第1章", name="writer-sec01", prompt="...")
> # 等待结果……
> subagent(description="撰写第2章", name="writer-sec02", prompt="...")
> ```

---

## 工序 3 — 审稿

加载参考文件：用 `read` 工具读取本 skill 目录下的 `review.md`。

### 五道闸门（按顺序执行）

| 闸门 | 检查内容 | 方式 |
|------|---------|------|
| 1. section_editor | 每章完整性、信息密度、引用规范、反模式 | 每章一个 `subagent`，同条消息并发 |
| 2. transition_editor | 跨章衔接、术语一致、数据一致、冗余去重 | 单次检查 |
| 3. intro_conclusion_reviewer | 引言是否点题、结论是否有判断 | 单次检查 |
| 4. citation_manager | 去重重编号、产 `$work\{filename}_ref.md` | 自动合并 |
| 5. ai_trace_checker | 24 类 AI 特征检测 + 灵魂注入 + 五维评分 | 全文扫描 |

三种文体均跑满 5 道闸门。literature 模式 citation_manager 重点检查非虚构引用——纯文学创作可跳过引用去重。

### AI 痕迹评分（五维，每维 1-10，总分 50）

| 维度 | 评估标准 |
|------|---------|
| 直接性 | 直截了当还是绕圈宣告？ |
| 节奏 | 句子长度是否变化？ |
| 信任度 | 是否尊重读者智力？ |
| 真实性 | 听起来像真人吗？ |
| 精炼度 | 还有可删的内容吗？ |

**阈值**：45-50 → 优秀交付 / 35-44 → 标注改进项交付 / <35 → 降级标记

---

## 工序 4 — 拼装

1. 确认 `$work\{filename}_ref.md` 存在
2. 拼接 `$work\{filename}_sec{NN}.md` + `$work\{filename}_ref.md` → 项目根目录 `{filename}.final.md`
3. 告诉用户产物路径，不重复章节内容
4. **可选 PDF / DOCX**：先调用 `skill(name="office")` 加载 DSH 自带的 `office` skill，再用其中可用的文档工具生成或转换。旧版提到的 `references/cjk-report-to-pdf.md` 与 `word-docx` skill 并未随本 skill 提供，不要引用不存在的文件。注意 DOCX 中的表格在微信公众号导入时会丢失——如需发公众号，确保写作阶段就避免表格。
5. 如需检查生成的 PDF 是否丢字，运行 `scripts/check_pdf_text.py <PDF 路径> <final.md 路径>`。脚本使用 PyMuPDF（导入名 `pymupdf`）；本项目 `.venv` 已安装。

---

## 写作禁忌（Writer 必读）

| # | 禁忌 | 示例 | 修复 |
|---|------|------|------|
| 1 | 夸大意义 | 标志着、见证了、凸显了 | 删除夸大，直接陈述 |
| 2 | 宣传语言 | 充满活力的、开创性的 | 中性描述 |
| 3 | 肤浅 -ing 结尾 | 确保……、彰显…… | 删除空洞短语 |
| 4 | 模糊归因 | 行业报告显示、专家认为 | 指向具体来源 |
| 5 | 提纲式套话 | 尽管存在这些挑战 | 直接进入内容 |
| 6 | 刻意换词 | 同一事物 3+ 种称呼 | 统一称呼 |
| 7 | 否定式排比 | 这不仅仅是……而是…… | 拆成简单陈述 |
| 8 | 三段式法则 | 强行凑三个并列 | 两项或四项都可 |
| 9 | 破折号滥用 | 一段 ≥2 个破折号 | 改逗号或句号 |
| 10 | 通用积极结论 | 未来可期 | 具体判断或删除 |

---

## 参考文件速查

`skill` 工具只需要 `name="my-writing-guide"`；以下文件用 `read` 工具读取，路径为「加载结果中的 Base directory」+ 相对路径：

| 用途 | 相对路径 |
|------|----------|
| 工序 1：大纲工作流 | `outline.md` |
| 工序 2：分章写作 | `content.md` |
| 工序 3：五道审稿闸门 | `review.md` |
| 文体：研究报告 | `references/research-report.md` |
| 文体：杂志长文 / 公众传播 | `references/blog-and-media.md` |
| 文体：文学性增强 | `references/literary-creation.md` |

## 输出路径约定

- **最终报告**：`D:\proj\reports\{filename}.final.md`（本项目根目录就是报告目录，不要再嵌套 `reports/`）。用户要求生成的最终 PDF/DOCX 等成品也放项目根目录。
- **中间产物**：`D:\proj\reports\tmp\{filename}\`（`$work`）。包括 `.research_state.md`、`{filename}.outline.md`、`{filename}_sec{NN}.md`、`{filename}_ref.md`、素材/深读笔记（`dive_NN.md`、`verify.md`、`material_addendum.md` 等）、审查记录和日志。项目已创建 `D:\proj\reports\tmp`；开始一轮写作时在其中创建 `{filename}` 子目录。
- 项目根目录只保留最终成品；不要把过程文件写到根目录。如果用户明确指定其他路径，遵从用户。

## 参考

- 写作规范部分参考中文写作通用标准
- AI 痕迹检测基于 Wikipedia:Signs of AI writing

## Pitfalls

1. **Subagent file overwrite**: When Gate 1 (section_editor) runs via concurrent `subagent` calls, each subagent may modify the `_sec{NN}.md` it reviews. After all subagents finish, the parent MUST re-read any file before patching it — the content may have changed. Attempting to patch with an old_string from memory will fail with "file was modified by sibling subagent".
2. **citation numbering drift**: When citation_manager renumbers all references across chapters, the in-text `[N]` marks in sibling files become stale. Always run citation_manager LAST among the gates that modify content (it should be Gate 4, not Gate 2 or 3), and verify a few random cross-references after the mapping is applied.
3. **AI checker false negatives**: Gate 5 (ai_trace_checker) may miss some AI-isms if it runs too quickly (e.g., only scanning for exact patterns like "第一/第二/第三" without catching more subtle ones like "这意味着" or "本质上"). The subagent doing the check should be instructed to scan for ALL 24 known AI writing features, not just the top 5 most obvious ones.
4. **ask_user_question timing**: Failing to call `ask_user_question` after the outline (工序 1) means the user has no chance to redirect before 6+ writers are spawned. This wastes significant time if the structure is wrong. The `ask_user_question` call is not optional; an empty answer or skip is not confirmation — do not proceed to 工序 2 without an explicit choice.
5. **Cross-chapter data consistency (parallel writing risk)**
6. **Reference 维度不匹配陷阱**: 本 skill 的三个文体 reference（research-report / blog-and-media / literary-creation）分别服务于**体裁、传播、审美**三个不同维度，不是三个平行的格式规范。修改路由映射时必须先理解每个 reference 的核心定位，不可强行做 1:1 映射。`blog-and-media.md` 面向公众传播（适用 short 和 long 两种篇幅），`literary-creation.md` 是跨文体的文学性增强层，不是"杂志长文格式"。
7. **章末引用列表标题格式不统一**：writer 可能写 `### 本章引用来源`，也可能写 `**来源**`。citation_manager 的抽取正则必须同时匹配 `^#{2,3}\s*` 与 `^\*\*`，否则部分章节的引用段解析为空 → 该章正文编号不参与重编，产生跨章编号漂移（本轮 8 个文件漏掉 4 个）。
8. **引用去重必须按 URL 并集合并（union-find）**：按"URL 集合全等"逐条去重会留下同一来源的碎片（本轮 33 条引用只剩 19 条，并集合并后才是 10 条）。URL 要先归一（`/zh-CN/solution/x` 与 `/solution/x` 同页），并排除全角标点（`；：，）`）污染，否则 URL 串会粘连后续中文导致匹配失败。
9. **章末旧列表必须整块删除**：只替换标题行会留下旧编号的条目，与正文新编号冲突。做法是定位引用段标题后整段截断，而非逐行替换。
10. **md2pdf 表格换行两遍计算不一致会静默丢字**：若先"估行数"定行高、渲染时按实际换行却 `lines[:max_lines]` 截断，多出的行被丢掉（本轮表头"适合什么公司"丢了"司"）。正确做法：先对每个单元格换行得到行数组，取 `max(len)` 定行高，再全部渲染。
11. **交付前必须跑全量截字检查**：用 `scripts/check_pdf_text.py <PDF 路径> <final.md 路径>`（把 final.md 每个表格单元格与标题去空白后在 PDF 文本层做包含性核对）＋ pymupdf 转页截图 + 可用的视觉抽查。只目检 1–2 页会漏掉其他表格页的截字。脚本已改为命令行传参，不再使用旧工作区的写死路径；缺失项会以非零退出码返回。
12. **素材落盘后补搜到的来源要单独立补录文件**（如 `$work\material_addendum.md`）：分章编辑会以"素材里没有"为由把真实来源当虚构 URL 删掉（本轮酷家乐 AI Pro ¥499 官方页被误删，实测 HTTP 200 后补录）。补录时用 curl 实测并记录 HTTP 码与页面内命中片段作为铁证。
