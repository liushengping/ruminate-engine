import React from 'react';
import { Typography, Card, Descriptions, Tag, Button, message, Divider } from 'antd';
import { ReloadOutlined, ApiOutlined, DatabaseOutlined } from '@ant-design/icons';
import { healthCheck } from '../api';

const { Title, Paragraph, Text } = Typography;

const Settings: React.FC = () => {
  const handleHealthCheck = async () => {
    try {
      const res = await healthCheck();
      message.success(`服务正常: ${res.name} v${res.version}`);
    } catch {
      message.error('服务连接失败');
    }
  };

  return (
    <div>
      <Title level={4}>⚙️ 设置</Title>

      <Card title={<><ApiOutlined /> 服务状态</>} style={{ marginTop: 16 }}>
        <Descriptions column={1}>
          <Descriptions.Item label="API 地址">
            <Text code>{import.meta.env.VITE_API_URL || 'http://localhost:8000'}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="LLM 提供商">
            <Tag color="blue">OpenAI / Ollama</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="数据库">
            <Tag color="green">PostgreSQL + pgvector</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="消息队列">
            <Tag color="orange">Redis + Celery</Tag>
          </Descriptions.Item>
        </Descriptions>
        <Button type="primary" icon={<ReloadOutlined />} onClick={handleHealthCheck} style={{ marginTop: 16 }}>
          测试连接
        </Button>
      </Card>

      <Card title={<><DatabaseOutlined /> FSRS 算法参数</>} style={{ marginTop: 16 }}>
        <Descriptions column={2} size="small">
          <Descriptions.Item label="目标保留率">90%</Descriptions.Item>
          <Descriptions.Item label="最大间隔">36500 天</Descriptions.Item>
          <Descriptions.Item label="评分范围">1-4 (Again/Hard/Good/Easy)</Descriptions.Item>
          <Descriptions.Item label="状态">New / Learning / Review / Relearning</Descriptions.Item>
        </Descriptions>
        <Divider />
        <Paragraph type="secondary">
          FSRS (Free Spaced Repetition Scheduler) 是一种基于记忆模型的间隔重复算法，
          相比传统 SM-2 算法能更精确地预测记忆衰减，自动调整复习间隔。
        </Paragraph>
      </Card>

      <Card title="关于" style={{ marginTop: 16 }}>
        <Descriptions column={1} size="small">
          <Descriptions.Item label="项目名称">Ruminate-Engine</Descriptions.Item>
          <Descriptions.Item label="版本">0.1.0 MVP</Descriptions.Item>
          <Descriptions.Item label="描述">个人知识反刍引擎 — 将信息转化为持久知识</Descriptions.Item>
        </Descriptions>
      </Card>
    </div>
  );
};

export default Settings;
