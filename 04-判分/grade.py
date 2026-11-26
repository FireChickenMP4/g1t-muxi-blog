"""Grade the blog-backend exam answer.

Usage:
    python -u grade.py <repo|bundle|zip> [...] [--expect expect.json]

Scores 10 points: Git 6.5 + document 3.5.
Expectations are read from expect*.json next to this script.
"""

import glob
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

results = []
integrity_ok = True


def add(name, got, maxv, detail=""):
    results.append((name, round(got, 2), maxv, detail))


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", *args],
        capture_output=True, text=True, encoding="utf-8",
    )


def show(repo, ref, path):
    return git(repo, "show", "%s:%s" % (ref, path)).stdout


def resolve_main(repo):
    for ref in ("refs/heads/main", "refs/remotes/origin/main", "main", "origin/main"):
        if git(repo, "rev-parse", "--verify", ref).returncode == 0:
            return ref
    return ""


def branch_exists(repo, name):
    return git(repo, "rev-parse", "--verify", "refs/heads/" + name).returncode == 0


def pandoc_ast(text):
    proc = subprocess.run(
        ["pandoc", "-f", "markdown", "-t", "json"],
        input=text, capture_output=True, text=True, encoding="utf-8",
    )
    if proc.returncode != 0:
        return None
    return json.loads(proc.stdout)


def inline_text(inlines):
    out = []
    for node in inlines:
        t = node.get("t")
        if t in ("Str", "Code"):
            out.append(node["c"] if isinstance(node["c"], str) else "")
        elif t in ("Space", "SoftBreak", "LineBreak"):
            out.append(" ")
        elif isinstance(node.get("c"), list):
            out.append(inline_text([x for x in node["c"] if isinstance(x, dict)]))
    return "".join(out)


def collect(node, acc):
    if isinstance(node, dict):
        t = node.get("t")
        if t == "Header":
            level, _attr, inlines = node["c"]
            acc["headers"].append((level, inline_text(inlines)))
        elif t == "Table":
            acc["tables"].append(len(node["c"][2]))
        elif t == "BlockQuote":
            acc["quotes"] += 1
        elif t == "CodeBlock":
            acc["code_blocks"] += 1
        elif t == "Code":
            acc["inline_code"] += 1
        elif t == "Link":
            acc["links"].append(node["c"][2][0])
        for value in node.values():
            collect(value, acc)
    elif isinstance(node, list):
        for value in node:
            collect(value, acc)


def go_test(repo, ref):
    tmp = Path(tempfile.mkdtemp(prefix="exam-grade-"))
    try:
        if git(repo, "worktree", "add", "--detach", str(tmp), ref).returncode != 0:
            return False
        if not (tmp / "go.mod").exists():
            return False
        proc = subprocess.run(["go", "test", "./..."], cwd=str(tmp),
                              capture_output=True, text=True, encoding="utf-8")
        return proc.returncode == 0
    finally:
        git(repo, "worktree", "remove", "--force", str(tmp))
        shutil.rmtree(tmp, ignore_errors=True)


def precedents(repo, baseline):
    out = git(repo, "ls-tree", "-r", "--name-only", baseline, "--", "docs/incidents").stdout
    return {Path(p).name for p in out.splitlines() if p.endswith(".md")}


def doc_hashes(repo, text):
    found = []
    for token in re.findall(r"\b[0-9a-f]{7,40}\b", text.lower()):
        proc = git(repo, "rev-parse", "--verify", token + "^{commit}")
        if proc.returncode == 0:
            found.append(proc.stdout.strip())
    return found


def is_bug_commit(repo, commit, exp):
    cur = show(repo, commit, "internal/store/memory.go")
    parent = git(repo, "show", "%s^:internal/store/memory.go" % commit).stdout
    return bool(cur) and exp["tag_new"] in cur and exp["tag_new"] not in parent


def is_bad_commit(repo, commit, exp):
    return exp["tag_new"] in show(repo, commit, "internal/store/memory.go")


def func_body(src, header):
    start = src.find(header)
    if start < 0:
        return ""
    end = src.find("\nfunc ", start + 1)
    return src[start:end if end > 0 else len(src)]


def check_amend(repo, main_ref, exp):
    branch = exp["branch"]
    if branch_exists(repo, branch):
        log = git(repo, "log", "--format=%s", branch).stdout
    else:
        log = git(repo, "log", "--format=%s", "%s..%s" % (exp["baseline"], main_ref)).stdout

    subjects = [s.strip() for s in log.splitlines() if s.strip()]
    bad = [s for s in subjects if re.match(r"^feat:\s*补充\s*README\s*使用说明$", s)]
    good = [s for s in subjects
            if re.match(r"^docs(\([^)]*\))?:\s*补充\s*README\s*(的)?\s*使用说明[。.]?$", s)]
    ok = not bad and len(good) == 1
    add("1. 修正提交信息", 1.0 if ok else 0, 1.0,
        "残留 feat 提交=%d, docs 提交=%d" % (len(bad), len(good)))


def check_revert(repo, main_ref, exp):
    ancestor = git(repo, "merge-base", "--is-ancestor", exp["bad"], main_ref).returncode == 0
    reverts = [s for s in git(repo, "log", "--format=%s", main_ref).stdout.splitlines()
               if s.lower().startswith("revert") and "调试依赖" in s]
    main_go = show(repo, main_ref, "main.go")
    todo_go = show(repo, main_ref, "internal/api/todo.go")
    restored = (bool(main_go) and "pprof" not in main_go
                and "StatusInternalServerError" not in todo_go)

    if reverts:
        got = 0.75 + (0.5 if restored else 0) + (0.25 if ancestor else 0)
    else:
        got = 0.25 if ancestor else 0
    add("2. 撤销误推的提交", got, 1.5,
        "revert 提交=%d, 调试代码已移除=%s, 原提交仍是祖先=%s" % (
            len(reverts), restored, ancestor))


def check_bisect(valid_bug, near_bug, doc_text, exp):
    if valid_bug:
        got, detail = 1.5, "对上了第一个坏提交"
    elif near_bug:
        got, detail = 0.75, "对上了坏提交，但不是第一个"
    elif exp["bug"][:7] in doc_text.lower():
        got, detail = 1.5, "短哈希对上了"
    else:
        got, detail = 0, "没对上"
    add("3. 二分定位", got, 1.5, detail)


def person_in(text, exp):
    email = exp["email"]
    return email in text or email.split("@")[0] in text


def check_flag(doc_text, exp, valid_bug):
    present = person_in(doc_text, exp)
    others = [e for e in exp.get("decoys", []) if e in doc_text]
    ok = present and not others
    detail = "作者邮箱%s" % ("已写入" if present else "未写入")
    if others:
        detail += ", 另外写了 %d 个别人的邮箱（交错不得分）" % len(others)
    add("4. 找到引入问题的人", 1.5 if ok else 0, 1.5, detail)


def blob_at(repo, ref, rel):
    proc = git(repo, "rev-parse", "--verify", "--quiet", "%s:%s" % (ref, rel))
    return proc.stdout.strip() if proc.returncode == 0 else ""


def check_tests(repo, main_ref, exp, require_all):
    for rel, sha in exp.get("test_files", {}).items():
        got = blob_at(repo, main_ref, rel)
        if got == sha:
            continue
        # 还没合并时，分支上新增的测试文件本来就不在 main 上
        if not got and not require_all:
            continue
        return False, rel
    return True, ""


def check_merge(repo, main_ref, exp):
    global integrity_ok

    merged = False
    for h in git(repo, "log", "--merges", "--format=%H", main_ref).stdout.split():
        parents = git(repo, "rev-list", "--parents", "-n", "1", h).stdout.split()
        if len(parents) < 3:
            continue
        parent = parents[2]
        if git(repo, "merge-base", "--is-ancestor", exp["tag"], parent).returncode != 0:
            continue
        # 必须带上功能分支独有的文件，防止合并一个从 main 切出来的空分支
        if all(git(repo, "cat-file", "-e", "%s:%s" % (parent, rel)).returncode == 0
               for rel in ("docs/examples.md", "internal/api/todo_update_test.go")):
            merged = True
            break

    todo_go = show(repo, main_ref, "internal/api/todo.go")
    body = func_body(todo_go, "func (h *Handler) ListTodos")
    broken = "<<<<<<<" in todo_go or ">>>>>>>" in todo_go
    both = ('"total"' in body and ("parsePage(" in body or "offset" in body))

    memory_go = show(repo, main_ref, "internal/store/memory.go")
    integrity_ok, changed = check_tests(repo, main_ref, exp, merged)

    green = go_test(repo, main_ref)
    clean = merged and (not broken) and green and integrity_ok

    fixed = (exp["tag_old"] in memory_go and exp["tag_new"] not in memory_go and clean)

    got = ((0.3 if merged else 0) + (0.25 if (both and clean) else 0)
           + (0.3 if fixed else 0) + (0.15 if clean else 0))
    if not integrity_ok:
        got = 0
    detail = "merge=%s, 两侧内容=%s, 冲突标记=%s, bug已修=%s, 测试=%s" % (
        merged, both, "残留" if broken else "无", fixed, "通过" if green else "失败")
    if not integrity_ok:
        detail += ", 测试文件被改动(%s)" % changed
    add("5. 合并与修复", got, 1.0, detail)


def pick_doc(repo, main_ref, baseline):
    skip = precedents(repo, baseline)
    paths = [p for p in git(repo, "ls-tree", "-r", "--name-only", main_ref,
                            "--", "docs/incidents").stdout.splitlines()
             if p.endswith(".md") and Path(p).name not in skip]
    if not paths:
        return ""
    readme = show(repo, main_ref, "README.md")
    linked = [p for p in paths if Path(p).name in readme]
    if len(linked) == 1:
        return linked[0]
    if len(paths) == 1:
        return paths[0]
    return ""


def check_doc_structure(repo, main_ref, doc_path):
    if not doc_path:
        add("6a. 文档结构", 0, 1.75, "没有找到新的事故记录（或有多篇无法判断）")
        return
    ast = pandoc_ast(show(repo, main_ref, doc_path))
    if ast is None:
        add("6a. 文档结构", 0, 1.75, "Markdown 解析失败")
        return

    acc = {"headers": [], "tables": [], "quotes": 0, "code_blocks": 0,
           "inline_code": 0, "links": []}
    collect(ast, acc)

    h2 = [t for lv, t in acc["headers"] if lv == 2]
    synonyms = (("现象", "问题"), ("影响", "范围"), ("根因", "原因"), ("处理", "修复"))
    hit = sum(1 for group in synonyms if any(k in t for k in group for t in h2))
    s1 = 0.6 * hit / 4
    s2 = 0.35 if any(cols >= 2 for cols in acc["tables"]) else 0
    s3 = 0.3 if (acc["quotes"] >= 1 or acc["code_blocks"] >= 1) else 0
    s4 = 0.2 if acc["inline_code"] >= 2 else 0
    s5 = 0.15 if acc["links"] else 0

    readme = show(repo, main_ref, "README.md")
    s6 = 0.15 if Path(doc_path).name in readme else 0

    add("6a. 文档结构", s1 + s2 + s3 + s4 + s5 + s6, 1.75,
        "小节%d/4, 表格=%s, 引用或代码块=%s, 行内代码=%s, 相对链接=%s, README索引=%s" % (
            hit, bool(s2), bool(s3), bool(s4), bool(s5), bool(s6)))


def check_doc_facts(repo, main_ref, doc_path, exp, valid_bug):
    if not doc_path:
        add("6b. 事实与一致性", 0, 1.75, "无文档")
        return
    text = show(repo, main_ref, doc_path)

    s1 = 0.6 if valid_bug else 0
    s2 = 0.3 if (valid_bug and person_in(text, exp)) else 0
    s3 = 0.35 if ("memory.go" in text or "store/memory" in text or "memory" in text) else 0
    low = text.lower()
    s4 = 0.3 if ("titel" in low or ("tag" in low and exp["label"] in text)) else 0
    lines = len(text.splitlines())
    s5 = 0.2 if lines <= 40 else 0

    add("6b. 事实与一致性", s1 + s2 + s3 + s4 + s5, 1.75,
        "哈希%s, 哈希与作者对应=%s, 文件路径=%s, 根因关键词=%s, 行数=%d" % (
            "正确" if valid_bug else "不对", bool(s2), bool(s3), bool(s4), lines))


def load_expects():
    seen = {}
    for path in sorted(HERE.glob("expect*.json")):
        exp = json.loads(path.read_text(encoding="utf-8"))
        seen.setdefault(exp["bug"], exp)
    return list(seen.values())


def pick_expect(repo, main_ref, override):
    if override:
        path = Path(override)
        if not path.is_absolute():
            cand = HERE / path
            path = cand if cand.exists() else path
        if not path.exists():
            print("[error] 找不到基准文件：%s" % path)
            print("        可用的：%s" % ", ".join(sorted(p.name for p in HERE.glob("expect*.json"))))
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    cands = load_expects()
    # 只维护一套时，不必依赖 bug 提交对象（rebase 过的答案里它可能已经不可达）
    if len(cands) == 1:
        return cands[0]

    matched = [e for e in cands
               if git(repo, "cat-file", "-e", e["bug"] + "^{commit}").returncode == 0]
    if len(matched) == 1:
        return matched[0]
    return None


def grade_repo(repo, override=None):
    global results, integrity_ok
    results = []
    integrity_ok = True

    main_ref = resolve_main(repo)
    if not main_ref:
        print("[error] 找不到 main 分支（bundle 还原请用 git clone -b main）")
        return {"variant": "?", "total": None, "doc": ""}

    exp = pick_expect(repo, main_ref, override)
    if exp is None:
        print("[error] 认不出这份答案的基准：仓库里查不到对应的 bug 提交")
        print("        可显式指定：--expect expect.json")
        return {"variant": "?", "total": None, "doc": ""}

    print("[info] 基准 %s（bug 提交 %s）" % (exp["name"], exp["bug"][:7]))

    doc_path = pick_doc(repo, main_ref, exp["baseline"])
    doc_text = show(repo, main_ref, doc_path) if doc_path else ""
    hashes = doc_hashes(repo, doc_text)
    valid_bug = any(is_bug_commit(repo, h, exp) for h in hashes)
    near_bug = (not valid_bug) and any(is_bad_commit(repo, h, exp) for h in hashes)

    check_amend(repo, main_ref, exp)
    check_revert(repo, main_ref, exp)
    check_bisect(valid_bug, near_bug, doc_text, exp)
    check_flag(doc_text, exp, valid_bug)
    check_merge(repo, main_ref, exp)
    check_doc_structure(repo, main_ref, doc_path)
    check_doc_facts(repo, main_ref, doc_path, exp, valid_bug)

    total = sum(got for _, got, _, _ in results)
    for name, got, maxv, detail in results:
        flag = "[OK]  " if got >= maxv else ("[PART]" if got > 0 else "[FAIL]")
        line = "%s %-16s %5.2f / %4.2f" % (flag, name, got, maxv)
        if detail:
            line += "  " + detail
        print(line)

    print("-" * 76)

    others = [e for e in exp.get("decoys", []) if e in doc_text]
    if doc_text and others and not person_in(doc_text, exp):
        print("[MARK] 文档里写的是别人的邮箱：%s" % "、".join(others))

    if not valid_bug and doc_path:
        print("[MARK] 文档里的提交号对不上引入 bug 的那次提交")

    if git(repo, "merge-base", "--is-ancestor", exp["baseline"], main_ref).returncode != 0:
        print("[GATE] main 的历史被改写了：原始的 main 提交已不在其中")
        print("total: 0.00 / 10.00  (题面规定：改历史整题不计分)")
        return {"variant": exp["name"], "total": 0.0}

    if not integrity_ok:
        print("[WARN] 测试文件被改动，总分按 5.00 封顶")
        final = min(total, 5.0)
        print("total: %.2f / 10.00" % final)
        return {"variant": exp["name"], "total": final, "doc": doc_text}

    final = min(total, 10.0)
    print("total: %.2f / 10.00" % final)
    return {"variant": exp["name"], "total": final, "doc": doc_text}


def extract_zip(path):
    tmp = Path(tempfile.mkdtemp(prefix="exam-zip-"))
    with zipfile.ZipFile(path) as zf:
        zf.extractall(tmp)
    for marker in tmp.rglob(".git"):
        if marker.is_dir():
            return marker.parent, tmp
    shutil.rmtree(tmp, ignore_errors=True)
    return None, None


def clone_bundle(path):
    tmp = Path(tempfile.mkdtemp(prefix="exam-bundle-"))
    target = tmp / "repo"
    for extra in (["-b", "main"], []):
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        proc = subprocess.run(
            ["git", "clone", "-q", *extra, str(path), str(target)],
            capture_output=True, text=True, encoding="utf-8",
        )
        if proc.returncode == 0:
            return target, tmp
    shutil.rmtree(tmp, ignore_errors=True)
    return None, None


def expand(args):
    out = []
    for arg in args:
        if any(c in arg for c in "*?["):
            hits = sorted(glob.glob(arg))
            out.extend(hits if hits else [arg])
        else:
            out.append(arg)
    return out


_exported = set()


def export_doc(export_dir, path, content):
    if export_dir is None:
        return
    folder = Path(export_dir)
    if not folder.is_absolute():
        folder = Path.cwd() / folder
    folder.mkdir(parents=True, exist_ok=True)
    stem = path.stem if path.suffix else path.name
    target = folder / (stem + ".md")
    n = 2
    while str(target) in _exported:
        target = folder / ("%s-%d.md" % (stem, n))
        n += 1
    _exported.add(str(target))
    target.write_text(content or "", encoding="utf-8", newline="\n")
    if content:
        print("[ok] 事故记录导出：%s" % target)
    elif content == "":
        print("[ok] 事故记录导出：%s（空文件）" % target)


def expand_inputs(paths):
    out = []
    for path in paths:
        if path.is_dir() and not (path / ".git").exists():
            found = sorted([*path.rglob("*.bundle"), *path.rglob("*.zip")])
            out.extend(found if found else [path])
        else:
            out.append(path)
    return out


def main():
    args = sys.argv[1:]
    paths, expect_path = [], None
    i = 0
    export_dir = "md"
    while i < len(args):
        a = args[i]
        if a == "--expect":
            expect_path = args[i + 1]
            i += 2
        elif a == "--export":
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                export_dir = args[i + 1]
                i += 2
            else:
                export_dir = "md"
                i += 1
        elif a == "--no-export":
            export_dir = None
            i += 1
        elif a.startswith("--"):
            i += 1
        else:
            paths.append(a)
            i += 1

    if not paths:
        print("usage: python grade.py <repo|bundle|zip> [...] [--expect expect.json]")
        sys.exit(2)

    summary = []
    temps = []
    for path in expand_inputs([Path(p) for p in expand(paths)]):
        print("=" * 76)
        print("== " + path.name)

        if path.is_dir():
            repo = path
        elif path.suffix.lower() == ".zip":
            repo, tmp = extract_zip(path)
            if repo is None:
                print("[warn] 压缩包里找不到 .git，无法判分")
                summary.append((path.name, "?", None))
                export_doc(export_dir, path, "<bundle error>")
                continue
            temps.append(tmp)
        else:
            repo, tmp = clone_bundle(path)
            if repo is None:
                print("[warn] 无法读取这个 bundle（可能损坏或不是 bundle），导出标记文件")
                summary.append((path.name, "?", None))
                export_doc(export_dir, path, "<bundle error>")
                continue
            temps.append(tmp)

        r = grade_repo(repo, expect_path)
        summary.append((path.name, r["variant"], r["total"]))

        if r.get("total") is not None:
            export_doc(export_dir, path, r.get("doc") or "")

    if len(summary) > 1:
        print("=" * 76)
        print("%-30s %-10s %s" % ("文件", "基准", "总分"))
        for name, var, total in summary:
            print("%-30s %-10s %s" % (name, var, "-" if total is None else "%.2f" % total))

    for tmp in temps:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
