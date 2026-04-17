import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Layout, Menu } from 'antd';
import { UploadOutlined, FolderOutlined, HistoryOutlined } from '@ant-design/icons';

const { Header } = Layout;

const HeaderComponent = () => {
  const location = useLocation();
  
  const menuItems = [
    {
      key: '/upload',
      icon: <UploadOutlined />,
      label: <Link to="/upload">上传文件</Link>,
    },
    {
      key: '/library',
      icon: <FolderOutlined />,
      label: <Link to="/library">知识库</Link>,
    },
    {
      key: '/progress',
      icon: <HistoryOutlined />,
      label: <Link to="/progress">任务进度</Link>,
    },
  ];

  const getSelectedKey = () => {
    const path = location.pathname;
    if (path.startsWith('/progress')) return '/progress';
    if (path.startsWith('/library')) return '/library';
    return '/upload';
  };

  return (
    <Header className="app-header">
      <div className="logo">📚 知识库生成器</div>
      <Menu 
        theme="dark" 
        mode="horizontal" 
        selectedKeys={[getSelectedKey()]}
        items={menuItems}
        className="header-menu"
      />
    </Header>
  );
};

export default HeaderComponent;
