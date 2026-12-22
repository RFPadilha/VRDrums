"""Checks project writing standards on files Claude Code just edited.

Called by the PostToolUse hook in .claude/settings.json with the hook JSON on stdin.
Hard violations exit 2 (stderr is fed back to Claude, which must fix them).
Soft warnings exit 0 with additionalContext, so Claude reviews them without being blocked.
Run with --selftest to verify the rules after changing this file.
"""

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CS_SCOPE = "VRDrums/Assets/VRDrums/"
MD_SCOPE = "docs/"
MD_ROOT_FILES = {"README.md", "CLAUDE.md"}

# En dash, em dash and the Unicode arrows block. Escaped so this file passes its own check.
FORBIDDEN_CHARS = re.compile("[\u2013\u2014\u2190-\u21ff]")
TYPED_ARROW = re.compile(r"->|=>")
TASK_WORDS = re.compile(
    r"\b(fix for|fixed|new behaviou?r|previously|no longer|TODO|FIXME)\b", re.IGNORECASE
)
TYPE_DECL = re.compile(
    r"^\s*(?:\[.*\]\s*)?(?:(?:public|internal|private|protected|static|sealed|abstract|partial|readonly)\s+)*"
    r"(?:class|struct|enum|interface|record)\s+\w+"
)
PUBLIC_METHOD = re.compile(
    r"^\s*public\s+(?:(?:static|override|virtual|abstract|async|sealed|new)\s+)*"
    r"(?!class\b|struct\b|enum\b|interface\b|record\b)[\w<>\[\],.?]+\s+\w+\s*(?:<[^>]*>)?\s*\("
)
MAX_LINE_COMMENT_RUN = 3


def split_csharp(text):
    """Splits C# source into per-line comment text and code text.

    Input: full file text. Output: list of (code, comment, is_doc_comment) per line.
    A small state machine is enough because only comments versus code matters here;
    strings are tracked only so that // or /* inside them is not taken as a comment.
    """
    # ponytail: no raw (""") or nested interpolated strings; Unity's C# 9 has no raw strings.
    lines = []
    code, comment = [], []
    is_doc = False
    state = "code"
    i = 0
    n = len(text)

    def flush():
        nonlocal code, comment, is_doc
        lines.append(("".join(code), "".join(comment), is_doc))
        code, comment, is_doc = [], [], False

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "\n":
            if state == "line_comment":
                state = "code"
            flush()
            i += 1
            continue
        if state == "code":
            if ch == "/" and nxt == "/":
                is_doc = text[i + 2 : i + 3] == "/"
                state = "line_comment"
                comment.append("//")
                i += 2
                continue
            if ch == "/" and nxt == "*":
                state = "block_comment"
                comment.append("/*")
                i += 2
                continue
            if ch == "@" and nxt == '"':
                state = "verbatim"
                code.append('@"')
                i += 2
                continue
            if ch == '"':
                state = "string"
            elif ch == "'":
                state = "char"
            code.append(ch)
        elif state == "line_comment":
            comment.append(ch)
        elif state == "block_comment":
            comment.append(ch)
            if ch == "*" and nxt == "/":
                comment.append("/")
                state = "code"
                i += 2
                continue
        elif state in ("string", "char"):
            code.append(ch)
            closer = '"' if state == "string" else "'"
            if ch == "\\":
                code.append(nxt)
                i += 2
                continue
            if ch == closer:
                state = "code"
        elif state == "verbatim":
            code.append(ch)
            if ch == '"' and nxt == '"':
                code.append(nxt)
                i += 2
                continue
            if ch == '"':
                state = "code"
        i += 1
    flush()
    return lines


def has_comment_above(lines, index):
    """True when the closest non-blank, non-attribute line above ends a comment."""
    j = index - 1
    while j >= 0:
        code, comment, _ = lines[j]
        stripped = code.strip()
        if not stripped and not comment.strip():
            return False
        if stripped.startswith("[") and not comment.strip():
            j -= 1
            continue
        return bool(comment.strip()) and not stripped
    return False


def check_csharp(text):
    """Returns (errors, warnings) for one C# file, each a list of 'line N: message'."""
    errors, warnings = [], []
    lines = split_csharp(text)
    run = 0
    for number, (code, comment, is_doc) in enumerate(lines, start=1):
        if FORBIDDEN_CHARS.search(code + comment):
            errors.append(f"line {number}: en/em dash or Unicode arrow")
        if comment:
            if is_doc:
                errors.append(f"line {number}: '///' doc comment; use // or /* */")
            if TYPED_ARROW.search(comment):
                errors.append(f"line {number}: '->' or '=>' inside a comment; rewrite the sentence")
            if TASK_WORDS.search(comment):
                warnings.append(f"line {number}: comment may describe the task instead of the code")
        is_line_comment_only = comment.startswith("//") and not code.strip()
        run = run + 1 if is_line_comment_only else 0
        if run == MAX_LINE_COMMENT_RUN + 1:
            warnings.append(f"line {number}: more than {MAX_LINE_COMMENT_RUN} consecutive // lines; shorten or use /* */")
        index = number - 1
        if TYPE_DECL.match(code) and not has_comment_above(lines, index):
            warnings.append(f"line {number}: type without a comment above (add one if its purpose is not obvious)")
        elif PUBLIC_METHOD.match(code) and not has_comment_above(lines, index):
            warnings.append(f"line {number}: public method without a comment above (add one if needed)")
    return errors, warnings


def check_markdown(text):
    """Returns (errors, warnings) for one Markdown file. Code blocks and inline code are exempt from the arrow rule."""
    errors = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FORBIDDEN_CHARS.search(line):
            errors.append(f"line {number}: en/em dash or Unicode arrow")
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        prose = re.sub(r"`[^`]*`", "", line)
        if not in_fence and TYPED_ARROW.search(prose):
            errors.append(f"line {number}: '->' or '=>' in prose; rewrite the sentence")
    return errors, []


def check_file(path):
    """Dispatches by scope and extension. Files outside the project's own code and docs return no findings."""
    try:
        relative = path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return [], []
    if not path.is_file():
        return [], []
    text = path.read_text(encoding="utf-8", errors="replace")
    if relative.endswith(".cs") and relative.startswith(CS_SCOPE):
        return check_csharp(text)
    if relative.endswith(".md") and (relative.startswith(MD_SCOPE) or relative in MD_ROOT_FILES):
        return check_markdown(text)
    return [], []


def main():
    payload = json.load(sys.stdin)
    file_path = (payload.get("tool_input") or {}).get("file_path")
    if not file_path:
        return 0
    errors, warnings = check_file(Path(file_path))
    name = Path(file_path).name
    if errors:
        report = [f"Project standards violated in {name} (fix before continuing):"] + errors
        if warnings:
            report += ["Also review:"] + warnings
        print("\n".join(report), file=sys.stderr)
        return 2
    if warnings:
        context = "\n".join([f"Standards review for {name} (not blocking):"] + warnings)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}))
    return 0


def selftest():
    """Smallest set of cases that fails if a rule or the comment/code split breaks."""
    dash = "\u2014"
    errors, _ = check_csharp(f"// Loads notes {dash} fast\nclass A {{}}\n")
    assert any("dash" in e for e in errors), "em dash in a comment must block"

    errors, _ = check_csharp("// Plays a click\nclass A { int F() => 1; }\n")
    assert not errors, "a lambda arrow in code must not block"

    errors, _ = check_csharp("// Input -> output\nclass A {}\n")
    assert any("'->'" in e for e in errors), "typed arrow in a comment must block"

    errors, _ = check_csharp('// Holds a path\nclass A { string s = "a // b => c"; }\n')
    assert not errors, "comment markers inside strings are code"

    errors, _ = check_csharp("/// <summary>x</summary>\nclass A {}\n")
    assert any("///" in e for e in errors), "doc comments must block"

    _, warnings = check_csharp("class A\n{\n    public int Count(int x)\n    {\n        return x;\n    }\n}\n")
    assert any("type without" in w for w in warnings), "uncommented type must warn"
    assert any("public method" in w for w in warnings), "uncommented public method must warn"

    _, warnings = check_csharp("// Counts beats\n[System.Serializable]\npublic class A {}\n")
    assert not any("type without" in w for w in warnings), "attribute between comment and type is fine"

    _, warnings = check_csharp("// a\n// b\n// c\n// d\nclass A {}\n")
    assert any("consecutive" in w for w in warnings), "four // lines must warn"

    _, warnings = check_csharp("// TODO tune later\nclass A {}\n")
    assert any("task" in w for w in warnings), "task words must warn"

    errors, _ = check_markdown("Use `a => b` here.\n```\nx -> y\n```\n")
    assert not errors, "arrows in inline code and fences are allowed"

    errors, _ = check_markdown("Calibrate -> play\n")
    assert errors, "arrow in markdown prose must block"

    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else main())
