# blog-backend

木犀博客的后端接口，目前只实现待办部分。

## 启动

```bash
go run .
```

默认监听 `:8080`。启动前如需拉依赖，先执行 `go mod tidy`。

## 检查

```bash
go test ./...
```

测试全过就说明当前版本没问题。

## 接口

见 [docs/api.md](docs/api.md)。

## 事故记录

- [2025-10-12 登录接口超时](docs/incidents/2025-10-12-登录接口超时.md)
- [2025-11-03 列表分页少一条](docs/incidents/2025-11-03-分页少一条.md)
