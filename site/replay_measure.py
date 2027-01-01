"""A bounded interpreter for numerical measurements over recorded JSON objects."""

import ast as _measure_ast
import math as _measure_math
import operator as _measure_op
import re as _measure_re


_MEASURE_AGG = {
    "mean",
    "median",
    "sum",
    "min",
    "max",
    "rate",
    "count",
    "distinct",
    "quantile",
    "weighted_mean",
}
_MEASURE_OPS = {
    _measure_ast.Add: _measure_op.add,
    _measure_ast.Sub: _measure_op.sub,
    _measure_ast.Mult: _measure_op.mul,
    _measure_ast.Div: _measure_op.truediv,
    _measure_ast.Pow: _measure_op.pow,
}
_MEASURE_COMPARE = {
    _measure_ast.Eq: _measure_op.eq,
    _measure_ast.NotEq: _measure_op.ne,
    _measure_ast.Lt: _measure_op.lt,
    _measure_ast.LtE: _measure_op.le,
    _measure_ast.Gt: _measure_op.gt,
    _measure_ast.GtE: _measure_op.ge,
}


def _measure_number(x):
    if type(x) is int and x.bit_length() <= 1023:
        return x
    if type(x) is float and _measure_math.isfinite(x):
        return x
    raise ValueError("Expected a finite number")


def _measure_bool(x):
    if type(x) is not bool:
        raise ValueError("Expected a boolean condition")
    return x


def _measure_kind(x):
    if type(x) in (bool, str):
        return type(x)
    _measure_number(x)
    return float


def _measure_label(text):
    if (
        type(text) is not str
        or len(text) > 128
        or not _measure_re.fullmatch(r"[\w .,:+%/-]*", text)
        or any(s in text for s in ("://", "..", "__"))
    ):
        raise ValueError("Invalid measurement label")


def _measure_path(path):
    _measure_label(path)
    if path.count(".") >= 12 or not all(k.strip() for k in path.split(".")):
        raise ValueError("Invalid column path")


def _measure_parse(expression, condition=False, size=1):
    import keyword
    import unicodedata

    ast = _measure_ast
    if (
        type(expression) is not str
        or not 1 <= len(expression) <= 512
        or any(c in expression for c in ("#", "\\", "__", "\n", "\r"))
        or not expression.isprintable()
    ):
        raise ValueError("Invalid measurement expression")
    expression = expression.strip()
    try:
        root = ast.parse(expression, mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("Invalid measurement syntax") from exc
    nodes = list(ast.walk(root))
    if len(nodes) > 128 or size > 250_000 or size * len(nodes) > 6_000_000:
        raise ValueError("Measurement exceeds the computation limit")
    # Python normalizes bare identifiers. Require field('…') for exact JSON keys
    # which would otherwise be silently rewritten as different column names.
    for node in nodes:
        if (
            not expression.isascii()
            and isinstance(node, ast.Name)
            and ast.get_source_segment(expression, node) != node.id
        ):
            raise ValueError("Use field() for identifiers changed by normalization")
    references = 0

    def check(node, row, depth=0):
        nonlocal references
        if depth > 16:
            raise ValueError("Measurement is nested too deeply")

        def child(arg):
            return check(arg, row, depth + 1)

        def dependent(arg, in_row):
            before = references
            arg = check(arg, in_row, depth + 1)
            if references == before:
                raise ValueError("Expected an argument depending on observations")
            return arg

        if isinstance(node, ast.Constant):
            if type(node.value) is str:
                _measure_label(node.value)
            else:
                _measure_kind(node.value)
        elif isinstance(node, ast.Name) and row:
            if "__" in node.id or keyword.iskeyword(node.id):
                raise ValueError("Invalid column name")
            references += 1
        elif isinstance(node, ast.BinOp) and type(node.op) in _MEASURE_OPS:
            for operand in (node.left, node.right):
                if isinstance(operand, ast.Constant):
                    _measure_number(operand.value)
            if isinstance(node.op, ast.Pow) and not (
                isinstance(node.right, ast.Constant)
                and type(node.right.value) is int
                and node.right.value == 2
            ):
                raise ValueError("Only literal squares are supported")
            node.left, node.right = child(node.left), child(node.right)
        elif isinstance(node, ast.UnaryOp) and isinstance(
            node.op, (ast.UAdd, ast.USub, ast.Not)
        ):
            node.operand = child(node.operand)
        elif isinstance(node, ast.BoolOp):
            node.values = [dependent(v, row) for v in node.values]
        elif isinstance(node, ast.Compare) and all(
            type(op) in _MEASURE_COMPARE for op in node.ops
        ):
            node.left = child(node.left)
            node.comparators = [child(v) for v in node.comparators]
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and not node.keywords
        ):
            name, args = node.func.id, node.args
            if match := _measure_re.fullmatch(r"p(100|[1-9]?[0-9])", name):
                name = node.func.id = "quantile"
                args.append(ast.Constant(int(match[1]) / 100))
            if (
                name == "field"
                and row
                and len(args) == 1
                and isinstance(args[0], ast.Constant)
            ):
                path = args[0].value
                _measure_path(path)
                references += 1
                if (
                    path.isidentifier()
                    and not keyword.iskeyword(path)
                    and unicodedata.normalize("NFKC", path) == path
                ):
                    return ast.Name(id=path, ctx=ast.Load())
            elif name in _MEASURE_AGG and not row:
                if name == "count" and not args:
                    references += 1
                    return node
                if len(args) != (2 if name in ("weighted_mean", "quantile") else 1):
                    raise ValueError(f"Wrong number of arguments to {name}")
                for i, arg in enumerate(args):
                    if i == 1 and name == "quantile":
                        if (
                            not isinstance(arg, ast.Constant)
                            or not 0 <= _measure_number(arg.value) <= 1
                        ):
                            raise ValueError(
                                "Quantile must be a number between 0 and 1"
                            )
                        continue
                    args[i] = dependent(arg, True)
            elif name == "where" and len(args) == 3:
                args[0] = dependent(args[0], row)
                args[1:] = [child(arg) for arg in args[1:]]
            elif name in ("abs", "sqrt") and len(args) == 1:
                node.args = [child(arg) for arg in args]
            else:
                raise ValueError("Unsupported function or nested aggregate")
        else:
            raise ValueError("Unsupported measurement syntax")
        return node

    result = check(root, condition)
    if not references:
        raise ValueError("Measurement does not depend on observations")
    return result


def canonical_measure(expression: str) -> str:
    return _measure_ast.unparse(_measure_parse(expression))


def canonical_condition(condition: str) -> str:
    return _measure_ast.unparse(_measure_parse(condition, condition=True))


def measure_field(row, path: str):
    """Read one scalar from a validated dotted JSON object path."""
    _measure_path(path)
    return _measure_read(row, path)


def _measure_read(row, path, kinds=None):
    value = row
    keys = path.split(".")
    for i, key in enumerate(keys):
        if type(value) is not dict or key not in value:
            raise ValueError(f"Missing measurement column: {path}")
        if i + 1 < len(keys) and ".".join(keys[i:]) in value:
            raise ValueError(f"Ambiguous measurement column: {path}")
        value = value[key]
    kind = _measure_kind(value)
    if kinds is not None and kinds.setdefault(path, kind) != kind:
        raise ValueError(f"Inconsistent types for measurement column: {path}")
    return value


def _measure_sum(values):
    total = (
        sum(values)
        if all(type(v) is int for v in values)
        else _measure_math.fsum(values)
    )
    return _measure_number(total)


def _measure_reduce(name, args, rows, kinds):
    if not args:
        return len(rows)
    values = [_measure_value(args[0], r, kinds) for r in rows]
    n = len(values)
    if name in ("rate", "count"):
        hits = sum(_measure_bool(x) for x in values)
        return hits / n if name == "rate" else hits
    if name == "distinct":
        # Numeric IDs can share hashes. Sorting bounds work even on such data.
        values.sort()
        return 1 + sum(a != b for a, b in zip(values, values[1:]))
    for x in values:
        _measure_number(x)
    if name == "min":
        return min(values)
    if name == "max":
        return max(values)
    if name in ("median", "quantile"):
        q = 0.5 if name == "median" else args[1].value
        values.sort()
        pos = q * (n - 1)
        lo, hi = int(pos), _measure_math.ceil(pos)
        if lo == hi:
            return values[lo]
        return values[lo] * (hi - pos) + values[hi] * (pos - lo)
    if name == "weighted_mean":
        weights = [_measure_number(_measure_value(args[1], r, kinds)) for r in rows]
        denominator = _measure_sum(weights)
        if min(weights) < 0 or denominator <= 0:
            raise ValueError("Expected nonnegative weights with a positive total")
        return (
            _measure_sum([_measure_number(x * w) for x, w in zip(values, weights)])
            / denominator
        )
    total = _measure_sum(values)
    return total / n if name == "mean" else total


def _measure_value(node, source, kinds):
    ast = _measure_ast
    if isinstance(node, ast.Name):
        return _measure_read(source, node.id, kinds)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        x = _measure_value(node.operand, source, kinds)
        if isinstance(node.op, ast.Not):
            return not _measure_bool(x)
        return (
            -_measure_number(x) if isinstance(node.op, ast.USub) else _measure_number(x)
        )
    if isinstance(node, ast.BinOp):
        left = _measure_number(_measure_value(node.left, source, kinds))
        right = _measure_number(_measure_value(node.right, source, kinds))
        return _measure_number(_MEASURE_OPS[type(node.op)](left, right))
    # Evaluate every branch. An unselected value may still be corrupt evidence.
    if isinstance(node, ast.BoolOp):
        values = [_measure_bool(_measure_value(x, source, kinds)) for x in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.Compare):
        a = _measure_value(node.left, source, kinds)
        result = True
        for op, operand in zip(node.ops, node.comparators):
            b = _measure_value(operand, source, kinds)
            if _measure_kind(a) != _measure_kind(b) or (
                type(a) in (str, bool) and not isinstance(op, (ast.Eq, ast.NotEq))
            ):
                raise ValueError("Incompatible comparison")
            result &= _MEASURE_COMPARE[type(op)](a, b)
            a = b
        return result

    name = node.func.id
    if name == "field":
        return _measure_read(source, node.args[0].value, kinds)
    if name in _MEASURE_AGG:
        return _measure_number(_measure_reduce(name, node.args, source, kinds))
    args = [_measure_value(arg, source, kinds) for arg in node.args]
    if name == "where":
        test, yes, no = args
        if _measure_kind(yes) != _measure_kind(no):
            raise ValueError("Inconsistent conditional value types")
        return yes if _measure_bool(test) else no
    x = _measure_number(args[0])
    return abs(x) if name == "abs" else _measure_math.sqrt(x)


def measure(rows, expression: str) -> int | float:
    if not rows:
        raise ValueError("Cannot measure an empty cohort")
    tree = _measure_parse(expression, size=len(rows))
    if any(type(row) is not dict for row in rows):
        raise ValueError("Expected JSON objects")
    try:
        return _measure_number(_measure_value(tree, rows, {}))
    except ArithmeticError as exc:
        raise ValueError("Invalid measurement arithmetic") from exc


def select_rows(rows, condition: str) -> list[dict]:
    if not rows:
        raise ValueError("Cannot select from an empty cohort")
    tree = _measure_parse(condition, condition=True, size=len(rows))
    kinds = {}
    try:
        return [row for row in rows if _measure_bool(_measure_value(tree, row, kinds))]
    except ArithmeticError as exc:
        raise ValueError("Invalid selection arithmetic") from exc
