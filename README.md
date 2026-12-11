# Ruminate Engine

## Research notes

> **研究问题**：如何把间隔重复记忆算法（FSRS）与检索增强生成（RAG）结合，让碎片化输入自动转化为可长期保留、彼此关联且可被对话调用的结构化知识？

> **方法**：FastAPI + React 全栈，PostgreSQL + pgvector 存储向量，Celery 驱动自动关联与复习调度；FSRS 计算复习间隔，LLM 负责摘要、链接抽取与自动关联，RAG 提供对话式召回。

> **贡献**：① FSRS 与 RAG 融合的知识反刍架构；② 基于向量相似度的自动知识关联流水线；③ 可一键部署的 Docker Compose 工程化实现。

> **评测与局限**：见 [`results/fsrs_eval.md`](results/fsrs_eval.md)。局限：尚未在大规模真实语料上验证，关联质量依赖 embedding 模型。

---

个人知识反刍引擎：将碎片信息转化为持久知识（FastAPI + React + FSRS + RAG）。

