export interface Document {
  id: string;
  title: string;
  content: string;
  source_url: string | null;
  author: string | null;
  status: 'pending' | 'processed' | 'failed';
  created_at: string;
  updated_at: string | null;
}

export interface Card {
  id: string;
  doc_id: string;
  content: string;
  summary: string | null;
  card_type: 'concept' | 'fact' | 'opinion';
  created_at: string;
  updated_at: string | null;
  document_title?: string;
}

export interface Link {
  id: string;
  source_card_id: string;
  target_card_id: string;
  relation_type: 'supports' | 'contradicts' | 'relates';
  is_approved: boolean;
  reasoning: string | null;
  similarity_score: number | null;
  created_at: string;
  source_card_content?: string;
  target_card_content?: string;
}

export interface ReviewLog {
  id: string;
  card_id: string;
  review_date: string;
  quality_score: number;
  next_review_date: string;
  stability: number | null;
  difficulty: number | null;
  state: number | null;
}

export interface ReviewCard {
  card: Card;
  last_review: ReviewLog | null;
}

export interface DailyReview {
  date: string;
  total_due: number;
  cards: ReviewCard[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: Card[];
  timestamp?: string;
}

export interface PaginatedResponse<T> {
  total: number;
  items: T[];
  page: number;
  page_size: number;
}

export interface ReviewStats {
  total_cards: number;
  reviewed_cards: number;
  due_today: number;
  total_reviews: number;
}
