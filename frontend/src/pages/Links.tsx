import React, { useEffect, useState } from 'react';
import { Tabs, Table, Tag, Button, Space, Typography, message, Popconfirm } from 'antd';
import { CheckOutlined, CloseOutlined } from '@ant-design/icons';
import { getPendingLinks, getAllLinks, reviewLink, batchReviewLinks } from '../api';
import type { Link } from '../types';
import { RELATION_TYPE_MAP } from '../utils/constants';

const { Title, Paragraph } = Typography;

const Links: React.FC = () => {
  const [pendingLinks, setPendingLinks] = useState<Link[]>([]);
  const [allLinks, setAllLinks] = useState<Link[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedRowKeys, setSelectedRowKeys] = useState<string[]>([]);

  const loadPending = async () => {
    setLoading(true);
    try {
      const res = await getPendingLinks(1, 50);
      setPendingLinks(res.items);
    } catch { message.error('加载失败'); }
    finally { setLoading(false); }
  };

  const loadAll = async () => {
    setLoading(true);
    try {
      const res = await getAllLinks(1, 50);
      setAllLinks(res.items);
    } catch { message.error('加载失败'); }
    finally { setLoading(false); }
  };

  useEffect(() => { loadPending(); loadAll(); }, []);

  const handleReview = async (id: string, approved: boolean) => {
    try {
      await reviewLink(id, approved);
      message.success(approved ? '已批准' : '已拒绝');
      loadPending();
      loadAll();
    } catch { message.error('操作失败'); }
  };

  const handleBatchReview = async (approved: boolean) => {
    try {
      await batchReviewLinks(selectedRowKeys, approved);
      message.success(`已批量${approved ? '批准' : '拒绝'} ${selectedRowKeys.length} 条`);
      setSelectedRowKeys([]);
      loadPending();
      loadAll();
    } catch { message.error('批量操作失败'); }
  };

  const renderCard = (content: string | undefined) => (
    <Paragraph ellipsis={{ rows: 2 }} style={{ margin: 0, maxWidth: 300, fontSize: 13 }}>
      {content || '-'}
    </Paragraph>
  );

  const columns = [
    { title: '源卡片', key: 'source', render: (_: any, r: Link) => renderCard(r.source_card_content) },
    { title: '关系', dataIndex: 'relation_type', key: 'relation', width: 80, render: (t: string) => { const m = RELATION_TYPE_MAP[t]; return m ? <Tag color={m.color}>{m.label}</Tag> : t; } },
    { title: '目标卡片', key: 'target', render: (_: any, r: Link) => renderCard(r.target_card_content) },
    { title: '相似度', dataIndex: 'similarity_score', key: 'score', width: 80, render: (s: number | null) => s !== null ? s.toFixed(3) : '-' },
    { title: '理由', dataIndex: 'reasoning', key: 'reasoning', ellipsis: true, render: (r: string | null) => r || '-' },
    {
      title: '操作', key: 'action', width: 140,
      render: (_: any, record: Link) => (
        <Space>
          <Popconfirm title="确认批准？" onConfirm={() => handleReview(record.id, true)}>
            <Button type="link" size="small" icon={<CheckOutlined />} style={{ color: '#52c41a' }}>批准</Button>
          </Popconfirm>
          <Popconfirm title="确认拒绝？" onConfirm={() => handleReview(record.id, false)}>
            <Button type="link" size="small" icon={<CloseOutlined />} danger>拒绝</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const tabItems = [
    {
      key: 'pending',
      label: `待审核 (${pendingLinks.length})`,
      children: (
        <>
          {selectedRowKeys.length > 0 && (
            <Space style={{ marginBottom: 16 }}>
              <Button type="primary" icon={<CheckOutlined />} onClick={() => handleBatchReview(true)}>批量批准 ({selectedRowKeys.length})</Button>
              <Button danger icon={<CloseOutlined />} onClick={() => handleBatchReview(false)}>批量拒绝 ({selectedRowKeys.length})</Button>
            </Space>
          )}
          <Table
            rowKey="id" columns={columns} dataSource={pendingLinks} loading={loading}
            rowSelection={{ selectedRowKeys, onChange: (keys) => setSelectedRowKeys(keys as string[]) }}
            pagination={false} size="small"
          />
        </>
      ),
    },
    {
      key: 'all',
      label: '全部链接',
      children: (
        <Table rowKey="id" columns={columns} dataSource={allLinks} loading={loading} pagination={{ pageSize: 20 }} size="small" />
      ),
    },
  ];

  return (
    <div>
      <Title level={4}>🔗 知识图谱</Title>
      <Tabs items={tabItems} style={{ marginTop: 16 }} />
    </div>
  );
};

export default Links;
