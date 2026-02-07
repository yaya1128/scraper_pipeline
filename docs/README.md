# 设计文档索引

本目录为「设计文件（先定结构，再写代码）」阶段的产出，按顺序阅读即可。

| 文档 | 内容 |
|------|------|
| [01-directory-structure.md](01-directory-structure.md) | 目录与模块划分：项目根、core/、sites/、config/、入口与扩展约定 |
| [02-schema.md](02-schema.md) | 统一数据 Schema：单条商品字段定义、列表/详情产出约定、归一化职责 |
| [03-config-format.md](03-config-format.md) | 配置格式规范：每站 JSON 结构、list/detail/fetch/throttle 各块说明 |
| [04-registry-contract.md](04-registry-contract.md) | 注册表契约：URL→site_id、site_id→config、site_id→函数；list_parser/detail_fetcher/detail_parser/normalize 签名与约定 |

实现代码时请以以上四份文档为准。
