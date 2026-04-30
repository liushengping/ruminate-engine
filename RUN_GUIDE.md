# Ruminate-Engine 运行指南

## 前置条件

- **Docker & Docker Compose**（推荐方式）
- 或本地安装：Python 3.11+、PostgreSQL 16+、Redis 7+

---

## 方式一：Docker Compose 一键启动（推荐）

### 1. 配置环境变量

```bash
cd ruminate-engine
cp .env.example .env
```

编辑 `.env`，**必须配置 LLM API Key**（二选一）：

**使用 OpenAI：**
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-real-key-here
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

**使用本地 Ollama：**
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3.2
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

> 如果使用 Ollama，向量维度需要改为 768，并修改 `app/models/models.py` 中的 `Vector(1536)` 为 `Vector(768)`。

### 2. 启动所有服务

```bash
# 启动 PostgreSQL + Redis + API + Worker + Beat
docker-compose up -d

# 查看日志
docker-compose logs -f api
docker-compose logs -f worker
```

### 3. 初始化数据库

```bash
# 进入 API 容器执行数据库迁移
docker-compose exec api bash

# 生成初始迁移文件
alembic revision --autogenerate -m "initial"

# 执行迁移（建表）
alembic upgrade head
```

### 4. 验证服务

```bash
# 健康检查
curl http://localhost:8000/

# Swagger 文档
open http://localhost:8000/docs
```

---

## 方式二：本地开发启动

### 1. 启动基础设施

```bash
# 只启动 PostgreSQL 和 Redis
docker-compose up -d db redis

# 验证 pgvector 扩展已启用
docker-compose exec db psql -U postgres -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，配置 LLM API Key
```

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 4. 初始化数据库

```bash
# 生成迁移
alembic revision --autogenerate -m "initial"

# 建表
alembic upgrade head
```

### 5. 启动服务（需要 3 个终端）

```bash
# 终端 1: FastAPI
uvicorn app.main:app --reload --port 8000

# 终端 2: Celery Worker
celery -A app.core.celery_app worker --loglevel=info --queues=ingestion,linking,celery

# 终端 3: Celery Beat（定时任务，可选）
celery -A app.core.celery_app beat --loglevel=info
```

---

## 功能测试流程

### Phase 1: 文档摄入

```bash
# 创建文档（触发异步拆解）
curl -X POST http://localhost:8000/api/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "深度学习基础",
    "content": "神经网络是一种模拟人脑神经元连接的计算模型。深度学习是机器学习的一个分支，使用多层神经网络来学习数据的层次化表示。反向传播算法是训练神经网络的核心方法，通过计算损失函数对权重的梯度来更新参数。卷积神经网络（CNN）特别适合图像处理任务，而循环神经网络（RNN）则擅长处理序列数据。Transformer 架构通过自注意力机制实现了并行化的序列处理，成为当前 NLP 领域的主流模型。",
    "author": "AI研究者"
  }'

# 查看文档状态
curl http://localhost:8000/api/documents

# 查看生成的卡片（等 Worker 处理完成后）
curl http://localhost:8000/api/documents/{document_id}/cards
```

### Phase 2: 智能双链

```bash
# 查看待审核的链接
curl http://localhost:8000/api/links/pending

# 审核链接
curl -X POST "http://localhost:8000/api/links/{link_id}/review" \
  -H "Content-Type: application/json" \
  -d '{"is_approved": true}'
```

### Phase 3: 间隔重复

```bash
# 查看今日待复习
curl http://localhost:8000/api/reviews/due

# 提交复习评分（1=Again, 2=Hard, 3=Good, 4=Easy）
curl -X POST "http://localhost:8000/api/reviews/submit?card_id={card_id}" \
  -H "Content-Type: application/json" \
  -d '{"quality_score": 3}'

# 查看复习统计
curl http://localhost:8000/api/reviews/stats
```

### Phase 4: RAG 问答

```bash
# 普通问答
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "什么是反向传播算法？", "top_k": 5}'

# 流式问答（SSE）
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "CNN 和 RNN 有什么区别？"}' \
  --no-buffer
```

---

## API 文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

---

## 常见问题

### Q: Worker 日志显示 "Failed to dispatch auto-linking"
A: 正常现象，表示 Redis 未连接。确保 Redis 已启动。

### Q: 文档状态一直是 pending
A: 检查 Worker 是否运行，以及 LLM API Key 是否正确配置。

### Q: 向量检索返回空结果
A. 确认 pgvector 扩展已启用：`SELECT extname FROM pg_extension WHERE extname = 'vector';`

### Q: 使用 Ollama 时向量维度不匹配
A. 修改 `app/models/models.py` 第 71 行 `Vector(1536)` 为 `Vector(768)`，然后重新生成迁移。
