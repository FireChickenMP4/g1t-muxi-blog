# Git 操作手册

> 大肥鱼给你了一些提示，快说谢谢大肥鱼。

本题按结果判分，用哪条命令都行，图形化工具也可以。下面按任务给出 "要做成什么样" 和常见写法。

## 先会用 vim 改一行字

后面有几条命令会打开编辑器（`git commit` 不带 `-m`、`git revert` 不带 `--no-edit`）。如果默认编辑器是 vim，先记住下面这几下就够了。

vim 有两个模式：

- **命令模式**：打开文件时就在这个模式，按键被当成命令，直接打字是打不进去的
- **输入模式**：按 `i` 进入，这时候才能像记事本一样改字

| 想做什么       | 按键   |
| -------------- | ------ |
| 开始编辑       | `i`    |
| 回到命令模式   | `Esc`  |
| 保存           | `:w`   |
| 退出           | `:q`   |
| 保存并退出     | `:wq`  |
| 不保存退出     | `:q!`  |
| 保存并强制退出 | `:wq!` |

冒号是 `Shift + ;` 打出来的。vim 区分大小写，`:WQ` 不是命令，要么 `:wq` 要么 `:wq!`。

一次完整的修改：`i` → 改字 → `Esc` → `:wq` → 回车。

不想用 vim 的话可以换掉默认编辑器，比如 VSCode：

```bash
git config --global core.editor "code --wait"
```

## 先看清仓库

```bash
git status                     # 在哪个分支、有没有未提交的改动
git branch -a                  # 有哪些分支
git log --oneline --graph --all --decorate   # 全部历史；看 origin/main 挂在哪一条上
git remote -v                  # 远端指向哪

git diff                       # 工作区里还没暂存的改动
git diff --staged              # 已经 git add、还没提交的改动
git diff HEAD~1 HEAD           # 上一次提交改了什么（也可以直接用 git show）
```

本题里你应该能看到三条本地分支：`main`、`feature/todo-title`、`fix/legacy`，另外还有一个 `origin/main`，以及一个标签 `v1.0`。

## 改提交信息（amend）

只适用于 **还没推送到远端、只有你本地有** 的提交。

```bash
git switch feature/todo-title
git commit --amend            # 在编辑器里把类型改成约定要求的
```

```bash
git log --oneline -3           # 自查：提交信息变了，提交数量没变
```

注意：amend 会换掉提交号。推过的提交不能这么干。

## 撤销已推送的提交（revert）

```bash
git switch main
git log --oneline              # 找到 "添加调试依赖" 那个提交
git revert --no-edit <提交号>   # 生成一个反向提交
```

```bash
git log --oneline -3           # 自查：多了一个 Revert 提交，原来的提交还在
```

**不要** 用下面这些：

```bash
git reset --hard HEAD~1        # 会改写共享历史
git push --force               # 同上
```

## 二分定位（bisect）

前提：知道一个 "好" 的版本（本题就是上游的 `v1.0` 标签），并且有能自动判断好坏的命令。

```bash
git switch feature/todo-title
go test ./...                  # 确认现在确实是坏的

git bisect start
git bisect bad                 # 当前版本坏
git bisect good v1.0           # 这个版本是好的
git bisect run go test ./...   # 让它自己跑
```

跑完之后 Git 会打印类似这样的一行：

```text
<提交号> is the first 'bad' commit
```

记下这个提交号（写事故记录要用）。

```bash
git bisect reset               # 收尾，回到原来的分支
```

如果中途想手动判断，也可以在每次 `git bisect` 停下来的版本上跑 `go test ./...`，然后 `git bisect good` 或 `git bisect bad`。

## 看是谁改的

```bash
git show <提交号>                          # 这个提交改了什么
git show <提交号> --format=fuller          # 连带作者、邮箱、时间
git blame <文件>                           # 每一行是谁改的（先用 git show 看清是哪个文件）
git log --format='%h %an <%ae> %s' -10     # 最近几条的作者信息
```

按第四件的要求，从那个提交的作者信息里取作者邮箱。仓库里不止一处，只有与这个提交绑定的那一个是对的。

## 合并并解冲突

```bash
git switch main
git merge --no-ff feature/todo-title
```

冲突时：

```bash
git status                                 # 哪个文件冲突
# 打开文件，删掉 <<<<<<<  =======  > >>>>>> 标记，改成两边都要的结果
git add <冲突文件>
git diff --cached --check                  # 有残留的冲突标记会直接报出来
git commit                                 # 完成合并提交

go test ./...                              # 自查：必须通过
```

冲突文件里会出现类似这样的标记：

```text
<<<<<<< HEAD
启动命令是 `go run .`，默认监听 8080。
=======
启动命令是 `go run .`，需要先执行 `go mod tidy`。
>>>>>>> feature/docs
```

同一行被两边都改过，Git 就不会替你选，而是把两边都摆出来。删掉三行标记，按实际需要合成一份：

```text
启动命令是 `go run .`，需要先执行 `go mod tidy`，默认监听 8080。
```

如果两边改的是同一个值、只能留一个，那就挑一个。这题里两侧都有关键内容，不能丢，所以整份取一边（`--ours` / `--theirs`）是不对的。

如果 Git 开了 `merge.conflictstyle=diff3`，中间还会多一段 `|||||||` 的原始版本，同样删掉。

想放弃这次合并：

```bash
git merge --abort
```

## 打包交付

```bash
git bundle create answer.bundle --all
git clone -b main answer.bundle .\check    # 自查：能 clone 出来才算成功
```

## 交卷前自查

- [ ] `git log --merges --oneline` 至少有一条，是你这次的合并
- [ ] 被改过的那条提交信息类型正确，且没有多出一条内容重复的提交
- [ ] `main` 上有 revert 提交，且调试代码已经不在代码里
- [ ] `go test ./...` 通过
- [ ] `git diff --cached --check` 没有输出（提交前），或仓库里搜不到 `<<<<<<<`
- [ ] 事故记录里写了提交短哈希和作者邮箱，两者对得上
- [ ] `answer.bundle` 能 clone 出来

## 常见报错

| 报错                                             | 原因                         | 处理                                           |
| ------------------------------------------------ | ---------------------------- | ---------------------------------------------- |
| `You are in the middle of a merge`               | 上次合并没收尾               | 解决后 `git commit`，或 `git merge --abort`    |
| `error: Your local changes would be overwritten` | 有未提交改动                 | 先提交，或 `git stash`                         |
| `fatal: not a git repository`                    | 不在仓库目录里               | `cd` 到 `blog-backend/`                        |
| `go: cannot find main module`                    | 同上                         | 同上                                           |
| `git bisect run` 返回 125/127 或直接中止         | 脚本跑不起来                 | 确认在仓库根目录；Windows 上用 `go test ./...` |
| `sh: command not found`                          | cmd / PowerShell 里没有 `sh` | 直接用 `go test ./...`                         |
| 中文文件名显示成 `\344\270\255`                  | 默认转义                     | `git config --global core.quotepath false`     |
