# 系统架构

```
  碎片输入                     后端（FastAPI）                    前端
  ├ 网页剪藏              ┌──────────────────────────┐      ┌──────────┐
  ├ 链接                  │ ① 文档切分 + 向量化       │      │  React   │
  └ 笔记           ──────▶│ ② LLM 摘要 / 实体抽取     │◀────▶│  卡片流  │
                          │ ③ 向量相似度自动关联     │ API  │  复习界面│
                          │ ④ FSRS 复习调度          │      │  对话召回│
                          └────────────┬─────────────┘      └──────────┘
                                       │
              ┌────────────────────────┼────────────────────┐
              ▼                        ▼                    ▼
       PostgreSQL + pgvector        Redis + Celery        LLM Provider
       （向量 + 结构化存储）        （异步关联任务）       （OpenAI 兼容）
```

## 分层结构

| 层 | 关键文件 | 职责 |
|---|---|---|
| API | `app/api/` | cards / documents / links / reviews / chat 接口 |
| 服务 | `app/services/` | FSRS 调度、RAG 检索、LLM 封装、自动关联 |
| 模型 | `app/models/models.py` | 数据表 ORM 定义 |
| 任务 | `app/tasks/auto_linking.py` | Celery 异步知识关联 |
| 迁移 | `alembic/` | 数据库版本管理 |

## 核心技术

- **FSRS-5**：`app/services/fsrs.py` 实现间隔重复调度，按记忆稳定性与难度计算复习间隔。
- **RAG**：`app/services/rag_service.py` + `vector_search.py` 基于 pgvector 做语义检索。
- **自动关联**：`linking_service.py` 用向量相似度发现卡片间关联，形成知识网络。

## 设计取舍

- 全栈容器化：`Dockerfile` + `docker-compose.yml` 一键起全栈。
- 算法自实现：FSRS 直接用开源参数实现，不锁定特定商业服务。
- 异步解耦：知识关联与复习计算走 Celery，避免请求阻塞。

## 工程状态

- 已核验：Docker 部署配置、依赖清单、数据库迁移、目录分层完整。
- 待补：真实用户日志下的保持率评测（当前评测见 `results/fsrs_eval.md`，为确定性调度行为分析）。
