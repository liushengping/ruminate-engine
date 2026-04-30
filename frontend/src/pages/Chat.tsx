import React, { useEffect, useState, useRef } from 'react';
import { Typography, Input, Button, List, Empty, Spin, Avatar } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined } from '@ant-design/icons';
import type { ChatMessage } from '../types';

const { Title, Text } = Typography;
const { TextArea } = Input;

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const Chat: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg, timestamp: new Date().toISOString() }]);
    setLoading(true);

    try {
      // Use streaming endpoint
      const response = await fetch(`${API_BASE}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg, top_k: 10 }),
      });

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let assistantContent = '';

      if (reader) {
        let buffer = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          // Parse SSE events
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6);
              try {
                const parsed = JSON.parse(data);
                if (parsed.text) {
                  assistantContent += parsed.text;
                  setMessages(prev => {
                    const newMsgs = [...prev];
                    const lastMsg = newMsgs[newMsgs.length - 1];
                    if (lastMsg?.role === 'assistant') {
                      newMsgs[newMsgs.length - 1] = { ...lastMsg, content: assistantContent };
                    } else {
                      newMsgs.push({ role: 'assistant', content: assistantContent, timestamp: new Date().toISOString() });
                    }
                    return newMsgs;
                  });
                }
              } catch { /* not JSON */ }
            } else if (line.startsWith('event: sources')) {
              // Next data line will be sources
            } else if (line.startsWith('event: done')) {
              break;
            }
          }
        }
      }
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', content: '抱歉，请求出错，请重试。', timestamp: new Date().toISOString() }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 200px)' }}>
      <Title level={4} style={{ marginBottom: 16 }}>🤖 AI 问答</Title>

      <div style={{ flex: 1, overflow: 'auto', padding: '0 0 16px 0', border: '1px solid #f0f0f0', borderRadius: 8, background: '#fafafa' }}>
        {messages.length === 0 ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
            <Empty description="向你的知识库提问吧" />
          </div>
        ) : (
          <List
            dataSource={messages}
            renderItem={(msg) => (
              <List.Item style={{ border: 'none', padding: '12px 16px' }}>
                <div style={{ display: 'flex', gap: 12, width: '100%', maxWidth: 800 }}>
                  <Avatar icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />} style={{ backgroundColor: msg.role === 'user' ? '#1677ff' : '#52c41a' }} />
                  <div style={{ flex: 1 }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>{msg.role === 'user' ? '你' : 'AI 助手'}</Text>
                    <div style={{ marginTop: 4, whiteSpace: 'pre-wrap', lineHeight: 1.8 }}>{msg.content}{loading && msg === messages[messages.length - 1] && msg.role === 'assistant' && <Spin size="small" />}</div>
                  </div>
                </div>
              </List.Item>
            )}
          />
        )}
        <div ref={messagesEndRef} />
      </div>

      <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
        <TextArea
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="输入你的问题..."
          autoSize={{ minRows: 1, maxRows: 4 }}
          onPressEnter={e => { if (!e.shiftKey) { e.preventDefault(); handleSend(); } }}
          style={{ flex: 1 }}
        />
        <Button type="primary" icon={<SendOutlined />} onClick={handleSend} loading={loading} style={{ height: 'auto' }}>
          发送
        </Button>
      </div>
    </div>
  );
};

export default Chat;
