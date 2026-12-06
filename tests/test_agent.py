"""
agent.py 的单元测试：用假 LLM 验证 ReAct 循环的正确性，不依赖 OpenAI API。

运行：
    .venv/bin/python -m pytest tests/test_agent.py -v

思路：
    run_agent 内部会自己创建 LLM() 并调用网络。测试时把 LLM 换成假的
    （MagicMock），让它按预设顺序返回假 message，就能验证消息拼接逻辑，
    既不需要 API Key，也不烧 token。
"""

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# pytest 从项目根目录运行时，根目录不一定在 sys.path 里。
# 把 week01-mini-agent 目录加进去，下面才能 `from src.agent import ...`。
# 这一行和 tests/test_tools.py 里的写法保持一致。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agent import run_agent


# 模拟 OpenAI 返回的一个 tool_call。
# 真实对象的顶层只有 id / function / type，name 和 arguments 在 .function 下面：
#   tool_call.id / tool_call.function.name / tool_call.function.arguments
# 之前把 name/arguments 放在顶层，导致 mock 测试通过但真实 API 报 AttributeError，
# 所以这里必须按真实层级来造。
# 注意 arguments 是 JSON 字符串（不是 dict），这与真实 API 一致。
def fake_tool_call(name, args, call_id="call_1"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=args),
    )


class FakeMessage(SimpleNamespace):
    """模拟 LLM 返回的 message：既有 .content / .tool_calls 属性，也有 .model_dump()。"""

    def model_dump(self, exclude_none: bool = False) -> dict[str, object]:
        # agent.py 会调用 response.model_dump(exclude_none=True) 把 message 转成 dict。
        # 真实 OpenAI message 的 dump 结构就是：role + tool_calls 列表。
        # tool_calls 里每个元素又有 id / type / function{name, arguments}。
        data: dict[str, object] = {
            "content": self.content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in (self.tool_calls or [])
            ],
        }
        # exclude_none=True 时丢掉值为 None 的键。
        # 模型要调工具时 content 是 None，所以真实 dump 里通常没有 content。
        if exclude_none:
            data = {k: v for k, v in data.items() if v is not None}
        return data


def test_no_tool_call_returns_content():
    """场景 1：模型直接回答，不调工具 —— 循环只跑一轮。"""
    fake_llm = MagicMock()
    # return_value：每次 chat() 都返回同一个假 message
    fake_llm.chat.return_value = FakeMessage(tool_calls=[], content="直接回答")

    # 注意 patch 的是 src.agent.LLM，不是 src.llm.LLM：
    # agent.py 用 `from .llm import LLM`，名字在导入时就绑定到 agent 模块了。
    with patch("src.agent.LLM", return_value=fake_llm):
        result = run_agent("你好", verbose=False)

    # 返回值就是模型的 content；chat 只被调用一次，说明没有进入第二轮。
    assert result == "直接回答"
    assert fake_llm.chat.call_count == 1


def test_tool_call_then_final_answer():
    """场景 2：第一轮要调工具，第二轮给最终答案 —— 验证完整的消息序列。"""
    tool_call = fake_tool_call("calculator", '{"expression": "(12+34)*2"}')
    first = FakeMessage(tool_calls=[tool_call], content=None)
    second = FakeMessage(tool_calls=[], content="最终答案")
    fake_llm = MagicMock()
    # side_effect：按列表顺序返回，第一次 first，第二次 second
    fake_llm.chat.side_effect = [first, second]

    with patch("src.agent.LLM", return_value=fake_llm):
        # 顺便把 dispatch 也换掉，避免真的去执行计算器工具。
        # as fake_dispatch 拿到这个假函数，待会可以检查它被怎么调用的。
        with patch("src.agent.dispatch", return_value="92") as fake_dispatch:
            result = run_agent("算一下", verbose=False)
            # 断言 agent 把工具名和 JSON 字符串参数原样传给了 dispatch
            fake_dispatch.assert_called_once_with(
                "calculator", '{"expression": "(12+34)*2"}'
            )

    assert result == "最终答案"
    assert fake_llm.chat.call_count == 2

    # call_args_list 记录每一次 chat() 的实参；[1] 是第二轮，args[0] 是 messages 列表。
    second_messages = fake_llm.chat.call_args_list[1].args[0]
    # 第二轮上下文里应该有一条 role="tool" 的消息，且 id 与 tool_call.id 对应。
    tools_msgs = [m for m in second_messages if m["role"] == "tool"]
    assert len(tools_msgs) == 1
    assert tools_msgs[0]["tool_call_id"] == "call_1"
    assert tools_msgs[0]["content"] == "92"

    # 关键回归断言：assistant 消息的 tool_calls 必须在顶层，
    # 不能被塞进 content 里，否则 OpenAI API 会拒绝这个消息序列。
    assistant_msgs = [m for m in second_messages if m["role"] == "assistant"]
    assert "tool_calls" in assistant_msgs[0]


def test_multiple_tool_calls_in_one_round():
    """场景 3：模型一轮里同时发起两个 tool_call —— 每个都要回填一条 tool 消息。"""
    calls = [
        fake_tool_call("calculator", '{"expression": "1+1"}', "a"),
        fake_tool_call("calculator", '{"expression": "2+2"}', "b"),
    ]
    fake_llm = MagicMock()
    fake_llm.chat.side_effect = [
        FakeMessage(content=None, tool_calls=calls),
        FakeMessage(content="都算完了", tool_calls=[]),
    ]

    with patch("src.agent.LLM", return_value=fake_llm):
        # side_effect 也可以是列表：两个工具调用按顺序返回 "2" 和 "4"
        with patch("src.agent.dispatch", side_effect=["2", "4"]):
            result = run_agent("算两道题", verbose=False)

    assert result == "都算完了"
    second_messages = fake_llm.chat.call_args_list[1].args[0]
    tool_msgs = [m for m in second_messages if m["role"] == "tool"]
    # 用列表推导取出所有 tool_call_id，检查顺序和数量都正确
    assert [m["tool_call_id"] for m in tool_msgs] == ["a", "b"]


def test_max_steps_stops_loop():
    """场景 4：模型永远要调工具 —— max_steps 必须让循环停下来，防止死循环。"""
    fake_llm = MagicMock()
    # return_value 让每次 chat() 都返回"还要调工具"，循环永远不会自然结束
    fake_llm.chat.return_value = FakeMessage(
        content=None, tool_calls=[fake_tool_call("get_time", "{}")]
    )

    with patch("src.agent.LLM", return_value=fake_llm):
        with patch("src.agent.dispatch", return_value="2026-12-04"):
            result = run_agent("一直调工具", max_steps=3, verbose=False)

    assert result == "Error: 达到最大步数"
    assert fake_llm.chat.call_count == 3
