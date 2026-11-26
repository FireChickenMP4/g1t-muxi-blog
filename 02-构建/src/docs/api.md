# 接口说明

所有接口返回统一结构：

| 字段   | 类型   | 说明               |
| ------ | ------ | ------------------ |
| `code` | int    | 业务码，0 表示成功 |
| `msg`  | string | 提示信息           |
| `data` | any    | 负载               |

## GET /health

返回 `pong`，用于存活检查。

## GET /api/todos

返回全部待办。

## POST /api/todos

请求体：

```json
{ "title": "写复盘" }
```

`title` 不能为空。
