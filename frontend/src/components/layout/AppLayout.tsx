import React, { useState } from 'react';
import { Layout, Menu, Typography, Avatar, theme, Button } from 'antd';
import {
  DashboardOutlined, FileTextOutlined, ApartmentOutlined,
  ScheduleOutlined, RobotOutlined, SettingOutlined,
  MenuFoldOutlined, MenuUnfoldOutlined, BulbOutlined,
} from '@ant-design/icons';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

const menuItems = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: '/documents', icon: <FileTextOutlined />, label: '文档管理' },
  { key: '/links', icon: <ApartmentOutlined />, label: '知识图谱' },
  { key: '/review', icon: <ScheduleOutlined />, label: '间隔重复' },
  { key: '/chat', icon: <RobotOutlined />, label: 'AI 问答' },
  { key: '/settings', icon: <SettingOutlined />, label: '设置' },
];

const AppLayout: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { token: { colorBgContainer, borderRadiusLG } } = theme.useToken();

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed} theme="light" width={220}>
        <div style={{ height: 64, display: 'flex', alignItems: 'center', justifyContent: 'center', borderBottom: '1px solid #f0f0f0' }}>
          <BulbOutlined style={{ fontSize: 24, color: '#1677ff', marginRight: 8 }} />
          {!collapsed && <Title level={5} style={{ margin: 0 }}>Ruminate</Title>}
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ borderRight: 0 }}
        />
      </Sider>
      <Layout>
        <Header style={{ padding: '0 24px', background: colorBgContainer, display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #f0f0f0' }}>
          <Button type="text" icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />} onClick={() => setCollapsed(!collapsed)} />
          <Typography.Text type="secondary">个人知识反刍引擎</Typography.Text>
          <Avatar style={{ backgroundColor: '#1677ff' }} icon={<BulbOutlined />} />
        </Header>
        <Content style={{ margin: 24, padding: 24, background: colorBgContainer, borderRadius: borderRadiusLG, minHeight: 280, overflow: 'auto' }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AppLayout;
