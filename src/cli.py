"""命令行入口 —— 本周由你实现。

目标：支持 `python -m src.cli "你的问题"`，打印 agent 执行过程与最终答案。
"""

import sys

from .agent import run_agent


def main() -> None:
    # TODO: 从 sys.argv[1] 读取用户输入；没有参数时进入交互模式（input 循环，输入 exit 退出）。
    # 调用 run_agent(task) 并打印结果。
    args = sys.argv[1:]
    if args:
        task = " ".join(args)
        print(run_agent(task))
        return

    print("进入交互模式，输入 exit 退出")
    while True:
        try:
            task = input("you> ").strip()
        except  (EOFError, KeyboardInterrupt):
            print()
            break

        if not task:
            continue
        if task.lower() in {"exit","quit"}:
            break

        print(run_agent(task))

if __name__ == "__main__":
    main()
