#!/usr/bin/env python3
"""清理对账：比较清理前的提交和当前工作区，找出「越清越差」的迹象。只读。

红灯：测试变弱、检查放松、吞错、绕过类型、新增依赖、搬移走样。误报，或清单里写明过，才算通过，否则退回。
提示：行数和类型变多。这是成本，换来了什么要写清楚，不单凭它退回。
退出码：0 没有红灯；1 有红灯；2 没比成。没有红灯不等于行为没变。

用法：python3 scorecard.py <清理前的提交> [目录] [--move] [--only 路径 ...]
--only：只算这一批改过的路径，相对于 [目录]（默认当前目录）。工作区里有别人的草稿时必须用。
--move：这一批只搬代码。核对每一行、函数内的顺序和相对缩进。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

CODE = {
    ".dart", ".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".html", ".css", ".scss",
    ".py", ".sh", ".sql", ".java", ".kt", ".kts", ".gradle", ".swift", ".m", ".mm",
    ".rs", ".go", ".c", ".cc", ".cpp", ".h",
}
MANIFESTS = {
    "pubspec.yaml", "pubspec_overrides.yaml", "package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod",
    "pom.xml", "build.gradle", "build.gradle.kts", "libs.versions.toml",
}
GENERATED = re.compile(
    r"\.(g|freezed|mocks|gr|pb|pbenum|pbjson)\.dart$|(injection|di|locator)\w*\.config\.dart$|\.(min|dart)\.js$"
    r"|^build/|(^|/)(generated|gen|dist|node_modules)/|(^|/)l10n/.*localizations\w*\.dart$"
)
# 改松了，后面的检查和测试就形同虚设。
CHECK_CONFIG = re.compile(
    r"(^|/)(analysis_options.*\.yaml|dart_test\.yaml|tsconfig.*\.json|\.?eslint.*|biome\.jsonc?|(jest|vitest|playwright)\.config\.\w+"
    r"|\.?ruff\.toml|mypy\.ini|pytest\.ini|setup\.cfg|tox\.ini|conftest\.py)$"
)
# 测试工具靠文件名自动找到的。改了名，测试还在但不再运行。
RUNNABLE = re.compile(r"_test\.(dart|go|py)$|(^|/)test_[^/]*\.py$|\.(test|spec|e2e|cy)\.[cm]?[jt]sx?$|Tests?\.(java|kt|swift)$")
TEST = re.compile(r"(^|/)(tests?|\w*Tests?|__tests__|testdata|integration_test|test_driver|e2e|cypress)/|" + RUNNABLE.pattern)
TEST_CASE = re.compile(
    r"\b(?:test|testWidgets|blocTest|it)(?:\.\w+)*\s*\(|\bdef test_|\bfunc [Tt]est\w|@(?:Parameterized|Repeated)?Test\b|#\[(?:\w+::)?test\]"
)
SKIPPED = re.compile(
    r"\bskip:\s*(?!false\b|null\b)\S|\b(?:test|it|describe)\.(?:skip|todo|only)\b|\bx(?:it|describe)\s*\("
    r"|pytest\.(?:mark\.)?(?:skip|xfail)|unittest\.(?:skip|expectedFailure)|\.skipTest\(|@(?:Disabled|Ignore|Skip)\b|#\[ignore|\bt\.Skip|\bmarkTestSkipped\("
)
TYPE_ESCAPE = re.compile(r"\bas (?:any|dynamic|unknown as)\b|[:<,]\s*any\b(?!\()|#!?\[allow\(|@SuppressWarnings")
LINT_ESCAPE = re.compile(r"@ts-(?:ignore|nocheck|expect-error)|//\s*ignore(?:_for_file)?:|#\s*(?:type|pyright):\s*ignore|#\s*noqa|eslint-disable")
# 处理体什么都不做，或只返回空值。重新抛出、记录日志的不算。匹配前已去掉注释和字符串内容。
EMPTY = r"(?:null|undefined|None|False|false|0|''|\"\"|(?:const\s*)?(?:<[^;(){}]*>\s*)?(?:\[\s*\]|\{\s*\}))"
BODY = r"\{\s*(?:return(?:\s+" + EMPTY + r")?\s*;?\s*)?\}"
SWALLOW = re.compile(
    r"(?:\bcatch\s*(?:\([^)]*\))?|\}\s*on\s+[\w.]+)\s*" + BODY
    + r"|\.ignore\(\)|\bwith\s+(?:contextlib\.)?suppress\(|\.(?:catch(?:Error)?|onError)\(\s*(?:\([^)]*\)|\w+)\s*(?:=>\s*(?:" + BODY + r"|" + EMPTY + r"|\(\{\s*\}\))|" + BODY + r")"
    + r"|^[ \t]*except\b[^\n]*:\s*(?:pass|\.\.\.|continue|return(?:[ \t]+" + EMPTY + r")?)[ \t]*$",
    re.M,
)
TYPE_DECL = re.compile(
    r"^\s*(?:(?:export|default|public|private|protected|internal|abstract|sealed|final|base|interface|mixin|data|open|pub|static)\s+)*"
    r"(?:class|interface|mixin|extension(?:\s+type)?|trait|struct|protocol)\s+(?!on\b)([A-Za-z_]\w*)", re.M
)
MEMBER_HOME = re.compile(
    TYPE_DECL.pattern + r"|^\s*(?:(?:export|declare|const|public|private|protected|internal|pub|static|unsafe|data|companion)\s+)*"
    r"(?:enum|impl|namespace|object|extension)\b"
)
STRING = r"'''.*?'''|\"\"\".*?\"\"\"|'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`"
# 只认导入和转导出。`export const x = 1` 是代码，不能跳过。
IMPORT = re.compile(
    r"import\b(?!\s*\()|from\s+\S+\s+import\b|export\s*(?:type\s*)?(?:\*|\{[^}]*\}\s*from\b|['\"])|part\s+(?:of\b|['\"])"
    r"|package\s+[\w.]+;?$|use\s+[\w:{}*, ]+;$|library(?:\s+[\w.]+)?;$|#include\b"
)
LONG_IMPORT = re.compile(
    r"^(?:import|export)\s*(?:type\s*)?(?:\w+\s*,\s*)?\{[^}]*\}\s*from\b[^\n]*|^(?:import|export)[ \t]+(?:'[^'\n]*'|\"[^\"\n]*\")(?:\s+(?:if|as|show|hide|deferred)\b[^;]*)?;?|^from\s+\S+\s+import\s*\([^)]*\)", re.M
)
# 测试里多出这些，原有断言可能不再执行。
BRANCH = re.compile(r"\b(?<!\.)(?:if|try|catch|except|switch|while)\b|\breturn[ \t]*(?:;|$)", re.M)
# 接住错误后继续往外抛。
RETHROW = re.compile(
    r"\bcatch\s*(?:\([^)]*\))?\s*\{[^{}]*\b(?:rethrow|throw)\b|^[ \t]*except\b[^\n]*:[ \t]*\n(?:(?![ \t]*(?:except|else|finally)\b)[^\n]*\n){0,8}?[ \t]+raise\b", re.M
)
CATCH = re.compile(r"(?<!\.)\bcatch\b|^[ \t]*except\b", re.M)
# 字符串里的空白和分隔符先换成别的字符，切句时就不会被动到。
HIDE = str.maketrans(" \t\n;{},", "\x01\x02\x03\x04\x05\x06\x07")
SHOW = str.maketrans("\x01\x02\x03\x04\x05\x06\x07", " \t ;{},")


def stop(message):
    print(f"没比成：{message}", file=sys.stderr)
    sys.exit(2)


def git(root, *args):
    done = subprocess.run(["git", "--literal-pathspecs", "-c", "core.quotePath=false", *args], cwd=root, capture_output=True, encoding="utf-8", errors="replace")
    if done.returncode:
        stop(f"git {' '.join(args)}\n{done.stderr.strip()}")
    return done.stdout


def diff(root, base, only, *flags):
    return git(root, "diff", "--no-ext-diff", "--ignore-submodules=all", *flags, "-z", base, "--", *only).split("\0")


def bucket(path):
    if GENERATED.search(path):
        return "生成"
    if PurePosixPath(path).name in MANIFESTS:
        return "依赖清单"
    if PurePosixPath(path).suffix not in CODE:
        return "其他"
    return "测试" if TEST.search(path) else "产品"


def untracked(root, only):
    names = git(root, "ls-files", "-oz", "--exclude-standard", "--", *only).split("\0")
    return [n for n in names if n and bucket(n) != "其他"]


def read(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() and not path.is_symlink() else ""


def versions(root, base, only):
    """每个改过的代码文件和依赖清单的前后全文：（路径, 改前, 改后）。改名按一删一增算。"""
    entries = diff(root, base, only, "--no-renames", "--name-status")
    for status, name in zip(entries[::2], entries[1::2]):
        if bucket(name) != "其他":
            yield name, "" if status == "A" else git(root, "show", f"{base}:{name}"), "" if status == "D" else read(root / name)
    for name in untracked(root, only):
        yield name, "", read(root / name)


def strip(path, text, string=lambda s: s):
    """去掉注释。字符串交给 string 处理，默认原样留下。"""
    comment = r"(?<!\S)#[^\n]*" if PurePosixPath(path).suffix in {".py", ".sh"} else r"/\*.*?\*/|(?<!:)//[^\n]*"
    return re.sub(f"({STRING})|{comment}", lambda m: string(m[1]) if m[1] else "", text, flags=re.S)


def statements(path, text):
    """测试里的每一句，不受换行和缩进影响。"""
    code = strip(path, LONG_IMPORT.sub("", text), lambda s: s.translate(HIDE))
    parts = code.splitlines() if PurePosixPath(path).suffix == ".py" else re.split(r"[;{}]", code)
    parts = (re.sub(r",(?=[)\]]|$)", "", re.sub(r"\s+", "", p)) for p in parts if not IMPORT.match(p.strip()))
    return Counter(p.translate(SHOW) for p in parts if re.search(r"\w", p))


def dependencies(path, text):
    name = PurePosixPath(path).name
    if name == "package.json":
        try:
            data = json.loads(text or "{}")
        except ValueError:
            stop(f"{path} 不是合法的 JSON")
        groups = data.items() if isinstance(data, dict) else ()
        return Counter(
            f"{group} {package}: {version}" for group, items in groups
            if group.lower().endswith(("dependencies", "scripts", "overrides", "resolutions")) and isinstance(items, dict)
            for package, version in items.items()
        )
    lines = [re.sub(r"\s#.*$", "", line) for line in text.splitlines() if line.strip() and not line.strip().startswith(("#", "//"))]
    if name.startswith("pubspec"):
        found, section = Counter(), ""
        for line in lines:
            top = not line[0].isspace()
            if top:
                section, _, line = line.partition(":")
            if section.strip("'\"") in {"dependencies", "dev_dependencies", "dependency_overrides"} and line.strip():
                found[f"{section} {line.strip()}"] += 1
        return found
    if name.startswith("build.gradle"):
        lines = [x for x in lines if re.search(r"(?i)\b\w*(implementation|api|classpath|only|processor|kapt|ksp)\b\s*[('\"]|^\s*id\b", x)]
    return Counter(line.strip().rstrip(",") for line in lines if not re.match(r"version\s*=", line))


def rows(text):
    text = LONG_IMPORT.sub("", text)
    # 多行字符串里的空行是内容，留下
    text = re.sub(STRING, lambda m: re.sub(r"\n(?=\s*\n)", "\n\x03", m[0]) if "\n" in m[0] else m[0], text, flags=re.S)
    return [(line.strip(), len(line.expandtabs()) - len(line.expandtabs().lstrip())) for line in text.splitlines() if line.strip()]


def check_move(root, base, only):
    """把新文件切成和旧文件连续相同的段。段在函数里断开，就是顺序或缩进变了。返回走样的行数。"""
    old, new = [], []
    for path, before, after in versions(root, base, only):
        if bucket(path) in ("产品", "测试"):
            old += [*rows(before), None]
            new += [(path, rows(after))]
    where = defaultdict(list)
    for i, row in enumerate(old):
        if row:
            where[row[0]].append(i)
    used, added, broken, shuffled = set(), [], [], 0

    for path, lines in new:
        i = previous_end = 0
        joined = False  # 上一行也是搬来的
        while i < len(lines):
            text, indent = lines[i]
            best_start, best = 0, 0
            for start in where[text]:
                size = 0
                while (
                    i + size < len(lines) and start + size not in used and old[start + size]
                    and old[start + size][0] == lines[i + size][0]
                    and old[start + size][1] - old[start][1] == lines[i + size][1] - indent
                ):
                    size += 1
                if size > best:
                    best_start, best = start, size
            if not best:
                if not IMPORT.match(text):
                    added.append(f"+ {path}: {text}")
                i += 1
                joined = False
                continue
            reindented = joined and best_start == previous_end
            if reindented or (best_start != previous_end and re.search(r"\w", text)):
                parent = next((row[0] for row in reversed(lines[:i]) if row[1] < indent), None)
                if reindented or (parent and not MEMBER_HOME.match(parent)):
                    broken.append(f"~ {path}: {text}")
                elif i:
                    shuffled += 1
            used.update(range(best_start, best_start + best))
            previous_end = best_start + best
            i += best
            joined = True

    gone = [f"- {row[0]}" for i, row in enumerate(old) if row and i not in used and not IMPORT.match(row[0])]
    entries = iter(diff(root, base, only, "-M100%", "--name-status"))
    unchecked = []
    for status in entries:
        name = next(entries, "")
        if status.startswith("R"):
            next(entries, "")
        elif name and bucket(name) in ("其他", "生成"):
            unchecked.append(name)
    if shuffled:
        print(f"提示：顶层或成员的先后变了 {shuffled} 处。有启动、注册副作用的要自己看。")
    if unchecked:
        print(f"没核对内容的文件：{'；'.join(unchecked)}")
    if gone or added or broken:
        print(f"搬移核对：{len(gone)} 行没搬到，{len(added)} 行是新写的，{len(broken)} 处函数内的顺序或缩进变了：")
        print("\n".join(gone + added + broken) + "\n")
    else:
        print("搬移核对：代码行、函数内的顺序和相对缩进都一致。空行、导入和整段缩进没比，受影响的入口仍要跑。\n")
    return len(gone) + len(added) + len(broken)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base")
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--move", action="store_true")
    parser.add_argument("--only", nargs="+", action="extend", default=[])
    args = parser.parse_args()
    here = Path(args.repo).resolve()
    if not here.is_dir():
        stop(f"{args.repo} 不是目录。要指定文件，前面加 --only")
    root = Path(git(here, "rev-parse", "--show-toplevel").strip()).resolve()
    base = git(root, "rev-parse", "--verify", f"{args.base}^{{commit}}").strip()
    only = [os.path.relpath(here / p, root) for p in args.only]
    for path in only:
        if diff(root, base, [path], "--name-only") == [""] and not git(root, "ls-files", "-o", "--exclude-standard", "--", path):
            stop(f"--only 的 {path} 没有匹配到任何改动（路径相对于 {here}）")
    moved_wrong = check_move(root, base, only) if args.move else 0

    size = defaultdict(lambda: [0, 0])
    entries = iter(diff(root, base, only, "-M", "--numstat"))
    for entry in entries:
        if not entry:
            continue
        plus, minus, name = entry.split("\t", 2)
        if not name:  # 改名：后面跟着旧路径和新路径
            next(entries)
            name = next(entries)
        if plus != "-":
            size[bucket(name)][0] += int(plus)
            size[bucket(name)][1] += int(minus)

    # 每种迹象记「改后有 − 改前有」。搬家前后文字相同，会自己抵消。
    change = defaultdict(Counter)
    in_file = defaultdict(Counter)  # 同上，但按文件记：删掉死代码里的旧吞错，不能抵消别的文件新加的
    runnable, found_cases = Counter(), 0
    extra = untracked(root, only)
    for path, before, after in versions(root, base, only):
        kind = bucket(path)
        blank = [strip(path, text, lambda s: s if len(s) == 2 else f"{s[0]}_{s[0]}") for text in (before, after)]
        if before and after:
            grew = {name: len(p.findall(blank[1])) - len(p.findall(blank[0]))
                    for name, p in (("分支", BRANCH), ("用例", TEST_CASE), ("外抛", RETHROW), ("接住", CATCH))}
            if kind == "测试" and grew["分支"] > 0:
                change["测试分支" if grew["用例"] <= 0 else "新用例带分支"][path] += grew["分支"]
            if kind == "产品" and grew["外抛"] < 0 <= grew["接住"]:
                change["不再外抛"][path] -= grew["外抛"]
        for sign, text, code in ((-1, before, blank[0]), (1, after, blank[1])):
            if kind == "测试":
                change["用例"]["全部"] += sign * len(TEST_CASE.findall(code))
                change["跳过"]["全部"] += sign * len(SKIPPED.findall(code))
                for statement, count in statements(path, text).items():
                    change["测试语句"][statement] += sign * count
                if RUNNABLE.search(path) and text:
                    runnable[path] += sign
                    found_cases += sign * len(TEST_CASE.findall(code))
            elif kind == "产品":
                for name in TYPE_DECL.findall(code):
                    change["类型"][name] += sign
                for source, pattern in ((code, TYPE_ESCAPE), (text, LINT_ESCAPE)):
                    for line in source.splitlines():
                        if pattern.search(line):
                            change["绕过类型或检查"][line.strip()] += sign
                            in_file["绕过类型或检查", path][line.strip()] += sign
                for match in SWALLOW.finditer(code):
                    context = code[max(0, match.start() - 60):match.end()]
                    change["吞掉错误"][" ".join(context.split())] += sign
                    in_file["吞掉错误", path][" ".join(context.split())] += sign
            elif kind == "依赖清单":
                for line, count in dependencies(path, text).items():
                    change["依赖"][f"{path}: {line}"] += sign * count
        if path in extra:
            size[kind][0] += len(after.splitlines())

    def more(kind):
        return [name for name, count in change[kind].items() if count > 0]

    def less(kind):
        return [name for name, count in change[kind].items() if count < 0]

    print(f"对比 {base[:7]} → 当前工作区")
    for kind in ("产品", "测试", "生成", "依赖清单"):
        plus, minus = size[kind]
        if plus or minus:
            print(f"- {kind}：+{plus} −{minus}，净 {plus - minus:+d}")
    print(f"- 类型：新增 {len(more('类型'))}，删除 {len(less('类型'))}")
    if extra:
        print(f"- 算进了未跟踪的文件：{', '.join(extra[:8])}。不是这一批的就用 --only 排除")
    if only and (outside := sorted(set(diff(root, base, [], "--no-renames", "--diff-filter=D", "--name-only"))
                                   - set(diff(root, base, only, "--no-renames", "--diff-filter=D", "--name-only")))):
        print(f"- --only 之外还有文件被删：{', '.join(outside[:8])}。改名的话要把旧路径也写上")

    red, hints = [], []
    if moved_wrong:
        red.append(f"搬移走样 {moved_wrong} 处，见上面")
    if change["用例"]["全部"] < 0:
        red.append(f"测试用例少了 {-change['用例']['全部']} 个")
    if sum(runnable.values()) < 0 or found_cases < min(change["用例"]["全部"], 0) or found_cases < 0 <= change["用例"]["全部"]:
        red.append("能被自动找到的测试文件少了：" + "；".join(p for p, n in runnable.items() if n < 0))
    if lost := sorted(less("测试语句"), key=lambda x: not re.search(r"expect|assert|verify", x)):  # 断言排前面
        red.append(f"原有测试改了或少了 {len(lost)} 句，核对输入和期望值没变：" + "；".join(x[:80] for x in lost[:5]))
    fixtures = [n for n in diff(root, base, only, "--no-renames", "--diff-filter=MD", "--name-only")
                if n and bucket(n) == "其他" and (n.endswith(".snap") or TEST.search(n))]
    if fixtures:
        red.append("测试用的基准文件被改或被删：" + "；".join(fixtures[:5]))
    if change["跳过"]["全部"] > 0:
        red.append(f"多跳过了 {change['跳过']['全部']} 处测试")
    if change["测试分支"]:
        red.append("测试里多了条件、捕获或提前返回，确认原有断言还会执行：" + "；".join(change["测试分支"]))
    if change["新用例带分支"]:
        hints.append("测试文件加了用例，也多了条件或捕获，确认断言都会执行：" + "；".join(change["新用例带分支"]))
    if change["不再外抛"]:
        red.append("接住错误后原来会继续往外抛，现在不抛了：" + "；".join(change["不再外抛"]))
    config = diff(root, base, only, "--no-renames", "--name-only") + git(root, "ls-files", "-oz", "--exclude-standard", "--", *only).split("\0")
    if config := [n for n in config if CHECK_CONFIG.search(n)]:
        red.append("检查或测试的配置被加、改或删：" + "；".join(config[:5]))
    for kind in ("绕过类型或检查", "吞掉错误"):
        landed = [path for (which, path), seen in in_file.items() if which == kind and sum(seen.values()) > 0]
        if not args.move and landed and not more(kind):
            hints.append(f"{kind}总数没多，但有别处删掉、这里又出现的。不是原样搬来的就退回：" + "；".join(landed[:5]))
        if fresh := more(kind):
            shown = "；".join(x[-80:] for x in fresh[:5])
            net = sum(
                min(sum(seen.values()), sum(n for x, n in seen.items() if n > 0 and x in fresh))
                for (which, _), seen in in_file.items() if which == kind and sum(seen.values()) > 0
            )
            (red if net > 0 else hints).append(f"{kind}多了 {net} 处：{shown}" if net > 0 else f"{kind}没有变多，但有改写过的，看一眼：{shown}")
    if fresh := more("依赖"):
        red.append("依赖清单有新增、改动：" + "；".join(fresh[:5]))
    if (growth := size["产品"][0] - size["产品"][1]) > 0:
        hints.append(f"产品代码多了 {growth} 行，写明换来了什么")
    if len(more("类型")) > len(less("类型")):
        hints.append(f"类和接口变多了，写明换来了什么：{', '.join(more('类型'))}")

    if hints:
        print("\n提示：\n" + "\n".join(f"- {item}" for item in hints))
    if red:
        print("\n红灯（误报，或清单里写明过的，才算通过，否则退回）：\n" + "\n".join(f"- {item}" for item in red))
        sys.exit(1)
    print("\n没有红灯。只说明没有这几种变差，行为、性能和可读性仍要另外验证。")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # 系统编码不是 UTF-8 时，中文会打不出来
        stream.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception:  # 崩溃默认退出 1，会被当成红灯
        traceback.print_exc()
        sys.exit(2)
