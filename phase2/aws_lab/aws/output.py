"""Output formatting for the simulated aws CLI: --output json | text | table | yaml."""
from aws_lab.utils import camel, j


def _scalar(v):
    if v is None:
        return "None"
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, (dict, list)):
        return j(v).replace("\n", " ")
    return str(v)


def _is_scalar(v):
    return not isinstance(v, (dict, list))


def _rows(out):
    """Collect rows: every innermost list of scalars becomes one row."""
    rows = []
    if isinstance(out, list):
        if out and all(_is_scalar(x) for x in out):
            rows.append([_scalar(x) for x in out])
        elif out and any(_is_scalar(x) for x in out) and all(
                _is_scalar(x) or (isinstance(x, list) and all(_is_scalar(y) for y in x))
                for x in out):
            # mixed row: scalars plus nested scalar lists -> one row, nested lists joined into one cell
            rows.append([_scalar(x) if _is_scalar(x) else ", ".join(_scalar(y) for y in x)
                         for x in out])
        else:
            for x in out:
                rows.extend(_rows(x))
    elif isinstance(out, dict):
        rows.append([_scalar(v) for v in out.values()])
    elif out is not None:
        rows.append([_scalar(out)])
    return rows


def _draw_table(title, header, rows):
    ncols = max([len(r) for r in rows] + [len(header or [])] or [1])
    grid = ([header] if header else []) + rows
    grid = [list(r) + [""] * (ncols - len(r)) for r in grid]
    widths = [max(len(r[i]) for r in grid) for i in range(ncols)]
    sep = "+" + "+".join("-" * (w + 4) for w in widths) + "+"
    total = len(sep)

    def line(r):
        return "|" + "|".join("  " + c.ljust(w) + "  " for c, w in zip(r, widths)) + "|"

    out = ["-" * total, "|" + title.center(total - 2) + "|", sep]
    if header:
        out += [line(grid[0]), sep]
        body = grid[1:]
    else:
        body = grid
    out += [line(r) for r in body]
    out.append(sep)
    return "\n".join(out) + "\n"


def _to_table(out, title):
    if out is None or out == [] or out == {}:
        return ""
    if isinstance(out, list) and out and all(isinstance(x, dict) for x in out):
        header = list(out[0].keys())
        rows = [[_scalar(x.get(k)) for k in header] for x in out]
        return _draw_table(title, header, rows)
    if isinstance(out, dict):
        scalars = {k: v for k, v in out.items() if _is_scalar(v)}
        if scalars and len(scalars) == len(out):
            return _draw_table(title, list(out.keys()), [[_scalar(v) for v in out.values()]])
        # nested dict: scalars first, then one table per nested value
        text = ""
        if scalars:
            text += _draw_table(title, list(scalars.keys()), [[_scalar(v) for v in scalars.values()]])
        for k, v in out.items():
            if not _is_scalar(v):
                text += _to_table(v, k)
        return text
    rows = _rows(out)
    return _draw_table(title, None, rows) if rows else ""


def _to_text(out):
    if out is None:
        return ""
    if isinstance(out, list) and out and all(isinstance(x, dict) for x in out):
        return "\n".join("\t".join(_scalar(v) for v in x.values()) for x in out) + "\n"
    if isinstance(out, dict):
        lines = []
        for k, v in out.items():
            if _is_scalar(v):
                lines.append(f"{k.upper()}\t{_scalar(v)}")
            else:
                lines.append(_to_text(v).rstrip("\n"))
        return "\n".join(lines) + "\n"
    return "\n".join("\t".join(r) for r in _rows(out)) + "\n"


def _to_yaml(out, ind=0):
    pad = "  " * ind
    if isinstance(out, dict):
        res = ""
        for k, v in out.items():
            if _is_scalar(v):
                res += f"{pad}{k}: {_scalar(v) if v is not None else 'null'}\n"
            else:
                res += f"{pad}{k}:\n" + _to_yaml(v, ind + 1)
        return res
    if isinstance(out, list):
        res = ""
        for x in out:
            if _is_scalar(x):
                res += f"{pad}- {_scalar(x)}\n"
            else:
                inner = _to_yaml(x, ind + 1).split("\n")
                res += f"{pad}- " + inner[0].lstrip() + "\n" + "\n".join(inner[1:])
        return res
    return f"{pad}{_scalar(out)}\n"


def render_output(out, fmt, op):
    """Return the string to print for result `out` in format `fmt`."""
    fmt = (fmt or "json") if fmt is not True else "json"
    if fmt == "table":
        return _to_table(out, camel(op))
    if fmt == "text":
        return _to_text(out)
    if fmt == "yaml":
        return _to_yaml(out)
    if fmt == "json":
        return j(out)
    return "\naws: error: argument --output: Invalid choice, valid choices are:\n\njson | text | table | yaml\n"
