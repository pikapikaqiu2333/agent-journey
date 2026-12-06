"""ReAct 主循环 —— 本周由你亲手实现。

不要看任何框架的源码，就照着下面的流程自己敲一遍。写完后你会真正理解
LangGraph / OpenAI Agents SDK 帮你封装掉的到底是什么。

流程：
    messages = [system, user]
    loop:
        1. response = llm.chat(messages, tools=tool_schemas)
        2. 若 response.tool_calls 为空 -> 返回 response.content 作为最终答案
        3. 否则：把 response 转成 assistant 消息加入 messages
        4. 遍历每个 tool_call:
             result = dispatch(name, arguments)
             messages.append({"role": "tool", "tool_call_id": ..., "content": result})
        5. 回到 1（用 max_steps 防止死循环）

提示：
- OpenAI 格式下 assistant 消息需要在 model_dump/exclude 后加入，保留 tool_calls 字段。
  可用 response.model_dump(exclude_none=True) 观察结构。
- tool 消息的 tool_call_id 必须和 tool_call.id 对应，否则 API 会报错。
"""

from .llm import LLM
from .tools import get_tool_schemas, dispatch

SYSTEM_PROMPT = """你是一个能使用工具的助手。你可以调用工具来完成任务。
当工具返回结果后，继续思考，直到能给出最终答案。
如果需要多步操作，请一步步调用工具。"""


def run_agent(user_input: str, max_steps: int = 8, verbose: bool = True) -> str:
    """运行 ReAct 循环，返回最终答案字符串。

    Args:
        user_input: 用户输入的任务
        max_steps: 最大循环轮数，防止无限循环
        verbose: 是否打印每一步的思考与工具调用（学习阶段建议 True）

    Returns:
        最终答案
    """
    llm = LLM()
    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]
    tools = get_tool_schemas()

    # TODO 1: 实现下面的循环。删除 raise 后开始写。
    # 每一步建议打印：第几轮、模型是否要调工具、调了什么、结果是什么。
    # 这样你在写文章时能贴出真实的执行轨迹。
    for step in range(max_steps):
        response = llm.chat(messages, tools=tools)
        if response.tool_calls:
            messages.append({"role": "assistant", **response.model_dump(exclude_none=True)})
            for tool_call in response.tool_calls:
                result = dispatch(tool_call.function.name, tool_call.function.arguments)
                messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})
                if verbose:
                    print(f"第 {step+1} 轮，调用了工具 {tool_call.function.name}，参数 {tool_call.function.arguments}!")
                    preview = result[:200] + "..." if len(result) > 200 else result
                    print(f"工具返回了 {preview}")
        else:
            return response.content
    return "Error: 达到最大步数"
