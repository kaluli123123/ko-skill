# 接口层（src/api）

- `src/api` 只做参数检查和调用 `src/services`，不直接读写 `store`。写操作的审计日志在服务层统一记录。
