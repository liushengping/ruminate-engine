import React, { useEffect, useState } from 'react';
import { Table, Button, Modal, Form, Input, Tag, Typography, message } from 'antd';
import { PlusOutlined, EyeOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { getDocuments, createDocument } from '../api';
import type { Document } from '../types';
import { STATUS_MAP } from '../utils/constants';

const { TextArea } = Input;
const { Title } = Typography;

const Documents: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form] = Form.useForm();
  const navigate = useNavigate();

  const loadDocuments = async (p = page) => {
    setLoading(true);
    try {
      const res = await getDocuments(p, 20);
      setDocuments(res.items);
      setTotal(res.total);
    } catch { message.error('加载失败'); }
    finally { setLoading(false); }
  };

  useEffect(() => { loadDocuments(); }, [page]);

  const handleCreate = async (values: any) => {
    setSubmitting(true);
    try {
      await createDocument(values);
      message.success('文档创建成功，正在后台处理...');
      setModalOpen(false);
      form.resetFields();
      loadDocuments(1);
    } catch { message.error('创建失败'); }
    finally { setSubmitting(false); }
  };

  const columns = [
    { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true },
    { title: '状态', dataIndex: 'status', key: 'status', width: 100, render: (s: string) => { const m = STATUS_MAP[s]; return m ? <Tag color={m.color}>{m.label}</Tag> : s; } },
    { title: '作者', dataIndex: 'author', key: 'author', width: 120, render: (a: string) => a || '-' },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 180, render: (t: string) => new Date(t).toLocaleString('zh-CN') },
    { title: '操作', key: 'action', width: 80, render: (_: any, record: Document) => (
      <Button type="link" icon={<EyeOutlined />} onClick={() => navigate(`/documents/${record.id}`)}>查看</Button>
    )},
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0 }}>📄 文档管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>新建文档</Button>
      </div>
      <Table rowKey="id" columns={columns} dataSource={documents} loading={loading} pagination={{ total, current: page, pageSize: 20, onChange: setPage }} />
      <Modal title="新建文档" open={modalOpen} onCancel={() => setModalOpen(false)} onOk={() => form.submit()} confirmLoading={submitting} okText="创建" cancelText="取消" width={640}>
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="title" label="标题" rules={[{ required: true, message: '请输入标题' }]}>
            <Input placeholder="文档标题" />
          </Form.Item>
          <Form.Item name="author" label="作者">
            <Input placeholder="作者（可选）" />
          </Form.Item>
          <Form.Item name="source_url" label="来源 URL">
            <Input placeholder="https://..." />
          </Form.Item>
          <Form.Item name="content" label="内容" rules={[{ required: true, message: '请输入内容' }]}>
            <TextArea rows={10} placeholder="粘贴文章内容..." showCount maxLength={50000} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Documents;
