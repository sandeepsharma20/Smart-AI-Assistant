import ast
import operator

from langchain_core.tools import tool
from pydantic import BaseModel, Field


class CalculatorInput(BaseModel):

    expression: str = Field(
        description="Mathematical expression to calculate, such as 25 * 40"
    )


# Allowed mathematical operations
operators = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg
}


def safe_calculate(expression):

    tree = ast.parse(expression, mode="eval")

    def evaluate(node):

        if isinstance(node, ast.Expression):
            return evaluate(node.body)

        if isinstance(node, ast.Constant):
            if type(node.value) in (int, float):
                return node.value
            raise ValueError("Invalid number")

        if isinstance(node, ast.BinOp):
            op_type = type(node.op)

            if op_type not in operators:
                raise ValueError("Unsupported operator")

            left = evaluate(node.left)
            right = evaluate(node.right)

            return operators[op_type](left, right)

        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)

            if op_type not in operators:
                raise ValueError("Unsupported operator")

            return operators[op_type](evaluate(node.operand))

        raise ValueError("Invalid expression")


    return evaluate(tree)


@tool(args_schema=CalculatorInput)
def calculator(expression: str) -> str:
    """Calculate mathematical expressions involving numbers and arithmetic operators."""

    try:
        return str(safe_calculate(expression))

    except ZeroDivisionError:
        return "Cannot divide by zero."

    except Exception:
        return "Invalid mathematical expression."