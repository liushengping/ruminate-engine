import client from './client';
import type { Document, Card, Link, ReviewLog, DailyReview, ReviewStats, PaginatedResponse } from '../types';

// Documents
export const createDocument = (data: { title: string; content: string; source_url?: string; author?: string }) =>
  client.post<Document>('/api/documents', data).then(r => r.data);

export const getDocuments = (page = 1, pageSize = 20, status?: string) =>
  client.get<PaginatedResponse<Document>>('/api/documents', { params: { page, page_size: pageSize, status } }).then(r => r.data);

export const getDocument = (id: string) =>
  client.get<Document>(`/api/documents/${id}`).then(r => r.data);

export const getDocumentCards = (id: string, page = 1, pageSize = 20) =>
  client.get<PaginatedResponse<Card>>(`/api/documents/${id}/cards`, { params: { page, page_size: pageSize } }).then(r => r.data);

// Cards
export const getCards = (page = 1, pageSize = 20, cardType?: string) =>
  client.get<PaginatedResponse<Card>>('/api/cards', { params: { page, page_size: pageSize, card_type: cardType } }).then(r => r.data);

export const getCard = (id: string) =>
  client.get<Card>(`/api/cards/${id}`).then(r => r.data);

// Links
export const getPendingLinks = (page = 1, pageSize = 20, relationType?: string) =>
  client.get<PaginatedResponse<Link>>('/api/links/pending', { params: { page, page_size: pageSize, relation_type: relationType } }).then(r => r.data);

export const getAllLinks = (page = 1, pageSize = 20, isApproved?: boolean, relationType?: string) =>
  client.get<PaginatedResponse<Link>>('/api/links', { params: { page, page_size: pageSize, is_approved: isApproved, relation_type: relationType } }).then(r => r.data);

export const reviewLink = (id: string, isApproved: boolean) =>
  client.post<Link>(`/api/links/${id}/review`, { is_approved: isApproved }).then(r => r.data);

export const batchReviewLinks = (linkIds: string[], isApproved: boolean) =>
  client.post('/api/links/batch-review', null, { params: { link_ids: linkIds, is_approved: isApproved } }).then(r => r.data);

// Reviews
export const submitReview = (cardId: string, qualityScore: number) =>
  client.post<ReviewLog>(`/api/reviews/submit`, { quality_score: qualityScore }, { params: { card_id: cardId } }).then(r => r.data);

export const getDueCards = (targetDate?: string, limit = 50) =>
  client.get<DailyReview>('/api/reviews/due', { params: { target_date: targetDate, limit } }).then(r => r.data);

export const getReviewStats = () =>
  client.get<ReviewStats>('/api/reviews/stats').then(r => r.data);

export const getReviewHistory = (cardId: string, limit = 20) =>
  client.get<ReviewLog[]>(`/api/reviews/cards/${cardId}/history`, { params: { limit } }).then(r => r.data);

// Chat
export const chat = (message: string, _topK = 10) =>
  client.post('/api/chat', { message, top_k: _topK }).then(r => r.data);

// Health
export const healthCheck = () => client.get('/').then(r => r.data);
