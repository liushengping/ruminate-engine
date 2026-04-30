import React, { useEffect, useState } from 'react';
import { Typography, Card as AntCard, Button, Space, Tag, Empty, Spin, Result, Progress, Row, Col } from 'antd';
import { RedoOutlined, FrownOutlined, SmileOutlined, CrownOutlined } from '@ant-design/icons';
import { getDueCards, submitReview } from '../api';
import type { ReviewCard } from '../types';
import { CARD_TYPE_MAP } from '../utils/constants';

const { Title, Paragraph, Text } = Typography;

const scoreButtons = [
  { score: 1, icon: <RedoOutlined />, label: '忘记了', color: '#ff4d4f', bg: '#fff1f0' },
  { score: 2, icon: <FrownOutlined />, label: '困难', color: '#faad14', bg: '#fffbe6' },
  { score: 3, icon: <SmileOutlined />, label: '良好', color: '#52c41a', bg: '#f6ffed' },
  { score: 4, icon: <CrownOutlined />, label: '简单', color: '#1677ff', bg: '#e6f4ff' },
];

const Review: React.FC = () => {
  const [dueCards, setDueCards] = useState<ReviewCard[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [completed, setCompleted] = useState(0);

  const loadDueCards = async () => {
    setLoading(true);
    try {
      const res = await getDueCards();
      setDueCards(res.cards);
    } catch { /* handled */ }
    finally { setLoading(false); }
  };

  useEffect(() => { loadDueCards(); }, []);

  const currentCard = dueCards[currentIndex];
  const progress = dueCards.length > 0 ? Math.round(((currentIndex) / dueCards.length) * 100) : 0;

  const handleScore = async (score: number) => {
    if (!currentCard || submitting) return;
    setSubmitting(true);
    try {
      await submitReview(currentCard.card.id, score);
      setCompleted(c => c + 1);
      if (currentIndex + 1 < dueCards.length) {
        setCurrentIndex(i => i + 1);
        setFlipped(false);
      } else {
        setDueCards([]);
      }
    } catch { /* handled */ }
    finally { setSubmitting(false); }
  };

  if (loading) return <div style={{ textAlign: 'center', padding: 100 }}><Spin size="large" /></div>;

  if (dueCards.length === 0 && !loading) {
    return (
      <div>
        <Title level={4}>📅 间隔重复</Title>
        {completed > 0 ? (
          <Result status="success" title="复习完成！" subTitle={`本次复习了 ${completed} 张卡片`} extra={<Button type="primary" onClick={loadDueCards}>再检查一次</Button>} />
        ) : (
          <Empty description="今天没有待复习的卡片 🎉" />
        )}
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>📅 间隔重复</Title>
        <Text type="secondary">{currentIndex + 1} / {dueCards.length}</Text>
      </div>
      <Progress percent={progress} showInfo={false} strokeColor="#1677ff" style={{ marginBottom: 24 }} />

      <AntCard
        style={{ minHeight: 300, cursor: 'pointer', transition: 'all 0.3s' }}
        onClick={() => setFlipped(!flipped)}
        hoverable
      >
        <Space style={{ marginBottom: 16 }}>
          <Tag color={CARD_TYPE_MAP[currentCard.card.card_type]?.color}>
            {CARD_TYPE_MAP[currentCard.card.card_type]?.label}
          </Tag>
          {currentCard.last_review && (
            <Text type="secondary" style={{ fontSize: 12 }}>
              上次复习: {currentCard.last_review.review_date}
            </Text>
          )}
        </Space>

        {flipped ? (
          <div>
            <Title level={5}>💡 摘要</Title>
            <Paragraph style={{ fontSize: 16 }}>{currentCard.card.summary || '无摘要'}</Paragraph>
            <Text type="secondary" style={{ fontSize: 12 }}>点击卡片翻回正面</Text>
          </div>
        ) : (
          <div>
            <Paragraph style={{ fontSize: 16, lineHeight: 1.8 }}>{currentCard.card.content}</Paragraph>
            <Text type="secondary" style={{ fontSize: 12 }}>点击卡片查看摘要</Text>
          </div>
        )}
      </AntCard>

      <Row gutter={12} style={{ marginTop: 24 }}>
        {scoreButtons.map(btn => (
          <Col span={6} key={btn.score}>
            <Button
              block
              size="large"
              loading={submitting}
              onClick={() => handleScore(btn.score)}
              style={{
                height: 64,
                backgroundColor: btn.bg,
                borderColor: btn.color,
                color: btn.color,
                fontWeight: 600,
              }}
            >
              <div><div style={{ fontSize: 20, marginBottom: 4 }}>{btn.icon}</div><div style={{ fontSize: 13 }}>{btn.label}</div></div>
            </Button>
          </Col>
        ))}
      </Row>
    </div>
  );
};

export default Review;
