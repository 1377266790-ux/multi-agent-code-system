# Multi-Agent Code Intelligence System (MACIS)

三 Agent 闭环协作的代码审查与自动重构系统。

## 架构

```
代码输入 → [Agent 1: 代码分析] → [Agent 2: 自动重构] → [Agent 3: 质量审查] → 报告输出
              ↑                                                        ↓
              └──────────────── 反馈闭环 ─────────────────────────────┘
```

| Agent | 职责 | 核心能力 |
|-------|------|---------|
| 1. Analyzer | 深度代码扫描 | 识别安全漏洞、Bug 风险、技术债、性能问题 |
| 2. Refactor | 自动生成修复 | 最小化 diff、保持接口兼容、安全关键处加注释 |
| 3. Reviewer | 质量审查 | 逐条验证修复的正确性、检查是否引入新问题 |

## 解决的问题

- 人工代码审查耗时长、标准不一致
- 技术债累积后重构成本指数增长
- 安全漏洞上线前未被发现导致生产事故

## 快速开始

```bash
pip install -r requirements.txt
export DEEPSEEK_API_KEY=sk-...
python main.py

# 也可用其他 provider
python main.py --provider openai   # OpenAI
python main.py --provider anthropic  # Claude
```

## 使用

```bash
python main.py                          # 分析 demo_project/
python main.py --dir /path/to/project   # 分析指定目录
python main.py --file code.py           # 分析单个文件
python main.py --output ./reports       # 指定输出目录
```

## 输出

- `output/report.html` — 可视化 HTML 报告
- `output/results.json` — 完整结构化数据
