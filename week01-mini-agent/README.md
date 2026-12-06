# W1 · Mini-Agent 内核

> 目标：不用任何 Agent 框架，从零实现一个能跑通多步工具调用的 ReAct 内核。
> 周期：2026-12-03（周四）～ 12-09（周三）｜主投岗位：Agent 开发

## 本周要真正搞懂的 5 件事

1. **消息协议**：system / user / assistant / tool 四种角色怎么拼成上下文，为什么工具结果必须以 `role="tool"` 回填。
2. **Function Calling**：工具描述本质是 JSON Schema，模型输出的是结构化的 `tool_calls`，不是自然语言。
3. **ReAct 循环**：`LLM 思考 → 产出 tool_call → 执行工具 → 回填结果 → 再思考`，直到模型给出最终答案。
4. **流式输出**：`stream=True` 下增量 token 怎么处理、工具调用怎么在流里拼装。
5. **失败处理**：未知工具、参数错误、超时、循环超限——这周先把坑记下来，W2 系统化解决。

## 环境准备（10 分钟）

```bash
cd agent-journey/week01-mini-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入任意 OpenAI 兼容 API（DeepSeek / Qwen / OpenAI 均可）
```

## 目录结构

```
week01-mini-agent/
├── README.md            # 本文件
├── requirements.txt
├── .env.example
├── src/
│   ├── llm.py            # ✅ 已实现：统一 LLM 客户端（OpenAI 兼容协议）
│   ├── tools.py          # ✅ 已实现：工具注册表 + 3 个示例工具
│   ├── agent.py          # 🔧 你来写：ReAct 主循环（TODO）
│   └── cli.py            # 🔧 你来写：命令行入口（TODO）
└── tests/
    └── test_tools.py     # ✅ 已实现：工具层单测，先跑通它建立信心
```

## 三天动手节奏

**Day 1（周一）｜跑通已知部分**
1. 完成环境准备，`cp .env.example .env` 并填 API Key。
2. `pytest tests/ -v` — 确认工具层测试全绿。
3. 阅读 `src/llm.py` 和 `src/tools.py`，在纸上画出一次工具调用的完整消息序列。

**Day 2（周二）｜手写 ReAct 循环（核心）**
1. 打开 `src/agent.py`，按 TODO 逐段实现。提示：
   - 维护 `messages` 列表，首条是 system prompt。
   - 调 `llm.chat(messages, tools=...)`，拿到 `response`。
   - 若 `response.tool_calls` 非空：遍历每个调用，`dispatch(name, args)`，把结果以 `role="tool"`、`tool_call_id` 回填。
   - 若为空：把 `response.content` 作为最终答案返回。
   - 加 `max_steps` 防止死循环。
2. 手动用 Python 跑 3 步链式任务，例如："读 README.md，算出其中所有两位数的和，再把结果写入 result.txt"。

**Day 3（周三）｜CLI + 测试 + 打 tag**
1. 实现 `src/cli.py`，支持 `python -m src.cli "你的问题"`。
2. 为 `agent.py` 写至少 3 个单测（可用 mock 的 LLM 返回，避免烧 token）。
3. `git init && git add . && git commit -m "mini-agent v0.1" && git tag v0.1`

**Day 4（周四）｜写文章** — 按 `docs/article-outline.md` 的结构写。

**Day 5（周五）｜发布 + 收集反馈**，发到公众号/朋友圈/技术群，记录被问到的问题。

**周末｜查漏 + 为 W2（RAG）做准备**：把本周踩的坑列进文章，思考"如果工具结果很大，上下文怎么办"——这是 W2 的入口。

## 验收清单（DoD）

- [ ] `pytest tests/ -v` 全绿
- [ ] CLI 能跑通至少 3 步连续工具调用
- [ ] 有 git tag `v0.1`
- [ ] 文章草稿完成并发布
- [ ] 能对着代码讲清每一条消息为什么存在

## 本周禁用

- 禁止使用 LangChain / LangGraph / OpenAI Agents SDK 等任何框架。
- 禁止让 AI 直接生成 `agent.py` 的核心循环（可以问思路，但代码自己敲）。

这是你后面 7 周所有项目的地基，慢就是快。
