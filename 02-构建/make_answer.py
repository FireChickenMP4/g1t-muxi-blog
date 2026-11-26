"""Generate the reference answer from the built starter repo.

Usage:
    python -u make_answer.py --name MuXiStudio

Output: ../05-参考/answer[-name]/  (a full solution, tests green)
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def name_arg():
    if "--name" in sys.argv:
        return sys.argv[sys.argv.index("--name") + 1]
    if "--variant" in sys.argv:
        return "v" + sys.argv[sys.argv.index("--variant") + 1]
    return ""


NAME = name_arg()
SUFFIX = ("-" + NAME) if NAME else ""
SRC = HERE.parent / "03-分发" / ("blog-backend" + SUFFIX)
OUT = HERE.parent / "05-参考" / ("answer" + SUFFIX)
EXPECT = json.loads((HERE.parent / "04-判分" / ("expect" + SUFFIX + ".json")).read_text(encoding="utf-8"))

RESOLVED_LIST = '''func (h *Handler) ListTodos(w http.ResponseWriter, r *http.Request) {
\toffset, limit := parsePage(r)
\titems := h.store.List(offset, limit)
\tif v := r.URL.Query().Get("finished"); v != "" {
\t\titems = filterFinished(items, v == "true")
\t}
\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: map[string]any{
\t\t"items": items,
\t\t"total": len(items),
\t}})
}
'''


def write_lf(path, text):
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def gofmt(*paths):
    files = []
    for path in paths:
        if path.is_dir():
            files.extend(str(f) for f in path.rglob("*.go"))
        else:
            files.append(str(path))
    if files:
        subprocess.run(["gofmt", "-w", *files], capture_output=True, text=True)


def git(*args, check=True):
    env = dict(__import__("os").environ)
    env.update({
        "GIT_AUTHOR_NAME": "intern-a",
        "GIT_AUTHOR_EMAIL": "intern-a@example.com",
        "GIT_COMMITTER_NAME": "intern-a",
        "GIT_COMMITTER_EMAIL": "intern-a@example.com",
    })
    proc = subprocess.run(
        ["git", "-C", str(OUT), *args],
        env=env, capture_output=True, text=True, encoding="utf-8",
    )
    if check and proc.returncode != 0:
        print("[error] git " + " ".join(args))
        print(proc.stdout)
        print(proc.stderr)
        sys.exit(1)
    return proc


def main():
    import stat

    def onerror(func, p, exc):
        __import__("os").chmod(p, stat.S_IWRITE)
        func(p)

    for _ in range(6):
        if not OUT.exists():
            break
        try:
            shutil.rmtree(OUT, onerror=onerror)
            break
        except OSError:
            __import__("time").sleep(1)
    if OUT.exists():
        OUT.rename(OUT.with_name(OUT.name + "-stale-%d" % int(__import__("time").time())))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC, OUT)

    git("config", "user.name", "intern-a")
    git("config", "user.email", "intern-a@example.com")

    # 1. amend 写错的提交信息
    git("switch", "feature/todo-title")
    git("commit", "--amend", "-m", "docs: 补充 README 使用说明")

    # 2. 修掉 bug
    mem = OUT / "internal/store/memory.go"
    write_lf(mem, mem.read_text(encoding="utf-8").replace(EXPECT["tag_new"], EXPECT["tag_old"]))
    gofmt(OUT / "internal")
    git("add", "-A")
    git("commit", "-m", "fix: 修正待办字段的 json tag")

    # 2. revert 误推的调试提交
    git("switch", "main")
    subjects = git("log", "--format=%H %s", "main").stdout.splitlines()
    bad = next(line.split()[0] for line in subjects if "添加调试依赖" in line)
    git("revert", "--no-edit", bad)

    # 3. 合并，解冲突
    git("merge", "--no-ff", "feature/todo-title", "-m",
        "Merge branch 'feature/todo-title'", check=False)

    todo = OUT / "internal/api/todo.go"
    text = todo.read_text(encoding="utf-8")
    start = text.index("func (h *Handler) ListTodos")
    end = text.index("func (h *Handler) CreateTodo")
    write_lf(todo, text[:start] + RESOLVED_LIST + "\n" + text[end:])
    gofmt(OUT / "internal")
    git("add", "-A")
    git("commit", "--no-edit")

    # 4. 事故记录（提交号与 flag 从 expect 里取，避免重建后对不上）
    bug = EXPECT["bug"]
    bug_short = bug[:7]
    email = git("log", "-1", "--format=%ae", bug).stdout.strip()
    evidence = "作者邮箱是 `" + email + "`。"

    title = EXPECT["label"] + "字段丢失"
    doc_name = "2025-11-20-" + title.replace(" ", "") + ".md"
    doc = OUT / "docs/incidents" / doc_name
    template = (HERE / "answer-doc.md").read_text(encoding="utf-8")
    write_lf(doc, template.replace("{{TITLE}}", title)
             .replace("{{BUG_SHORT}}", bug_short)
             .replace("{{EVIDENCE}}", evidence))
    readme = OUT / "README.md"
    before = readme.read_text(encoding="utf-8")
    anchor = "- [2025-11-03 列表分页少一条](docs/incidents/2025-11-03-分页少一条.md)"
    if anchor not in before:
        print("[error] README 里找不到事故记录索引的锚点，参考答案会缺索引")
        sys.exit(1)
    write_lf(readme, before.replace(
        anchor,
        anchor + "\n- [2025-11-20 " + title + "](docs/incidents/" + doc_name + ")",
    ))
    git("add", "-A")
    git("commit", "-m", "docs: 补充" + title + "的事故记录")

    proc = subprocess.run(["go", "test", "./..."], cwd=str(OUT),
                          capture_output=True, text=True, encoding="utf-8")
    print("[verify] go test rc=%d" % proc.returncode)
    if proc.returncode != 0:
        print((proc.stdout + proc.stderr)[-1200:])
    print(git("log", "--graph", "--oneline", "-8").stdout)


if __name__ == "__main__":
    main()
