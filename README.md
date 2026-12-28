# skill-backup

个人 skill 备份库，当前收录两个已适配 **DeepSeek Harness（DSH）** 的中文 skill。这里备份的是本地项目中实际安装、完成 DSH 兼容性适配的版本，而不是 OneDrive 中的初稿。

## 收录的 skills

| Skill | 用途 | 主要文件 |
|---|---|---|
| [deep-research](skills/deep-research/SKILL.md) | 多引擎并行深度研究：四轮搜索（广度 → 深度 → 补缺 → 验证）、证据交叉验证、结构化报告；可衔接 `my-writing-guide` 成稿 | `scripts/parallel_search.py`、`references/`、内置搜索后端 |
| [my-writing-guide](skills/my-writing-guide/SKILL.md) | 中文写作流水线：研究报告 `report`、杂志长文 `longread`、散文文学 `literature`；大纲、并行分章写作、事实与引用审校、五维质量评分 | `outline.md`、`content.md`、`review.md`、`references/`、`scripts/check_pdf_text.py` |

## 目录结构

```text
skill-backup/
├─ README.md
├─ .gitignore
└─ skills/
   ├─ deep-research/
   │  ├─ SKILL.md
   │  ├─ requirements.txt
   │  ├─ references/
   │  └─ scripts/
   │     ├─ parallel_search.py
   │     ├─ config/
   │     └─ vendor/my-websearch/   # 随 skill 备份的搜索后端
   └─ my-writing-guide/
      ├─ SKILL.md
      ├─ outline.md
      ├─ content.md
      ├─ review.md
      ├─ requirements-optional.txt
      ├─ references/
      └─ scripts/check_pdf_text.py
```

`deep-research` 已内置 `my-websearch` 的搜索后端，不依赖机器全局的 `my-websearch` 启动脚本。默认引擎为 DDGS、Baidu、Bing CN、So360、arXiv，支持自适应并发（`--mode adaptive`）与顺序查询（`--mode sequential`）；`--news` 仅走 DDGS。

两个 skill 均使用 DSH 原生工具名：`read`、`subagent`、`send_message`、`ask_user_question`、`web_fetch`、`pwsh` 等。`skill` 工具只按名称加载，参考文件从返回的 Base directory 用 `read` 读取。

## 恢复到项目

DSH 从项目根目录的 `.dsh\skills\<name>\SKILL.md` 发现技能。克隆本仓库后，把 `skills` 下的两个目录复制进去：

```powershell
git clone https://github.com/YuzhenZhou1327/skill-backup.git
$src = '.\skill-backup\skills'
$dst = '.dsh\skills'
New-Item -ItemType Directory -Force $dst | Out-Null
Copy-Item -Recurse -Force "$src\my-writing-guide" $dst
Copy-Item -Recurse -Force "$src\deep-research" $dst
```

重新加载或新开 DSH 会话后，应能看到 `deep-research` 与 `my-writing-guide`。

### Python 依赖

搜索和 PDF 截字检查需要 Python。已在 Windows + CPython 3.12.16 上验证：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\.dsh\skills\deep-research\requirements.txt
```

`deep-research\requirements.txt` 包含 `ddgs`、`baidusearch`、`beautifulsoup4` 和 `pymupdf`。只使用 `my-writing-guide` 时不需要安装搜索依赖；仅 PDF/DOCX 截字检查需要 `requirements-optional.txt` 中的 `pymupdf`。搜索脚本的运行与自检：

```powershell
$py = '.\.venv\Scripts\python.exe'
$search = '.\.dsh\skills\deep-research\scripts\parallel_search.py'
& $py $search --health-check-only
& $py $search '人工智能' 'AI regulation' --max-results 5 --mode adaptive
```

PDF 文本层完整性检查：

```powershell
& $py '.\.dsh\skills\my-writing-guide\scripts\check_pdf_text.py' 'report.pdf' 'report.final.md'
```

退出码：`0` 全部找到，`1` 有内容缺失，`2` 参数、文件或依赖错误。

## 路径约定

当前备份保留了原项目 `D:\proj\reports` 的运行约定：

- 最终报告与成品直接输出到项目根目录，例如 `{filename}.final.md`，不再嵌套 `reports\`。
- 中间产物统一放在 `tmp\{filename}\`：研究状态 `.research_state.md`、大纲、分章稿、引用、素材与深读笔记、审查记录等；项目根目录只保留成品。
- `deep-research\SKILL.md` 中的 PowerShell 示例以及 `my-writing-guide` 的路径说明使用了 `D:\proj\reports` 和工作区 `.venv` 的绝对路径。

恢复到同一路径的 Windows 工作区时可直接使用；如果用于其他目录、其他机器或非 Windows 环境，请将这些路径替换为目标工作区与实际的 Python 解释器路径，再加载技能。OneDrive 中的原始 skill 不在本仓库备份范围内。
