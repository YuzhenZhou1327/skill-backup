---
name: deep-research
description: "多引擎并行深度研究——四轮搜索策略（广度→深度→补缺→验证）+ 证据交叉验证 + 结构化报告。内置 my-websearch 多引擎搜索后端（DDGS、Baidu、Bing CN、So360 等 + arXiv）+ my-writing-guide 写作流水线。"
---

# Deep Research — 多引擎并行深度研究

**四轮搜索 + 证据评分 + 结构化报告**。搜索后端和配套的 `my-writing-guide` 写作 skill 都已随本项目安装。

## 运行环境（DSH / Windows）

- `<skill_dir>` 指加载本 skill 时 DSH 返回的 Base directory；本项目为 `D:\proj\reports\.dsh\skills\deep-research`。
- 用项目虚拟环境 `D:\proj\reports\.venv\Scripts\python.exe`（已装 `ddgs`、`baidusearch`、`beautifulsoup4`、`pymupdf`）。本机 PATH 里的 `python` 只是 Microsoft Store 占位符，不要直接调用。
- 搜索统一走 `<skill_dir>\scripts\parallel_search.py`。它调用随 skill 提供的 `scripts\vendor\my-websearch\` 后端，不需要全局 `my-websearch` 的启动脚本。
- **最终报告**：项目根目录 `D:\proj\reports\{filename}.final.md`（不要再嵌套 `reports/`）。
- **本轮工作目录**：`$work = D:\proj\reports\tmp\{filename}`。`{filename}` 在 Step 1 确定并贯穿全流程；`.research_state.md`、深读笔记、素材、outline、分章稿、引用文件、审查记录等中间产物全部放 `$work`，项目根目录只保留最终成品。项目已创建 `D:\proj\reports\tmp`；兼容写作流程时沿用同一个 `$work`，不要另建第二个目录。
- 以下 PowerShell 示例可直接复制。若 skill 被移动，只替换 `$py` 与 `$skillDir`；传给脚本的选项用长写法（`--max-results`、`--mode`、`--engines`、`--news`）。

```powershell
$py = 'D:\proj\reports\.venv\Scripts\python.exe'
$skillDir = 'D:\proj\reports\.dsh\skills\deep-research'
```

---

## 执行可见性规则

每个动作都必须在 chat 中有可见输出：

| 触发场景                       | 必须输出                          |
| ------------------------------ | --------------------------------- |
| 用 `subagent` 并发派出搜索代理 | 输出"已派出搜索代理，等待返回..." |
| 每轮搜索开始                   | 输出对应轮次标识                  |
| 搜索完成                       | 输出 "R1=XX条"                    |
| 深读开始                       | 输出 "(1/5)..." 进度              |
| 每读完一篇                     | 输出进度更新                      |
| 深读完成                       | 输出发现并更新下轮关键词          |

---

## Progress Tracker

研究开始时输出此清单，每完成一项立即重新输出全表：

```
[ ] [预研] 新闻聚合扫描（可选）
[ ] 1. 任务分类、拆解与视角展开
[ ] 2a. R1 广度搜索 + 深读（至少15篇）
[ ] 2b. R2 深度搜索 + 深读（至少10篇）
[ ] 2c. R3 补缺搜索 + 深读（至少8篇）
[ ] 2d. R4 验证搜索 + 深读（至少8篇）
[ ] 3. 验证与证据评分
[ ] 4. 调用 my-writing-guide 生成报告
[ ] 5. TXT/MD 文件交付
[ ] 6. 交付与清理
```

---

## 预研：新闻扫描（可选）

仅在话题涉及时效性时使用。`--news` 只支持 DDGS；若中文新闻返回空，可直接用 DSH 的 `web_search` / `web_fetch` 补查。

```powershell
& $py "$skillDir\scripts\parallel_search.py" "<关键词>" --max-results 10 --news
```

---

## Step 1：任务分类、拆解与视角展开

研究起点。先确定本次报告的简短 `{filename}`，创建 `$work = D:\proj\reports\tmp\{filename}`；研究状态写入 `$work\.research_state.md`。

### 1a — 任务分类

| 类型      | 示例               | 核心需求                   |
| --------- | ------------------ | -------------------------- |
| 比较分析  | 产品对比、方案选型 | 多维框架，每目标优劣势     |
| 趋势/现象 | 行业趋势、技术演进 | 时间线、驱动因素、未来预判 |
| 事实/事件 | 事件始末、政策解读 | 时间线、利益相关方         |
| 争议/辩论 | 争议话题、观点分歧 | 多立场同等深度呈现         |
| 科普/解释 | 概念解释、技术原理 | 分层深度、具体示例         |

### 1b — 问题拆解

拆为子问题。每个子问题定义：要找什么、什么算足够证据、什么信源质量。

### 1c — 多维视角展开（6 维度，强制执行）

| #   | 维度           | 方法                             |
| --- | -------------- | -------------------------------- |
| 1   | 利益相关者视角 | 从受影响的不同群体切入           |
| 2   | 相邻学科迁移   | 从相关交叉学科理论切入           |
| 3   | 时间演进与异动 | 历史节点、周期性波动、结构性变化 |
| 4   | 空间/文化对比  | 不同制度、文化背景下对比         |
| 5   | 反面假设与边界 | 主流叙事失效时？解释框架边界？   |
| 6   | 归因与解法验证 | 现有解决方案的局限性             |

输出关键词矩阵表：

| 维度 | 搜索角度 | 规范用语 | 俗语/黑话 | 英文关键词 | 落地价值 |
| ---- | -------- | -------- | --------- | ---------- | -------- |

落地价值分四档：核心必研、高价值冷门、边缘参考、过度猎奇。

### 完成后用 `ask_user_question` 对齐用户

输出分类结果、子问题、关键词矩阵，并用 `ask_user_question` 请求明确确认（例如选项「确认，开始 R1」「先调整矩阵」）。等用户确认后再进入 Step 2；空回答或跳过不是确认。

---

## Step 2：四轮搜索 + 深读

**搜索基于 Step 1 的关键词矩阵，每轮搜索必须覆盖所有 6 个维度。**

### 搜索引擎

通过 `parallel_search.py` 调用随 skill 提供的 my-websearch 后端：可用引擎为 `ddgs`、`baidu`、`bing_cn`、`bing_int`、`so360`、`yahoo`，外加本地实现的 arXiv 学术搜索。默认引擎池是 `ddgs,baidu,bing_cn,so360,arxiv`；Yahoo 在部分网络下不可用，`bing_int` 可按需用 `--engines` 显式加入。脚本会先探活并自动重分配失败查询；返回字段见 `references/output-format.md`。

```powershell
# 单查询顺序尝试可用引擎（任一命中即停止）
& $py "$skillDir\scripts\parallel_search.py" "<query>" --max-results 8 --mode sequential

# 多查询并发（按引擎探活结果分配，失败后重分配）
& $py "$skillDir\scripts\parallel_search.py" "query1" "query2" "query3" --max-results 8 --mode adaptive

# 只探活，不发真实检索
& $py "$skillDir\scripts\parallel_search.py" --health-check-only
```

`sequential` 模式按查询语言排序候选引擎：中文优先 `baidu → bing_cn → so360`，英文优先 `ddgs → bing_int → bing_cn → yahoo`，其余存活引擎兜底；`adaptive` 模式把查询轮流分配给存活引擎并在失败时重分配。只使用 `--engines` 中明确列出的引擎。不要调用不存在的 `my-websearch --news` shell 命令；需要新闻模式时给 `parallel_search.py` 传 `--news`。

### R1 — 广度搜索

覆盖 Step 1 所有角度。选至少 15 篇最相关页面深读。提取核心论断、数据、矛盾点。更新 `$work\.research_state.md`。

**深读后检查：**

- 每个子问题都碰到了吗？
- 发现新角度？→ 添加到 R2 搜索关键词
- 有没有争议需要 R2 解决？

### R2 — 深度搜索

钻取具体数据——日期、金额、比例、排名。关键词来自 R1 发现的缺口。选至少 10 篇深读。

**深读后检查：**

- 关键论断有具体数字了吗？
- 如果发现 R1 没注意到的角度 → 加到 R3 搜索清单

### R3 — 补缺搜索

查漏补缺。针对前两轮被忽略的角度专门搜。选至少 8 篇深读。

**深读后检查：**

- 所有子问题都有答案了吗？
- 有没有某个方面的覆盖远弱于其他？

### R4 — 验证搜索

交叉验证关键数字和结论。每个核心数据至少 2 个独立来源。选至少 8 篇深读。

**深读后检查（4 项全部通过才能进 Step 3）：**

| Check                             | Action if NO           |
| --------------------------------- | ---------------------- |
| 所有子问题都答了？                | 回到对应轮次补搜       |
| 每个关键数字有至少 2 个独立来源？ | 搜到找到第二个来源为止 |
| 有没有矛盾的数据？                | 搜到矛盾消解为止       |
| 有没有 `[待验证]` 残留？          | 清空后再前进           |

### 深读纪律

- 每轮精确读至少 8 篇
- URL 被拦就换同轮另一个结果
- 深读优先用 DSH 的 `web_fetch`；需要原始 HTML、跟随重定向或指定请求头时，用 `pwsh` 调用 `curl.exe -L --max-time 30 -A "Mozilla/5.0" -o page.html <url>`，再用 `read` 读取。DSH 没有 `browser_navigate`、`browser_snapshot`、`terminal curl` 这些工具名。
- 深读后用发现更新下一轮关键词
- 4 轮后如果检查没过，回到对应轮次补搜

---

## 错误处理协议

### 搜索无结果或结果不足

1. 放宽查询词——去掉限定条件，使用同义词
2. 切换搜索维度——搜不到直接结果，搜相关概念或上下游
3. 换引擎——中文无果换英文，搜索引擎无果换学术
4. 记录到 `$work\.research_state.md` 标注"该角度无可信公开数据"
5. 降级处理——标注 `[低信度]` 或 `[数据缺失]`

### 信源相互矛盾

1. 呈现双方说法——不在报告中隐藏矛盾
2. 分析分歧原因——方法论、统计口径、时间差异
3. 评估各方证据质量——按信源层级判断
4. 标注 `[存争议]`——矛盾无法消解时

### 信源质量存疑

- 无一手来源 → 使用二手但标注限制
- 信息过时 → 标注发布日期
- 潜在偏见 → 识别利益冲突和资助来源
- 方法论不清 → 标注 `[信源方法不明]`

### 页面不可访问

- 尝试不同 URL 路径
- 记录尝试过的 URL
- 搜索缓存或转载版本
- 三次不同入口均失败 → 标记 `[不可访问]`，找替代信源

---

## Step 3：验证与证据评分

**硬规则：最终报告中的不确定性必须显式处理，不能把未验证的推测写成确定事实。**

对每个待验证项：

1. 执行定向验证搜索
2. 至少 2 个独立来源 → 确认
3. 仅 1 个来源 → 找到第二个，或标注 `[单一来源]` 降级
4. 无法验证 → 删除论断或明确注明不确定性

然后对证据评分：高（至少 2 个独立来源，官方/一手）、中（1 个可靠来源，近期）、低（传闻、过时）。详见 `references/evidence-scoring.md`（用 `read` 读取）。

---

## Step 4：调用 my-writing-guide 写作

将 `$work\.research_state.md` 和 `$work\` 下的深读笔记、素材一并交给 my-writing-guide 流水线，并明确本轮工作目录沿用同一个 `$work`（写作产出的 outline、分章稿、引用等也写入 `$work`，不要写到根目录或再套一层 `tmp`）；最终报告仍由写作流程输出到项目根目录 `{filename}.final.md`。

**传递素材：**

- `$work\.research_state.md`（完整研究状态）
- `$work\` 下的深读笔记与素材（如有）

**设置参数：**

- target_form：通常为 `report`
- filename：与 `$work` 同名（Step 1 确定的简短文件名）
- 工作目录：`$work`

**流程：**

1. 调用 `skill(name="my-writing-guide")` 加载配套写作 skill，按其工序执行；子 agent 并行、读参考文件和向用户确认都使用该 skill 的 DSH 适配写法
2. 在 outline 对齐环节用 `ask_user_question` 等待用户明确确认，空回答或跳过不得进入工序 2
3. my-writing-guide 完成后检查项目根目录的 `{filename}.final.md` 是否存在；中间产物应保留在 `$work`

---

## Step 5：交付与清理

1. 读取 `$work\.research_state.md` → 确认 Pending 项为零

2. 确认 Progress Tracker 中 R1-R4 四个框全部标记 [x]

3. 运行红旗检查清单：

   - [ ] 所有论断有明确出处

   - [ ] 没有将单一研究结论当作定论

   - [ ] 每个核心数据至少 2 个独立来源

   - [ ] 未引用已标注过时的信源

   - [ ] 矛盾数据已呈现双方说法

   - [ ] 所有直接引语有可追溯出处

4. 告知用户产物路径和基本统计

5. 删除 `$work\.research_state.md`；`tmp\{filename}\` 下的其余中间产物保留供复查，除非用户明确要求清空
