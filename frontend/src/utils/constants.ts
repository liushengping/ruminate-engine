export const CARD_TYPE_MAP: Record<string, { label: string; color: string }> = {
  concept: { label: '概念', color: 'blue' },
  fact: { label: '事实', color: 'green' },
  opinion: { label: '观点', color: 'orange' },
};

export const RELATION_TYPE_MAP: Record<string, { label: string; color: string }> = {
  supports: { label: '支持', color: 'green' },
  contradicts: { label: '矛盾', color: 'red' },
  relates: { label: '相关', color: 'blue' },
};

export const REVIEW_SCORE_MAP: Record<number, { label: string; color: string }> = {
  1: { label: '忘记了', color: 'red' },
  2: { label: '困难', color: 'orange' },
  3: { label: '良好', color: 'green' },
  4: { label: '简单', color: 'blue' },
};

export const STATUS_MAP: Record<string, { label: string; color: string }> = {
  pending: { label: '处理中', color: 'processing' },
  processed: { label: '已完成', color: 'success' },
  failed: { label: '失败', color: 'error' },
};
