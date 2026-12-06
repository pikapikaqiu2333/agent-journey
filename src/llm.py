"""统一的 LLM 客户端，基于 OpenAI 兼容协议。

支持任意 OpenAI-compatible 服务：DeepSeek / Qwen / Moonshot / OpenAI。
你不需要修改本文件，它是你手写 ReAct 循环时调用的底层接口。
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class LLM:
    def __init__(self, model: str | None = None):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        )
        self.model = model or os.getenv("MODEL_NAME", "gpt-4o-mini")

    def chat(self, messages: list[dict], tools: list[dict] | None = None, stream: bool = False):
        """调用 chat completions，返回 message 对象。

        Args:
            messages: OpenAI 格式的消息列表
            tools: 工具 schema 列表（tools.py 中 get_tool_schemas() 的返回值）
            stream: 是否流式返回

        Returns:
            stream=False -> message 对象（可能含 tool_calls）
            stream=True  -> 生成器，逐块 yield delta
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        if stream:
            return self.client.chat.completions.create(**kwargs, stream=True)
        return self.client.chat.completions.create(**kwargs).choices[0].message
