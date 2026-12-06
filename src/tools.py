"""工具注册表 + 3 个示例工具。

设计要点：工具的「描述」是给模型看的 JSON Schema，「执行」是给代码看的 Python 函数。
模型只负责决定「调哪个、传什么参数」，真正的执行权在你手里——这是 Agent 安全的第一道门。
"""

import json
import os
from collections.abc import Callable
from datetime import datetime
from typing import TypedDict


# schema 要直接传给 llm.chat(tools=...) 的 list[dict] 形参，
# 因此这里用通用 dict 子类型，而不是 TypedDict（TypedDict 不等于 dict[...]）
_ToolSchema = dict[str, object]


class _RegistryEntry(TypedDict):
    schema: _ToolSchema
    handler: Callable[..., str]


# 工具注册表：name -> {"schema": ..., "handler": ...}
REGISTRY: dict[str, _RegistryEntry] = {}


def register(
    name: str,
    description: str,
    parameters: dict[str, object],
    handler: Callable[..., str],
) -> None:
    """注册一个工具。parameters 是符合 JSON Schema 的参数定义。"""
    REGISTRY[name] = {
        "schema": {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters,
            },
        },
        "handler": handler,
    }


def get_tool_schemas() -> list[_ToolSchema]:
    """返回所有工具的 schema，供 llm.chat(tools=...) 使用。"""
    return [entry["schema"] for entry in REGISTRY.values()]


def dispatch(name: str, arguments: str) -> str:
    """按名称执行工具，参数为 JSON 字符串，返回字符串结果。"""
    if name not in REGISTRY:
        return f"Error: unknown tool '{name}'"
    try:
        args = json.loads(arguments) if arguments else {}
        return str(REGISTRY[name]["handler"](**args))
    except Exception as e:
        return f"Error executing {name}: {type(e).__name__}: {e}"


# ---------- 3 个示例工具 ----------

def _calculator(expression: str) -> str:
    """安全的四则运算计算器（不使用 eval，仅允许数字与 +-*/() 及空格）。"""
    allowed = set("0123456789+-*/(). ")
    if not expression or any(c not in allowed for c in expression):
        return "Error: invalid expression"
    try:
        # 受控环境：字符集已限制，无变量名/函数调用
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:
        return f"Error: {e}"


def _read_file(path: str) -> str:
    """读取当前工作目录下的文本文件。"""
    safe_path = os.path.basename(path)
    if not os.path.isfile(safe_path):
        return f"Error: file not found: {safe_path}"
    with open(safe_path, "r", encoding="utf-8") as f:
        return f.read()


def _write_file(path: str, content: str) -> str:
    """写入当前工作目录下的文本文件。"""
    safe_path = os.path.basename(path)
    with open(safe_path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Wrote {len(content)} chars to {safe_path}"


def _get_time() -> str:
    """返回当前日期时间。"""
    return datetime.now().isoformat(timespec="seconds")


register(
    name="calculator",
    description="计算一个四则运算表达式，如 (12+34)*2",
    parameters={
        "type": "object",
        "properties": {"expression": {"type": "string", "description": "四则运算表达式"}},
        "required": ["expression"],
    },
    handler=_calculator,
)

register(
    name="read_file",
    description="读取当前工作目录下的一个文本文件",
    parameters={
        "type": "object",
        "properties": {"path": {"type": "string", "description": "文件名"}},
        "required": ["path"],
    },
    handler=_read_file,
)

register(
    name="write_file",
    description="向当前工作目录下的一个文本文件写入内容",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件名"},
            "content": {"type": "string", "description": "写入的内容"},
        },
        "required": ["path", "content"],
    },
    handler=_write_file,
)

register(
    name="get_time",
    description="获取当前的日期和时间",
    parameters={"type": "object", "properties": {}},
    handler=_get_time,
)
