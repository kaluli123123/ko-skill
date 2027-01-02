#!/usr/bin/env python3
"""找 Dart/Flutter 项目里没人用的公开声明。在临时副本里跑，不改原项目；工具装在 ~/.cache/ko-clean。

扫两遍：先只扫产品代码，再加上测试和工具目录。
只在第一遍出现的，就是「产品没用、只有测试或工具在用」，要先看那里有没有正式入口。
几个类互相引用、外面没人用的，扫不出来。

用法：python3 dart_unused.py <pubspec.yaml 所在目录> [--json]
"""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LINTER = "dart_code_linter"
LINTER_VERSION = "4.4.5"
TOOL_CACHE = Path.home() / ".cache" / "ko-clean" / "pub"
PRODUCT_DIRS = ("lib", "bin", "web")
NOT_SOURCE = {"build", "packages", "ios", "android", "macos", "linux", "windows"}
DOC_SUFFIXES = {".md", ".rst", ".txt"}
MAX_TEXT_BYTES = 1_000_000
CONDITIONAL = re.compile(r"^\s*(?:import|export)\s+(['\"][^;]*?\bif\s*\([^;]*);", re.M)
DIRECTIVE = re.compile(r"^\s*(?:import|export|part)\s+['\"]([^'\"$]+\.dart)['\"]", re.M)
TOP_CLASS = re.compile(r"^(?:(?:abstract|sealed|final|base|interface|mixin) )*class (\w+)[^{;]*\{(?:[^\n]*\}[ \t]*$|.*?^\})", re.M | re.S)
GENERATED = re.compile(r"\.(g|freezed|mocks|gr)\.dart$")
UNNAMED = "匿名扩展"
MAIN = re.compile(r"^(?:[\w<>?]+\s+)?main\s*\(", re.M)


def execute(cmd, cwd, env=None, ok=(0,)):
    try:
        done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        sys.exit(f"扫描没跑成，不能当作「没有死代码」。找不到命令：{cmd[0]}")
    if done.returncode not in ok:
        tail = (done.stdout + done.stderr)[-1500:]
        sys.exit(f"扫描没跑成，不能当作「没有死代码」。\n命令：{' '.join(map(str, cmd))}\n{tail}")
    return done


def run(cmd, cwd, env=None):
    return execute(cmd, cwd, env).stdout


def git_files(root, *args):
    return [f for f in run(["git", "ls-files", "-z", *args], root).split("\0") if f]


def copy_tree(root, dest):
    """复制当前工作区（含未提交改动）和被忽略的生成代码，缺了生成代码会误报。"""
    files = git_files(root, "-co", "--exclude-standard")
    files += [
        f for f in git_files(root, "-oi", "--exclude-standard", "--", "*.dart", "*pubspec_overrides.yaml")
        if not {".dart_tool", "build", ".symlinks", "ephemeral"} & set(Path(f).parts)
    ]
    copied = []
    for name in dict.fromkeys(files):
        source = root / name
        if not source.is_file() or not source.resolve().is_relative_to(root):
            continue
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if target.suffix == ".dart":  # 文档注释里的 [名字] 会被扫描器当成在用
            text = target.read_bytes()
            plain = re.sub(rb"(?m)^\s*///.*$", lambda m: m[0].replace(b"[", b"("), text)
            if plain != text:
                target.write_bytes(plain)
        copied.append(name)
    return copied


def scan(dart, package, dirs, env, flags):
    """有发现时退出码是 1，最后一行是 JSON；没有发现时退出码是 0，不输出 JSON。"""
    done = execute(
        [dart, "pub", "global", "run", f"{LINTER}:metrics", "check-unused-code", *dirs, "--reporter=json", *flags],
        package, env, ok=(0, 1),
    )
    for line in reversed(done.stdout.splitlines()):
        start = line.find("{")
        if start >= 0:
            try:
                report = json.loads(line[start:])
            except json.JSONDecodeError:
                continue
            return {
                (entry["path"], issue["declarationName"] or UNNAMED, issue["line"]): issue
                for entry in report["unusedCode"] for issue in entry["issues"]
            }
    if done.returncode == 0 and "Analysis is completed" in done.stdout + done.stderr:
        return {}
    sys.exit(f"扫描没有给出可读结果，不能当作「没有死代码」。\n{(done.stdout + done.stderr)[-1500:]}")


def look_through(package, dirs, excluded):
    """直接读源码，补扫描器看不到的三件事：条件导入的文件、不存在的导入、只被自己引用的类。"""
    named = re.search(r"^['\"]?name['\"]?\s*:\s*['\"]?(\w+)", (package / "pubspec.yaml").read_text(encoding="utf-8"), re.M)
    own_prefix = f"package:{named.group(1)}/" if named else "package:/"
    conditional, missing, parts, used_in, classes = set(), set(), {}, {}, []
    for file in (f for folder in dirs for f in (package / folder).rglob("*.dart")):
        path, text = str(file.relative_to(package)), file.read_text(encoding="utf-8", errors="replace")

        def resolve(uri):
            if uri.startswith(own_prefix):
                uri = f"/{uri.split('/', 1)[1]}"
            elif ":" in uri:
                return None
            elif path.startswith("lib/"):  # 多写的 ../ 到 lib 为止，和 Dart 一样
                uri = f"/{os.path.dirname(path[4:])}/{uri}"
            else:
                return os.path.relpath(file.parent / uri, package)
            return "lib/" + os.path.normpath(uri).lstrip("/")

        for directive in CONDITIONAL.findall(text):
            conditional |= {resolve(uri) for uri in re.findall(r"['\"]([^'\"]+\.dart)['\"]", directive)} - {None}
        missing |= {t for t in {*map(resolve, DIRECTIVE.findall(text)), *conditional} if t and not (package / t).is_file()}
        parts[path] = {resolve(uri) for uri in re.findall(r"^\s*part\s+['\"]([^'\"]+)['\"]", text, re.M)} - {None}

        code = re.sub(r"(?m)^\s*//.*$", "", text)  # 删内容不删换行，行号不变
        # 字符串里的名字不算在用，写了 ${…} 的除外；文字提到的由 mentions 列出
        spoken = re.sub(r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"", lambda m: m[0] if "${" in m[0] else "", code)
        for word in set(re.findall(r"[\w$]+", spoken)):
            used_in.setdefault(word, set()).add(path)
        if GENERATED.search(path) or any(fnmatch.fnmatch(path, pattern) for pattern in excluded):
            continue
        for m in TOP_CLASS.finditer(code):
            name, header = m[1], m[0].split("{", 1)[0]
            outside = code[:m.start()] + code[m.end():]
            # `extends _$名字` 的类由生成代码间接使用，不算
            if not name.startswith("_") and "extends _$" not in header and not re.search(rf"(?<![\w$]){name}(?![\w$])", outside):
                classes.append((path, name, code.count("\n", 0, m.start()) + 1))
    conditional |= {part for path in conditional for part in parts.get(path, ())}
    self_only = {}
    for path, name, line in classes:
        generated = {path, *(path[:-5] + end for end in (".g.dart", ".freezed.dart"))}
        if used_in[name] <= generated:
            self_only[path, name, line] = {"line": line, "declarationType": "class", "generated": sorted(used_in[name] - {path})}
    return conditional, missing, self_only


def mentions(tree, files, names, own_paths):
    """名字在别处以文字出现：原生代码、配置、文档、字符串。"""
    found = {name: {"code": [], "docs": []} for name in names}
    if not names:
        return found
    # Dart 的名字可以带 $，\b 不认它，要自己写边界。
    pattern = re.compile(r"(?<![\w$])(" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?![\w$])")
    for file in files:
        path = tree / file
        if path.stat().st_size > MAX_TEXT_BYTES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for name in set(pattern.findall(text)):
            # 自己的文件里，只有写在引号或 #符号 里的才算
            if file not in own_paths[name] or re.search(rf"""['"]{re.escape(name)}['"]|#{re.escape(name)}\b""", text):
                is_doc = path.suffix in DOC_SUFFIXES or file.startswith("docs/")
                found[name]["docs" if is_doc else "code"].append(file)
    return found


def history(root, prefix, name):
    """含这个名字的文本变过几次。只数文字，名字是别人的一部分时也算进来。"""
    dirs = [str(prefix / d) for d in PRODUCT_DIRS if (root / prefix / d).is_dir()]
    log = run(["git", "log", "--format=%h %ad %s", "--date=short", f"-S{name}", "--", *dirs], root)
    commits = log.splitlines()
    return {"changes": len(commits), "first": commits[-1] if commits else "", "last": commits[0] if commits else ""}


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    if len(args) != 1 or not (Path(args[0]) / "pubspec.yaml").is_file():
        sys.exit(__doc__)
    package = Path(args[0]).resolve()
    root = Path(run(["git", "rev-parse", "--show-toplevel"], package).strip()).resolve()
    prefix = package.relative_to(root)

    sdks = [p / ".fvm" / "flutter_sdk" / "bin" for p in (package, *package.parents) if p.is_relative_to(root)]
    sdk = next((p for p in sdks if (p / "dart").exists()), sdks[0])
    dart = str(sdk / "dart") if (sdk / "dart").exists() else "dart"
    flutter = str(sdk / "flutter") if (sdk / "flutter").exists() else "flutter"
    is_flutter = re.search(r"^\s+sdk:\s*flutter\s*(?:#.*)?$", (package / "pubspec.yaml").read_text(encoding="utf-8"), re.M)

    TOOL_CACHE.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PUB_CACHE": str(TOOL_CACHE)}

    with tempfile.TemporaryDirectory(prefix="ko-clean-") as temp:
        tree = Path(temp).resolve()
        files = copy_tree(root, tree)
        work = tree / prefix
        run([flutter if is_flutter else dart, "pub", "get"], work)
        if f"{LINTER} {LINTER_VERSION}" not in run([dart, "pub", "global", "list"], work, env):
            run([dart, "pub", "global", "activate", LINTER, LINTER_VERSION], work, env)

        product = [d for d in PRODUCT_DIRS if next((work / d).rglob("*.dart"), None)]
        if not product:
            sys.exit(f"没扫：{' '.join(PRODUCT_DIRS)} 里都没有 Dart 文件。")
        extra = sorted(
            d.name for d in work.iterdir()
            if d.is_dir() and not d.name.startswith(".") and d.name not in NOT_SOURCE
            and d.name not in product and next(d.rglob("*.dart"), None)
        )
        # 扫描器把转导出的都当成在用。应用没有外部使用者，不必这样算。
        is_app = any(MAIN.search(f.read_text(encoding="utf-8", errors="replace")) for f in (work / "lib").glob("main*.dart"))
        flags = ["--monorepo"] if is_app else []
        unused = scan(dart, work, product, env, flags)
        still_unused = scan(dart, work, product + extra, env, flags) if extra else unused
        options = work / "analysis_options.yaml"
        excluded = re.search(r"^\s+exclude:\s*\n((?:\s*(?:-.*|#.*)?\n)+)", options.read_text(encoding="utf-8") + "\n", re.M) if options.is_file() else None
        excluded = re.findall(r"^\s*-\s*['\"]?([^'\"\n#]+)", excluded[1], re.M) if excluded else []
        excluded = [x.strip() for x in excluded if x.split("/")[0] in (*product, "**") and not GENERATED.search(x.strip())]
        conditional, missing, self_only = look_through(work, product, excluded)
        known = {(path, name) for path, name, _ in unused}
        self_only = {key: issue for key, issue in self_only.items() if key[:2] not in known}
        unused = {**unused, **self_only}

        own_paths = {}
        for path, name, _ in unused:
            own_paths.setdefault(name, set()).add(str(prefix / path))
        said = mentions(tree, files, set(own_paths), own_paths)
        has_commits = bool(run(["git", "rev-list", "--all", "-n1"], root))
        with ThreadPoolExecutor() as pool:
            past = dict(zip(own_paths, pool.map(lambda name: history(root, prefix, name), own_paths))) if has_commits else {}

        outside = tuple(f"{prefix / d}/" for d in extra)
        rows = []
        for (path, name, line), issue in sorted(unused.items()):
            if path in conditional:
                kind = "conditional_import"
            elif (path, name, line) in self_only:
                elsewhere = [f for f in said[name]["code"] if f not in {str(prefix / g) for g in issue["generated"]}]
                kind = "self_only" if not elsewhere else "test_or_tool_only" if all(f.startswith(outside) for f in elsewhere) else "named_elsewhere"
            elif (path, name, line) not in still_unused:
                kind = "test_or_tool_only"
            elif said[name]["code"]:
                kind = "named_elsewhere"
            else:
                kind = "unreferenced"
            rows.append({
                "kind": kind, "name": name, "type": issue["declarationType"],
                "at": f"{prefix / path}:{line}", "named_in": said[name]["code"][:5],
                "generated": issue.get("generated", []), "docs": said[name]["docs"][:5], "history": past.get(name, {"changes": 0, "first": "", "last": ""}),
            })

    if "--json" in sys.argv:
        print(json.dumps({"scanned": product + extra, "is_app": is_app, "missing_files": sorted(missing), "excluded": excluded, "items": rows}, ensure_ascii=False, indent=2))
        return
    print(f"扫过：{' '.join(product + extra)}；产品代码里没人用的公开声明 {len(rows)} 个")
    if not is_app:
        print("注意：没有 lib/main*.dart，可能是给别人用的包。先确认包外有没有人用，不能凭这份结果删。")
    if missing:
        print(f"注意：有 {len(missing)} 个被导入的文件不存在，多半没跑代码生成。先生成再扫，不然会误报：{', '.join(sorted(missing)[:3])}")
    if excluded:
        print(f"注意：analysis_options.yaml 排除了这些，没扫：{', '.join(excluded)}")
    titles = {
        "unreferenced": "没找到任何引用（仍要核对后才能删）",
        "named_elsewhere": "代码没引用，但别的文件里有同名文字（先看是不是动态调用）",
        "self_only": "只被自己引用，如 copyWith、单例（核对后可删，有同名文字的先看是不是动态调用）",
        "test_or_tool_only": f"只在 {' '.join(extra)} 里用到（先看里面有没有正式入口；只有测试在用、又没有「还没接上」的证据，就连测试一起列为可删）",
        "conditional_import": "按平台条件导入（扫描器看不全，别凭这份结果删）",
    }
    for kind, title in titles.items():
        group = [r for r in rows if r["kind"] == kind]
        if not group:
            continue
        print(f"\n## {title}：{len(group)}")
        for r in group:
            h = r["history"]
            print(f"- {r['name']}（{r['type']}）{r['at']}")
            if r["type"] == "extension":
                print("    扩展在调用处不写名字：仓库里有别的包时，要按它的方法名再搜一遍")
            if r["name"] == UNNAMED:
                continue
            if r["named_in"]:
                print(f"    同名文字：{', '.join(r['named_in'])}")
            if r["generated"]:
                print(f"    它的生成代码用到它，先看生成的东西有没有人用：{', '.join(r['generated'])}")
            if r["docs"]:
                print(f"    文档提到：{', '.join(r['docs'])}")
            print(f"    含这个名字的文本变过 {h['changes']} 次；首次 {h['first'] or '未提交'}；最近 {h['last'] or '未提交'}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # 系统编码不是 UTF-8 时，中文会打不出来
        stream.reconfigure(encoding="utf-8")
    main()
