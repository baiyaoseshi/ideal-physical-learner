"""枚举 Jot 算子，并在有步数上限的 SKI 解释器中试运行。

Python 3.10+，只用标准库。直接运行演示，也可用 --limit 4095 --steps 256。
Jot 由 Chris Barker 提出。编码参考
https://hemann.pl/22SU-CS4400/lec/combinatory_logic/
https://en.wikipedia.org/wiki/Iota_and_Jot
本文件是独立实现。二元组 (f, x) 表示把 f 作用于 x。
"""

from argparse import ArgumentParser
from itertools import count, islice


def decode(bits):
    """把任意有限 01 串转换为 SKI 表达式。"""
    term = "I"
    for bit in bits:
        if bit == "0":
            term = ((term, "S"), "K")
        elif bit == "1":
            term = ("S", ("K", term))
        else:
            raise ValueError("只接受字符 0 和 1")
    return term


def operators():
    """按正整数递增枚举。所有 SK 编码都以 1 开头，无需补前导零。"""
    for n in count(1):
        bits = format(n, "b")
        yield n, bits, decode(bits)


def head(term, *args, steps=256):
    """按需归约到头部，返回 (结果, 归约次数)。不强行求值未用到的参数。

    头部已无可用规则时停止，内部子式仍可含未执行的计算。
    步数只计 SKI 归约，不能代表整个解释器的物理开销。
    """
    stack = list(reversed(args))
    used = 0
    while True:
        while isinstance(term, tuple):
            term, arg = term
            stack.append(arg)
        if term not in ("I", "K", "S") or len(stack) < {"I": 1, "K": 2, "S": 3}[term]:
            while stack:
                term = (term, stack.pop())
            return term, used
        if used >= steps:
            raise TimeoutError("本次预算耗尽，尚不能判定是否会停机")
        used += 1
        if term == "I":
            term = stack.pop()
        elif term == "K":
            term = stack.pop()
            stack.pop()
        else:
            f, g, x = stack.pop(), stack.pop(), stack.pop()
            term = ((f, x), (g, x))


def boolean_tables(false, true, limit, steps):
    """把已经找到的选右、选左算子当作假、真。四次调用均返回标记才收录。"""
    zero, one = decode(false), decode(true)
    for n, bits, program in islice(operators(), limit):
        table = []
        for a, b in ((zero, zero), (zero, one), (one, zero), (one, one)):
            try:
                value, _ = head(program, a, b, "1", "0", steps=steps)
            except TimeoutError:
                break
            if value not in ("0", "1"):
                break
            table.append(value)
        if len(table) == 4:
            yield n, bits, "".join(table)


def demo(limit, steps):
    # 用两个不带规则的符号作输入，检查是否恰好返回其中之一。
    found = {}
    exhausted = 0
    for n, bits, program in islice(operators(), limit):
        try:
            result, cost = head(program, "x", "y", steps=steps)
        except TimeoutError:
            exhausted += 1
            continue
        if result in ("x", "y") and result not in found:
            found[result] = (n, bits, cost)
            print(f"编号 {n}，编码 {bits}，输入 x 和 y，返回 {result}，用了 {cost} 步")
    print(f"共枚举 {limit} 个程序，其中 {exhausted} 个未在 {steps} 步内得到头部结果。")
    if "x" in found and "y" in found:
        print("第二遍用选右表示假，选左表示真。输入按 00、01、10、11 排列。")
        seen = set()
        for n, bits, table in boolean_tables(found["y"][1], found["x"][1], limit, steps):
            if table not in seen:
                seen.add(table)
                print(f"编号 {n}，编码 {bits}，输出表 {table}")
    return found


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=1023)
    ap.add_argument("--steps", type=int, default=128)
    options = ap.parse_args()
    if options.limit < 1 or options.steps < 1:
        ap.error("limit 与 steps 都要取正整数")
    demo(options.limit, options.steps)
