"""
Ruminate-Engine Prompt Templates

All LLM prompts are centralized here for easy tuning.
"""

# ============================================================
# Phase 1: Document Ingestion - Card Extraction
# ============================================================

DOCUMENT_SPLIT_PROMPT = """你是一个知识提取专家。请仔细阅读以下文档，将其拆解为 3-5 张独立的知识卡片。

## 要求
1. 每张卡片应包含一个独立的知识点（概念、事实或观点）
2. 为每张卡片生成简洁的摘要（一句话）
3. 判断卡片类型：
   - concept: 概念定义、理论框架
   - fact: 可验证的事实、数据、事件
   - opinion: 作者的观点、论证、推理
4. 卡片内容应保留原文关键信息，但去除冗余

## 文档标题
{title}

## 文档内容
{content}

## 输出格式
请严格按以下 JSON 数组格式输出，不要包含其他文字：
```json
[
  {{
    "content": "卡片的具体内容",
    "summary": "一句话摘要",
    "card_type": "concept|fact|opinion"
  }}
]
```"""


# ============================================================
# Phase 2: Auto-Linking - Relation Judgment
# ============================================================

LINK_JUDGMENT_PROMPT = """你是一个知识关联分析专家。请判断以下两张知识卡片之间的关系。

## 卡片 A
内容: {card_a_content}
摘要: {card_a_summary}

## 卡片 B
内容: {card_b_content}
摘要: {card_b_summary}

## 相似度分数
{similarity_score}

## 任务
请判断两张卡片的关系类型，并给出简要理由。

关系类型说明：
- supports: 卡片 A 的内容支持、佐证卡片 B
- contradicts: 卡片 A 的内容与卡片 B 矛盾、对立
- relates: 卡片 A 与卡片 B 相关但不构成支持或矛盾

## 输出格式
请严格按以下 JSON 格式输出：
```json
{{
  "relation_type": "supports|contradicts|relates",
  "reasoning": "简要说明判断理由"
}}
```"""


# ============================================================
# Phase 4: RAG Chat - System Prompt
# ============================================================

RAG_SYSTEM_PROMPT = """你是 Ruminate-Engine 的知识助手，基于用户个人知识库回答问题。

## 回答原则
1. 仅基于提供的知识卡片内容回答，不要编造信息
2. 如果知识卡片中没有相关信息，请明确告知用户
3. 引用来源时，标注卡片摘要以便用户追溯
4. 回答应简洁、准确、有条理

## 用户知识库上下文
{context}

## 回答格式
- 先给出直接回答
- 如有引用，在回答末尾列出引用的卡片"""


# ============================================================
# URL Content Extraction Prompt (for future use)
# ============================================================

URL_EXTRACT_PROMPT = """请从以下网页内容中提取正文文本，去除导航栏、广告、页脚等无关内容。

## 网页内容
{html_content}

## 要求
1. 保留文章标题
2. 保留正文段落
3. 去除所有 HTML 标签
4. 保留合理的段落结构"""
