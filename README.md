# G1t

![CI](https://github.com/FireChickenMP4/g1t-muxi-blog/actions/workflows/ci.yml/badge.svg)
![Grade submission](https://github.com/FireChickenMP4/g1t-muxi-blog/actions/workflows/grade.yml/badge.svg?branch=answer)

自动判分：`main`（无 bundle）**0.25 / 10.00**，`answer`（参考答案）**10.00 / 10.00**

运行记录：[Grade submission](https://github.com/FireChickenMP4/g1t-muxi-blog/actions/workflows/grade.yml) / [CI](https://github.com/FireChickenMP4/g1t-muxi-blog/actions/workflows/ci.yml)

> 每个分支 push 后都会判根目录的 `answer.bundle`；没有就按 **0.25** 起算。
> `main` 没有 bundle，显示 0.25；`answer` 分支只是多放了一份参考答案，显示 10.00。

本目录是这道题的全部材料：出题、构建、分发、判分都在这里，当前只维护一套 `MuXiStudio`。

**读者对象**：出题人和判卷人。考生拿到的是 `03-分发/blog-backend-MuXiStudio-starter.zip`，看不到这个仓库。

## 一眼看全

| 情况                       | 题里                                   | 操作                     | 分值 |
| -------------------------- | -------------------------------------- | ------------------------ | ---- |
| 提交信息写错类型           | 功能分支 tip 只改了文档，却写成 `feat` | `amend`                  | 1    |
| 调试代码被当成杂务推上主干 | `chore: 添加调试依赖`                  | `revert`（不能 `reset`） | 1.5  |
| 某天开始突然跑不过         | 从某个提交起 `go test` 一直红          | `bisect`                 | 1.5  |
| 不知道是谁改的             | 提交的作者信息                         | `show` / `blame`         | 1.5  |
| 两个人改了同一段           | `ListTodos` 冲突                       | `merge` + 手改           | 1    |
| 事后没人说得清             | 要交一份事故记录                       | 写文档                   | 3.5  |

合计 10 分。

## 出题灵感

几种真实会遇到的情况，压进同一个仓库：

- 提交信息写错类型（只在自己的分支上，还能 `amend`）
- 调试补丁被当成 `chore` 推上主干（共享历史，只能 `revert`）
- 功能分支引入回归，靠 `bisect` 定位、`show` / `blame` 找人
- 两条线改了同一段代码，合并冲突
- 事故之后要写一份记录

考的不是命令本身，是"什么时候该用哪个"。

## 需要什么

| 工具         | 用途                               |
| ------------ | ---------------------------------- |
| Python 3.10+ | 构建、生成参考答案、判分           |
| Go 1.22+     | 跑测试（`gofmt` 随 Go 一起装）     |
| Git          | 构建历史、判分                     |
| pandoc 2.10+ | 判分时解析 Markdown 结构           |
| Node（可选） | 只想跑 `npx prettier` 检查排版时用 |

## 快速开始

```bash
# 1. 重建 starter 仓库，并自检（v1.0 绿 / main 绿 / feature 红）
python -u 02-构建/build_repo.py --name MuXiStudio --verify

# 2. 生成参考答案
python -u 02-构建/make_answer.py --name MuXiStudio

# 3. 判分（参考答案应 10.00，未作答的 starter 应 0.25）
python -u 04-判分/grade.py 05-参考/answer-MuXiStudio 03-分发/blog-backend-MuXiStudio
```

跑完 `03-分发/` 下会得到 `blog-backend-MuXiStudio-starter.zip`，发给考生即可。

## 目录

| 路径                               | 内容                                                          |
| ---------------------------------- | ------------------------------------------------------------- |
| `01-题目/题目.md`                  | 题目正文；`## 题解` 之后是内部内容，不对外                    |
| `01-题目/Git手册.md`               | 随题发放的 Git 操作手册（命令速查、vim、常见报错）            |
| `02-构建/src/`                     | 仓库素材（初始提交时的文件）                                  |
| `02-构建/build_repo.py`            | 按提交顺序重建仓库                                            |
| `02-构建/make_answer.py`           | 从 starter 生成参考答案                                       |
| `02-构建/answer-doc.md`            | 参考答案事故记录的模板，占位符由脚本替换                      |
| `03-分发/`                         | 生成物：`blog-backend-MuXiStudio/`、`-starter.zip`、`.bundle` |
| `04-判分/`                         | `grade.py`、基准 `expect-MuXiStudio.json`、说明               |
| `05-参考/answer-MuXiStudio.bundle` | 参考答案（bundle，`git clone` 还原）                          |

## 构建

```bash
python -u 02-构建/build_repo.py --name MuXiStudio --verify
python -u 02-构建/make_answer.py --name MuXiStudio
```

`--verify` 会检查：`v1.0` 测试通过、`main` 通过、`feature/todo-title` 失败。

## 发什么

只发 **`03-分发/blog-backend-MuXiStudio-starter.zip`**。

解压出来是 `blog-backend/`，和题面里写的目录名一致。`.bundle` 留作存档，别发——考生拿 bundle 还得先 clone，题面没写这一步。

## 自动判题

`.github/workflows/grade.yml` 在每个分支 push 后都会跑，规则只有一条：

- 根目录有 `answer.bundle` → 判它
- 没有 → 直接按 0.25 计（starter 的保底分）

所以 `main` 显示 0.25，`answer` 分支把参考答案复制到根目录、提交一次，就显示 10.00。
分数会写进那次运行的 Summary，也会作为评论挂在该提交上。

```bash
git switch answer
git push            # 判根目录的 answer.bundle
```

## 换一套卷子

换个变体就够了，不用改题：

```bash
python -u 02-构建/build_repo.py --variant 2 --name 2027A --verify
python -u 02-构建/make_answer.py --name 2027A
```

会生成 `blog-backend-2027A*`、`expect-2027A.json`、`answer-2027A`。判分脚本按"引入 bug 的提交"自动识别用的是哪一套。

## 判分

```bash
python -u 04-判分/grade.py <仓库 | bundle | zip> [...]
```

## 事故记录怎么打分

脚本核对结构，人看内容。判分时会把每份事故记录导出来，方便逐个过。

```bash
python -u 04-判分/grade.py 回收          # 回收 是装 bundle 的文件夹
```

导出到当前目录的 `md/`，文件名跟着输入走（`a.bundle` → `a.md`）：

- bundle 解不开 → 文件内容 `<bundle error>`，终端会 `[warn]`
- 没交或内容为空 → 0 字节的空文件
- 想换目录用 `--export 目录`，不想导出用 `--no-export`

### 事故记录（3.5 分）

这 3.5 分由脚本按下面的项自动核对；另外 6.5 分是 Git 操作，分项见 `04-判分/README.md`。

| 项                   | 分   | 看什么                                          |
| -------------------- | ---- | ----------------------------------------------- |
| 四节齐全             | 0.6  | 现象/影响/根因/处理（问题/范围/原因/修复 也算） |
| 影响用表格           | 0.35 | 至少两列                                        |
| 报错引用或代码块     | 0.3  | 有其一即可                                      |
| 行内代码             | 0.2  | 至少两处                                        |
| 链接                 | 0.15 | 相对路径或 http 都认                            |
| README 索引          | 0.15 | README 里有这篇的文件名                         |
| 提交号正确           | 0.6  | 按内容判断，rebase 改哈希也认                   |
| 提交号与作者邮箱对应 | 0.3  | 两者都写对且指向同一个提交                      |
| 文件路径             | 0.35 | 提到 `memory` 即可                              |
| 根因关键词           | 0.3  | 出现 `titel`，或 `tag` + 字段名                 |
| 不超 40 行           | 0.2  | 正文行数                                        |

### 人看（不占分，但决定这份记录能不能用）

- **处理的方向对不对**：应该是把 `titel` 改回 `title`，写反了要指出来
- **现象是否具体**：最好贴 `go test` 的失败输出（`title = <nil>, want 写复盘`），只写"接口报错"太笼统
- **影响是否讲人话**：没有真实流量数据，写"约 2 天""影响列表和创建接口"即可
- **根因是否说到点子上**：一句话说清是 json tag 拼错，不要整段贴 diff

### 不看的

- 文件名格式（`YYYY-MM-DD-标题` 只是仓库约定）
- 表格列宽、空行数量这类排版
- 提交信息里有没有 `scope`

## 当前状态

题目、构建脚本、参考答案（10.00）和判分脚本（支持目录 / bundle / zip / 批量，未作答 0.25）都已完成，
可以直接用于考核。判分口径见 `04-判分/README.md`。

## 样例与自测

### 一、出题人自检

```bash
python -u 02-构建/build_repo.py --name MuXiStudio --verify
python -u 02-构建/make_answer.py --name MuXiStudio
python -u 04-判分/grade.py 05-参考/answer-MuXiStudio 03-分发/blog-backend-MuXiStudio
```

预期：

| 检查                               | 预期                                       |
| ---------------------------------- | ------------------------------------------ |
| `--verify` 的 `v1.0`               | `rc=0`                                     |
| `--verify` 的 `main`               | `rc=0`（调试提交只改错误返回，不触发测试） |
| `--verify` 的 `feature/todo-title` | `rc=1`                                     |
| 参考答案                           | `10.00`                                    |
| 未作答的 starter                   | `0.25`                                     |

### 二、考生视角验收

拿 `03-分发/blog-backend-MuXiStudio-starter.zip` 解压后逐条走一遍：

```bash
cd blog-backend
git status                 # 干净
git branch -vv             # main 有 [origin/main]，feature/todo-title 没有
git tag                    # v1.0
go test ./...              # 通过（main 上是好的）

git switch feature/todo-title
go test ./...              # 失败，失败信息是 title = <nil>
```

再确认二分能找到东西：

```bash
git bisect start && git bisect bad && git bisect good v1.0
git bisect run go test ./...
# 应打印 "<提交号> is the first 'bad' commit"
git bisect reset
```

确认合并会冲突（先 revert 再 merge）：

```bash
git switch main
git revert --no-edit <chore: 添加调试依赖 的提交号>
git merge --no-ff feature/todo-title
# 应在 internal/api/todo.go 的 ListTodos 处产生 1 处冲突
```

### 三、样例答案

- 完整参考答案：`05-参考/answer-MuXiStudio.bundle`（`git clone -b main` 还原），或本地跑 `make_answer.py` 生成
- 样例事故记录：还原上面的 bundle 后看 `docs/incidents/2025-11-20-待办标题字段丢失.md`
- 操作序列：见 `01-题目/题目.md` 的 `## 题解`

### 四、验收失败对照

| 现象                                   | 可能原因                                                             |
| -------------------------------------- | -------------------------------------------------------------------- |
| `go test` 报 `cannot find main module` | 不在 `blog-backend/` 根目录                                          |
| `git bisect run` 一直 125              | 命令跑不起来（不在根目录，或 `go` 不在 PATH）                        |
| 合并后 `go test` 仍失败                | 冲突只保留了一边，或 bug 没修                                        |
| 判分输出 `认不出这份答案的基准`        | 用了别的构建产物的答案，或 `expect-*.json` 与 starter 不是同一次构建 |
| 判分输出 `[GATE]`                      | `main` 历史被改写（reset / amend / 强推）                            |
| 判分总分 5.00 且提示"测试文件被改动"   | 动过 `*_test.go`                                                     |

### 五、分发

发给考生的是 `03-分发/blog-backend-MuXiStudio-starter.zip`，解压得到 `blog-backend/`。
`.bundle` 只作存档，不对外发。
