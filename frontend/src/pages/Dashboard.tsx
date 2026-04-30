import React, { useEffect, useState } from 'react';
import { Row, Col, Card, Statistic, Typography, Spin, Tag } from 'antd';
import { FileTextOutlined, IdcardOutlined, ScheduleOutlined, CheckCircleOutlined } from '@ant-design/icons';
import { getReviewStats, getDocuments, getCards } from '../api';
import type { ReviewStats } from '../types';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<ReviewStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [reviewStats, docs, cards] = await Promise.all([
          getReviewStats(),
          getDocuments(1, 1),
          getCards(1, 1),
        ]);
        setStats({
          ...reviewStats,
          total_documents: docs.total,
          total_cards: cards.total,
        } as any);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div style={{ textAlign: 'center', padding: 100 }}><Spin size="large" /></div>;

  const safeStats = stats || { total_cards: 0, reviewed_cards: 0, due_today: 0, total_reviews: 0, total_documents: 0 };

  return (
    <div>
      <Typography.Title level={4}>📊 数据概览</Typography.Title>
      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card hoverable>
            <Statistic title="总文档数" value={(safeStats as any).total_documents || 0} prefix={<FileTextOutlined />} valueStyle={{ color: '#1677ff' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card hoverable>
            <Statistic title="知识卡片" value={safeStats.total_cards || 0} prefix={<IdcardOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card hoverable>
            <Statistic title="今日待复习" value={safeStats.due_today || 0} prefix={<ScheduleOutlined />} valueStyle={{ color: safeStats.due_today ? '#faad14' : '#1677ff' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card hoverable>
            <Statistic title="总复习次数" value={safeStats.total_reviews || 0} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#722ed1' }} />
          </Card>
        </Col>
      </Row>
      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        <Col span={24}>
          <Card title="🚀 快速开始">
            <Typography.Paragraph>
              <Tag color="blue">Step 1</Tag> 在「文档管理」中添加你的第一篇文档
            </Typography.Paragraph>
            <Typography.Paragraph>
              <Tag color="green">Step 2</Tag> 系统自动拆解为知识卡片并建立关联
            </Typography.Paragraph>
            <Typography.Paragraph>
              <Tag color="orange">Step 3</Tag> 在「间隔重复」中复习知识卡片
            </Typography.Paragraph>
            <Typography.Paragraph>
              <Tag color="purple">Step 4</Tag> 在「AI 问答」中向知识库提问
            </Typography.Paragraph>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;
