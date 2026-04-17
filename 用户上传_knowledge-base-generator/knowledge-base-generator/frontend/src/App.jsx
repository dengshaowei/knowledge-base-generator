import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from 'antd';
import Header from './components/Header';
import Upload from './pages/Upload';
import Progress from './pages/Progress';
import Library from './pages/Library';

const { Content, Footer } = Layout;

function App() {
  return (
    <Layout className="app-layout">
      <Header />
      <Content className="app-content">
        <div className="content-wrapper">
          <Routes>
            <Route path="/" element={<Navigate to="/upload" replace />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/progress/:taskId" element={<Progress />} />
            <Route path="/library" element={<Library />} />
          </Routes>
        </div>
      </Content>
      <Footer className="app-footer">
        Knowledge Base Generator ©{new Date().getFullYear()}
      </Footer>
    </Layout>
  );
}

export default App;
