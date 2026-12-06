"""工具层的单元测试 —— 已实现，先跑通它建立信心。

运行：pytest tests/test_tools.py -v
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tools import get_tool_schemas, dispatch, REGISTRY


def test_registry_has_tools():
    assert len(REGISTRY) >= 3
    assert len(get_tool_schemas()) == len(REGISTRY)


def test_schema_shape():
    for schema in get_tool_schemas():
        assert schema["type"] == "function"
        assert "name" in schema["function"]
        assert "parameters" in schema["function"]


def test_calculator():
    assert dispatch("calculator", '{"expression": "(12+34)*2"}') == "92"
    assert "Error" in dispatch("calculator", '{"expression": "__import__(\'os\')"}')


def test_unknown_tool():
    assert "unknown tool" in dispatch("no_such_tool", "{}")


def test_bad_json():
    assert "Error" in dispatch("calculator", "not json")
