"""Build the blog-backend exam repo, one commit at a time.

Usage:
    python -u build_repo.py --name MuXiStudio --verify
    python -u build_repo.py --variant 2 --name 2027A

Output: ../03-分发/blog-backend[-name]/{,.zip,.bundle} 与 04-判分/expect[-name].json
"""

import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def b64(text):
    return base64.b64encode(text.encode("utf-8")).decode("ascii")
SRC = HERE / "src"
OUT = HERE.parent / "03-分发"

VARIANTS = {
    1: {
        "tag_old": '`json:"title"`',
        "tag_new": '`json:"titel"`',
        "subject": "refactor: 待办结构体字段对齐",
        "token": "5e7c19",
        "label": "待办标题",
    },
    2: {
        "tag_old": '`json:"id"`',
        "tag_new": '`json:"ID"`',
        "subject": "refactor: 统一待办字段命名",
        "token": "3d8a41",
        "label": "待办 ID",
    },
    3: {
        "tag_old": '`json:"title"`',
        "tag_new": '`json:"titel"`',
        "subject": "refactor: 调整待办序列化顺序",
        "token": "b60f27",
        "label": "待办标题",
    },
}


def variant_arg():
    if "--variant" in sys.argv:
        return int(sys.argv[sys.argv.index("--variant") + 1])
    return 1


def name_arg():
    if "--name" in sys.argv:
        return sys.argv[sys.argv.index("--name") + 1]
    return ""


VID = variant_arg()
V = VARIANTS[VID]
NAME = name_arg()
REPO_NAME = "blog-backend" + (("-" + NAME) if NAME else "")
EXPECT_NAME = "expect" + (("-" + NAME) if NAME else "") + ".json"
REPO = OUT / REPO_NAME



def rmtree(path):
    import stat

    def onerror(func, p, exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    path = Path(path)
    for _ in range(6):
        if not path.exists():
            return
        try:
            shutil.rmtree(path, onerror=onerror)
            return
        except OSError:
            time.sleep(1)
    try:
        path.rename(path.with_name(path.name + "-stale-%d" % int(time.time())))
        print("[warn] 删不掉，已改名让路: " + str(path))
    except OSError:
        print("[warn] 目录被占用，构建可能失败: " + str(path))

AUTHORS = {
    "senior": ("laoxuezhang", "laoxuezhang-4c1e9a@example.com"),
    "intern": ("intern-a", "intern-a-8f2b7d@example.com"),
    "intern2": ("intern-b", "intern-b-2b8e4d@example.com"),
    "b": ("intern-b", "intern-b-2b8e4d@example.com"),
    "hotfix": ("hotfix", "hotfix-91af03@example.com"),
    "bug": ("dev", "dev-%s@example.com" % V["token"]),
}

DECOY_EMAILS = [
    "laoxuezhang-4c1e9a@example.com",
    "intern-a-8f2b7d@example.com",
    "intern-b-2b8e4d@example.com",
    "hotfix-91af03@example.com",
]


def git(*args, check=True, author="senior", date=None):
    name, email = AUTHORS[author]
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": name,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_NAME": name,
        "GIT_COMMITTER_EMAIL": email,
    })
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    proc = subprocess.run(
        ["git", "-C", str(REPO), *args],
        env=env, capture_output=True, text=True, encoding="utf-8",
    )
    if check and proc.returncode != 0:
        print("[error] git " + " ".join(args))
        print(proc.stdout)
        print(proc.stderr)
        sys.exit(1)
    return proc


def write_lf(path, text):
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def gofmt_repo():
    files = [str(f) for f in REPO.rglob("*.go")]
    if files:
        subprocess.run(["gofmt", "-w", *files], capture_output=True, text=True)


def commit(message, author="senior", date=None, body=None):
    gofmt_repo()
    git("add", "-A")
    if body:
        git("commit", "-m", message, "-m", body, author=author, date=date)
    else:
        git("commit", "-m", message, author=author, date=date)


def tag(name, message, date=None):
    git("tag", "-a", name, "-m", message, date=date)


def copy_src(*rels):
    for rel in rels:
        src = SRC / rel
        dst = REPO / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if dst.suffix != ".png":
            write_lf(dst, read_text(dst))


def patch(rel, old, new, count=1):
    path = REPO / rel
    text = read_text(path)
    found = text.count(old)
    if found != count:
        print("[error] patch anchor mismatch in %s: found %d, want %d" % (rel, found, count))
        print("--- anchor ---")
        print(repr(old))
        sys.exit(1)
    write_lf(path, text.replace(old, new))


def append(rel, text):
    path = REPO / rel
    write_lf(path, read_text(path).rstrip() + "\n\n" + text.strip() + "\n")


UPDATE_HANDLER = '''func (h *Handler) UpdateTodo(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil {
		writeJSON(w, http.StatusBadRequest, response{Code: 400, Msg: "invalid id"})
		return
	}

	var req struct {
		Finished bool `json:"finished"`
	}
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeJSON(w, http.StatusBadRequest, response{Code: 400, Msg: "invalid body"})
		return
	}

	todo, ok := h.store.Update(id, req.Finished)
	if !ok {
		writeJSON(w, http.StatusNotFound, response{Code: 404, Msg: "todo not found"})
		return
	}
	writeJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: todo})
}'''

QUERY_INT = '''func queryInt(r *http.Request, key string, fallback int) int {
	raw := r.URL.Query().Get(key)
	if raw == "" {
		return fallback
	}
	v, err := strconv.Atoi(raw)
	if err != nil || v < 0 {
		return fallback
	}
	return v
}'''

PARSE_PAGE = '''func parsePage(r *http.Request) (int, int) {
	return queryInt(r, "offset", 0), queryInt(r, "limit", 20)
}'''

FILTER = '''func filterFinished(items []store.Todo, want bool) []store.Todo {
	out := make([]store.Todo, 0, len(items))
	for _, t := range items {
		if t.Finished == want {
			out = append(out, t)
		}
	}
	return out
}'''

UPDATE_TEST = '''package api_test

import (
	"bytes"
	"encoding/json"
	"net/http"
	"strconv"
	"testing"
)

func TestUpdateTodo(t *testing.T) {
	srv := newServer(t)

	resp, err := http.Post(srv.URL+"/api/todos", "application/json", bytes.NewBufferString(`{"title":"写复盘"}`))
	if err != nil {
		t.Fatalf("create: %v", err)
	}
	defer resp.Body.Close()

	var created map[string]any
	if err := json.NewDecoder(resp.Body).Decode(&created); err != nil {
		t.Fatalf("decode create: %v", err)
	}
	item, ok := created["data"].(map[string]any)
	if !ok {
		t.Fatalf("data = %v, want object", created["data"])
	}
	idNum, ok := item["id"].(float64)
	if !ok {
		t.Fatalf("id = %v, want number", item["id"])
	}
	id := int(idNum)

	body := bytes.NewBufferString(`{"finished":true}`)
	req, err := http.NewRequest(http.MethodPatch, srv.URL+"/api/todos/"+strconv.Itoa(id), body)
	if err != nil {
		t.Fatalf("new request: %v", err)
	}
	req.Header.Set("Content-Type", "application/json")

	patchResp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("patch: %v", err)
	}
	defer patchResp.Body.Close()

	if patchResp.StatusCode != http.StatusOK {
		t.Fatalf("status = %d, want 200", patchResp.StatusCode)
	}
}'''

EXAMPLES = '''# 请求示例

创建一条待办：

```bash
curl -X POST localhost:8080/api/todos \\
  -H "Content-Type: application/json" \\
  -d '{"title":"写复盘"}'
```

查询全部待办：

```bash
curl localhost:8080/api/todos
```
'''


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    rmtree(REPO)
    for path in (OUT / (REPO_NAME + ".bundle"), OUT / (REPO_NAME + "-starter.zip")):
        if path.exists():
            path.unlink()
    REPO.mkdir(parents=True)

    git("init", "-b", "main")
    git("config", "user.name", "laoxuezhang")
    git("config", "user.email", "senior@example.com")
    git("config", "core.autocrlf", "false")

    # ---------------- main ----------------
    copy_src(
        "go.mod", "main.go", "README.md", "CONTRIBUTING.md", ".gitattributes",
        ".gitignore", ".env.example", "docs/api.md",
        "docs/incidents/2025-10-12-登录接口超时.md",
        "docs/incidents/2025-11-03-分页少一条.md",
        "internal/api/todo.go", "internal/api/todo_test.go",
        "internal/store/memory.go",
    )
    commit("chore: 初始化博客后端", date="2025-11-03T10:00:00+08:00")

    # 诱饵分支，永不合并
    git("checkout", "-b", "fix/legacy")
    (REPO / "internal/legacy").mkdir(parents=True, exist_ok=True)
    write_lf(REPO / "internal/legacy/debug.go",
             'package legacy\n\n// 临时的调试入口，用完删掉。\nconst DebugToken = "legacy-debug-7c2a"\n')
    commit("fix: remove legacy debug entry", author="b",
           date="2025-11-04T20:00:00+08:00")
    git("checkout", "main")

    (REPO / ".env.example").unlink()
    commit("chore: 移除本地调试配置", date="2025-11-04T09:20:00+08:00")

    patch("internal/api/todo.go",
          '\t"encoding/json"\n\t"net/http"\n',
          '\t"encoding/json"\n\t"net/http"\n\t"strconv"\n')
    patch("internal/api/todo.go",
          '\tmux.HandleFunc("POST /api/todos", h.CreateTodo)\n',
          '\tmux.HandleFunc("POST /api/todos", h.CreateTodo)\n'
          '\tmux.HandleFunc("PATCH /api/todos/{id}", h.UpdateTodo)\n')
    append("internal/api/todo.go", UPDATE_HANDLER)
    commit("feat: 增加待办更新接口", date="2025-11-06T15:40:00+08:00")

    # 发布点在 main 上，功能分支从它切出去
    tag("v1.0", "第一个可用版本", date="2025-11-07T09:00:00+08:00")

    # ---------------- feature/todo-title ----------------
    git("checkout", "-b", "feature/todo-title")

    write_lf(REPO / "docs/examples.md", EXAMPLES)
    git("add", "-A")
    git("commit", "-m", "docs: 补充创建接口示例", author="intern",
        date="2025-11-13T10:00:00+08:00")

    patch("README.md", "默认监听 `:8080`。",
          "默认监听 `:8080`。启动前如需拉依赖，先执行 `go mod tidy`。")
    commit("docs: 更新 README 的启动说明", author="intern", date="2025-11-13T14:10:00+08:00")

    patch(".gitignore", "*.log\n", "*.log\n*.exe\n")
    commit("chore: 补充可执行文件忽略规则", author="intern", date="2025-11-14T09:05:00+08:00")

    # 4. Todo 增加创建时间
    patch("internal/store/memory.go", 'import "sync"',
          'import (\n\t"sync"\n\t"time"\n)')
    patch("internal/store/memory.go",
          '\tFinished bool   `json:"finished"`\n',
          '\tFinished bool   `json:"finished"`\n\tCreatedAt time.Time `json:"created_at"`\n')
    patch("internal/store/memory.go", '\tt := Todo{ID: m.seq, Title: title}\n',
          '\tt := Todo{ID: m.seq, Title: title, CreatedAt: time.Now()}\n')
    commit("feat: 待办增加创建时间", author="intern", date="2025-11-14T11:20:00+08:00")

    # 5. 列表按创建时间倒序
    patch("internal/store/memory.go",
          'import (\n\t"sync"\n\t"time"\n)',
          'import (\n\t"sort"\n\t"sync"\n\t"time"\n)')
    patch("internal/store/memory.go",
          '\tfor _, t := range m.todos {\n\t\tout = append(out, t)\n\t}\n\treturn out\n',
          '\tfor _, t := range m.todos {\n\t\tout = append(out, t)\n\t}\n'
          '\tsort.Slice(out, func(i, j int) bool {\n'
          '\t\treturn out[i].CreatedAt.After(out[j].CreatedAt)\n\t})\n\treturn out\n')
    commit("feat: 列表按创建时间倒序", author="intern", date="2025-11-15T10:30:00+08:00")

    # 6. 拒绝空标题
    patch("internal/api/todo.go", '\t"strconv"\n', '\t"strconv"\n\t"strings"\n')
    patch("internal/api/todo.go",
          '\ttodo := h.store.Create(req.Title)\n',
          '\tif strings.TrimSpace(req.Title) == "" {\n'
          '\t\twriteJSON(w, http.StatusBadRequest, response{Code: 400, Msg: "title is required"})\n'
          '\t\treturn\n\t}\n\n\ttodo := h.store.Create(req.Title)\n')
    commit("fix: 拒绝空标题", author="intern", date="2025-11-16T09:40:00+08:00")

    # 7. 创建成功返回 201
    patch("internal/api/todo.go",
          '\ttodo := h.store.Create(req.Title)\n'
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: todo})\n',
          '\ttodo := h.store.Create(req.Title)\n'
          '\twriteJSON(w, http.StatusCreated, response{Code: 0, Msg: "created", Data: todo})\n')
    commit("feat: 创建成功返回 201", author="intern", date="2025-11-16T10:15:00+08:00")

    # 8. 补一个更新接口的测试
    write_lf(REPO / "internal/api/todo_update_test.go", UPDATE_TEST)
    commit("test: 补充更新接口测试", author="intern2", date="2025-11-17T14:00:00+08:00")

    # 9. 统一错误文案
    patch("internal/api/todo.go", '"invalid body"', '"请求体格式错误"', count=2)
    patch("internal/api/todo.go", '"invalid id"', '"待办 ID 不合法"')
    commit("chore: 统一错误提示文案", author="intern", date="2025-11-17T15:20:00+08:00")

    # 10. 分页（与 main 的分页信封冲突点）
    patch("internal/store/memory.go",
          'func (m *Memory) List() []Todo {',
          'func (m *Memory) List(offset, limit int) []Todo {')
    patch("internal/store/memory.go",
          '\treturn out\n}\n\nfunc (m *Memory) Update',
          '\n\tif offset >= len(out) {\n\t\treturn []Todo{}\n\t}\n'
          '\tout = out[offset:]\n'
          '\tif limit > 0 && limit < len(out) {\n\t\tout = out[:limit]\n\t}\n'
          '\treturn out\n}\n\nfunc (m *Memory) Update')
    patch("internal/api/todo.go",
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: h.store.List()})\n',
          '\toffset := queryInt(r, "offset", 0)\n'
          '\tlimit := queryInt(r, "limit", 20)\n'
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: h.store.List(offset, limit)})\n')
    append("internal/api/todo.go", QUERY_INT)
    commit("feat: 列表支持分页", author="intern", date="2025-11-18T10:05:00+08:00")

    # 11. BUG：字段 tag 拼错（作者邮箱就是这题的"答案"）
    patch("internal/store/memory.go", V["tag_old"], V["tag_new"])
    commit(V["subject"], author="bug", date="2025-11-18T16:45:00+08:00")

    # 12. 补分页说明
    append("docs/api.md", "## 分页\n\n`GET /api/todos` 支持 `offset` 与 `limit`，`limit` 默认 20。")
    commit("docs: 补充分页参数说明", author="intern", date="2025-11-18T17:30:00+08:00")

    # 13. 抽分页解析
    patch("internal/api/todo.go",
          '\toffset := queryInt(r, "offset", 0)\n\tlimit := queryInt(r, "limit", 20)\n',
          '\toffset, limit := parsePage(r)\n')
    append("internal/api/todo.go", PARSE_PAGE)
    commit("refactor: 提取分页解析函数", author="intern", date="2025-11-19T09:30:00+08:00")

    # 14. 补注释
    patch("internal/api/todo.go", 'type response struct {',
          '// response 是所有接口的统一返回结构。\ntype response struct {')
    commit("refactor: 补充响应结构注释", author="intern", date="2025-11-19T10:00:00+08:00")

    # 15. 按完成状态过滤
    patch("internal/api/todo.go",
          '\toffset, limit := parsePage(r)\n'
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: h.store.List(offset, limit)})\n',
          '\toffset, limit := parsePage(r)\n'
          '\titems := h.store.List(offset, limit)\n'
          '\tif v := r.URL.Query().Get("finished"); v != "" {\n'
          '\t\titems = filterFinished(items, v == "true")\n\t}\n'
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: items})\n')
    append("internal/api/todo.go", FILTER)
    commit("feat: 列表支持按完成状态过滤", author="intern", date="2025-11-19T11:20:00+08:00")

    # 16. 分支 tip：类型写错（amend 目标）
    patch("README.md", "## 事故记录",
          "## 使用说明\n\n所有接口都需要先登录再访问，token 放在 `Authorization` 头里。\n\n## 事故记录")
    commit("feat: 补充 README 使用说明", author="intern", date="2025-11-19T16:00:00+08:00")

    # ---------------- back to main ----------------
    git("checkout", "main")

    # 4. 误推的调试提交（要 revert）
    patch("main.go", '\t"net/http"\n',
          '\t"net/http"\n\t_ "net/http/pprof"\n')
    patch("internal/api/todo.go",
          '\tif err := json.NewDecoder(r.Body).Decode(&req); err != nil {\n'
          '\t\twriteJSON(w, http.StatusBadRequest, response{Code: 400, Msg: "invalid body"})\n'
          '\t\treturn\n\t}\n\n\ttodo := h.store.Create(req.Title)',
          '\tif err := json.NewDecoder(r.Body).Decode(&req); err != nil {\n'
          '\t\twriteJSON(w, http.StatusInternalServerError, response{Code: 500, Msg: err.Error(), Data: nil})\n'
          '\t\treturn\n\t}\n\n\ttodo := h.store.Create(req.Title)')
    commit("chore: 添加调试依赖", author="hotfix", date="2025-11-10T21:10:00+08:00")

    # 5. 列表改成分页信封（与分支的 ListTodos 冲突）
    patch("internal/api/todo.go",
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: h.store.List()})\n',
          '\titems := h.store.List()\n'
          '\twriteJSON(w, http.StatusOK, response{Code: 0, Msg: "ok", Data: map[string]any{\n'
          '\t\t"items": items,\n'
          '\t\t"total": len(items),\n'
          '\t}})\n')
    patch("internal/api/todo_test.go",
          '\titems, ok := listed["data"].([]any)\n'
          '\tif !ok || len(items) != 1 {\n'
          '\t\tt.Fatalf("data = %v, want one item", listed["data"])\n\t}\n',
          '\tenvelope, ok := listed["data"].(map[string]any)\n'
          '\tif !ok {\n\t\tt.Fatalf("data = %v, want envelope", listed["data"])\n\t}\n'
          '\titems, ok := envelope["items"].([]any)\n'
          '\tif !ok || len(items) != 1 {\n'
          '\t\tt.Fatalf("items = %v, want one item", envelope["items"])\n\t}\n'
          '\tif total, _ := envelope["total"].(float64); total != 1 {\n'
          '\t\tt.Fatalf("total = %v, want 1", envelope["total"])\n\t}\n')
    commit("feat: 列表接口返回分页信封", date="2025-11-12T11:05:00+08:00")

    # 让 "main 已经推送过" 这件事在仓库里留痕
    # 用一个放在 .git 里的裸仓库当 origin：fetch / push / branch -vv 都真实可用，且不依赖网络
    upstream = REPO / ".git" / "upstream.git"
    git("init", "--bare", "-q", str(upstream))
    git("remote", "add", "origin", ".git/upstream.git")
    git("push", "-q", "-u", "origin", "main")
    git("push", "-q", "origin", "--tags")
    git("remote", "set-head", "origin", "main")

    # 判分用的基准，钉死哈希，避免按提交信息重新解析被绕过
    import json
    import re

    out = git("log", "--all", "--format=%H|%s").stdout
    by_subject = {}
    for line in out.splitlines():
        h, _, s = line.partition("|")
        by_subject.setdefault(s.strip(), h)

    baseline = git("rev-parse", "main").stdout.strip()
    bug = by_subject[V["subject"]]
    bad = by_subject["chore: 添加调试依赖"]

    test_files = {}
    for ref in (baseline, "feature/todo-title"):
        ls = git("ls-tree", "-r", ref, "--", "internal").stdout
        for line in ls.splitlines():
            meta, _, path = line.partition("\t")
            if path.endswith("_test.go"):
                test_files.setdefault(path, meta.split()[2])

    expect = {
        "name": NAME or "default",
        "baseline": baseline,
        "bug": bug,
        "bad": bad,
        "email": AUTHORS["bug"][1],
        "decoys": DECOY_EMAILS,
        "branch": "feature/todo-title",
        "tag": "v1.0",
        "repo": REPO_NAME,
        "label": V["label"],
        "tag_old": V["tag_old"],
        "tag_new": V["tag_new"],
        "test_files": test_files,
    }
    expect_path = HERE.parent / "04-判分" / EXPECT_NAME
    write_lf(expect_path, json.dumps(expect, ensure_ascii=False, indent=2))
    print("[ok] expect : " + str(expect_path))

    git("bundle", "create", str(OUT / (REPO_NAME + ".bundle")), "--all")

    zip_path = OUT / (REPO_NAME + "-starter.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in REPO.rglob("*"):
            zf.write(path, Path("blog-backend") / path.relative_to(REPO))

    print("[ok] repo  : " + str(REPO))
    print("[ok] zip   : " + str(zip_path))
    print(git("log", "--graph", "--oneline", "--all", "--decorate", "-8").stdout)


def run_go_test():
    proc = subprocess.run(["go", "test", "./..."], cwd=str(REPO),
                          capture_output=True, text=True, encoding="utf-8")
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def verify():
    git("checkout", "-q", "v1.0")
    rc_good, out_good = run_go_test()
    print("[verify] v1.0    rc=%d (应为 0)" % rc_good)
    if rc_good != 0:
        print(out_good[-800:])

    git("checkout", "-q", "main")
    rc_main, out_main = run_go_test()
    print("[verify] main    rc=%d (应为 0，调试提交只影响错误返回，不触发测试)" % rc_main)
    if rc_main != 0:
        print(out_main[-800:])

    git("checkout", "-q", "feature/todo-title")
    rc_feat, _ = run_go_test()
    print("[verify] feature rc=%d (应为 1)" % rc_feat)
    git("checkout", "-q", "main")


if __name__ == "__main__":
    build()
    if "--verify" in sys.argv:
        verify()
