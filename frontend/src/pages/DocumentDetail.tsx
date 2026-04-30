import React, { useEffect, useState } from 'react';
import { Typography, Card as AntCard, Tag, Button, Spin, Empty, Descriptions } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import { getDocument, getDocumentCards } from '../api';
import type { Document as DocType, Card } from '../types';
import { CARD_TYPE_MAP, STATUS_MAP } from '../utils/constants';

const { Title, Paragraph, Text } = Typography;

const DocumentDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [doc, setDoc] = useState<DocType | null>(null);
  const [cards, setCards] = useState<Card[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    const load = async () => {
      try {
        const [docRes, cardsRes] = await Promise.all([getDocument(id), getDocumentCards(id)]);
        setDoc(docRes);
        setCards(cardsRes.items);
      } catch { /* handled */ }
      finally { setLoading(false); }
    };
    load();
  }, [id]);

  if (loading) return <div style={{ textAlign: 'center', padding: 100 }}><Spin size="large" /></div>;
  if (!doc) return <Empty description="文档不存在" />;

  return (
    <div>
      <Button type="link" icon={<ArrowLeftOutlined />} onClick={() => navigate('/documents')} style={{ paddingLeft: 0, marginBottom: 16 }}>返回列表</Button>
      <AntCard>
        <Descriptions title={doc.title} extra={<Tag color={STATUS_MAP[doc.status]?.color}>{STATUS_MAP[doc.status]?.label}</Tag>}>
          <Descriptions.Item label="作者">{doc.author || '-'}</Descriptions.Item>
          <Descriptions.Item label="来源">{doc.source_url ? <a href={doc.source_url} target="_blank" rel="noreferrer">{doc.source_url}</a> : '-'}</Descriptions.Item>
          <Descriptions.Item label="创建时间">{new Date(doc.created_at).toLocaleString('zh-CN')}</Descriptions.Item>
          <Descriptions.Item label="内容" span={3}>
            <Paragraph ellipsis={{ rows: 5, expandable: true }}>{doc.content}</Paragraph>
          </Descriptions.Item>
        </Descriptions>
      </AntCard>
      <Title level={5} style={{ marginTop: 24 }}>知识卡片 ({cards.length})</Title>
      {cards.length === 0 ? (
        <Empty description={doc.status === 'pending' ? '文档正在处理中，请稍后刷新...' : '暂无卡片'} />
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))', gap: 16 }}>
          {cards.map(card => (
            <AntCard key={card.id} size="small" title={<Tag color={CARD_TYPE_MAP[card.card_type]?.color}>{CARD_TYPE_MAP[card.card_type]?.label}</Tag>}>
              <Paragraph ellipsis={{ rows: 2 }}>{card.content}</Paragraph>
              {card.summary && <Text type="secondary" style={{ fontSize: 12 }}>💡 {card.summary}</Text>}
            </AntCard>
          ))}
        </div>
      )}
    </div>
  );
};

export default DocumentDetail;
