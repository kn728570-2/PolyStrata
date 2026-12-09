"""Bounded exact arithmetic evaluator for the frozen public witness projection."""
import ast
from fractions import Fraction
from math import gcd, floor
import operator

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
     ast.Div:operator.truediv,ast.Pow:operator.pow}
FUNCS={"gcd":gcd,"floor":floor,"min":min,"max":max,"mod":operator.mod}
def evaluate(text):
    if len(text)>2000:
        raise ValueError("expression too long")
    def walk(n):
        if isinstance(n,ast.Constant) and type(n.value) is int:
            return Fraction(n.value)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            return (-1 if isinstance(n.op,ast.USub) else 1)*walk(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            a,b=walk(n.left),walk(n.right)
            if isinstance(n.op,ast.Pow):
                if b.denominator!=1 or abs(b)>64:
                    raise ValueError("invalid exponent")
                return a**int(b)
            return OPS[type(n.op)](a,b)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUNCS and not n.keywords:
            args=[walk(a) for a in n.args]
            if n.func.id=="gcd":
                if any(a.denominator!=1 for a in args):
                    raise ValueError("gcd needs integers")
                args=[int(a) for a in args]
            return Fraction(FUNCS[n.func.id](*args))
        raise ValueError("unsupported witness expression")
    return walk(ast.parse(text.replace("^","**"),mode="eval").body)

def qualify(check,witness):
    cases=witness["case_values"]
    check(len(cases)==len({c["id"] for c in cases})==65,"witness census")
    check(witness["handheld_pass"]==witness["desktop_pass"]==65,"retained witness provenance")
    for case in cases:
        check(evaluate(case["expression"])==Fraction(case["exact"]),case["id"])
