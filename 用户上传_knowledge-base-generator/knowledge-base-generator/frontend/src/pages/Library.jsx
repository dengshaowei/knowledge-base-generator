import React, { useEffect, useState, useCallback } from 'react';
import { 
  Card, 
  Title, 
  Row, 
  Col, 
  Typography, 
  Button, 
  Empty,
  Modal,
  Input,
  List,
  Tag,
  Space,
  Popconfirm,
  message,
  Drawer,
  Descriptions,
  Tabs
} from 'antd';
import { 
  FolderOutlined, 
  DeleteOutlined, 
  SearchOutlined,
  DownloadOutlined,
  FileTextOutlined,
  AppstoreOutlined,
  BarsOutlined
} from '@ant-design/icons';
import ReactMarkdown from 'react-markdown';
import { libraryAPI } from '../utils/api';
import { useLibraryStore } from '../store';

const { Title: AntTitle, Text } = Typography;
const { Search } = Input;

const LibraryPage = () => {
  const {
    knowledgeBases,
    currentKB,
    documents,
    categories,
    setKnowledgeBases,
    setCurrentKB,
    setDocuments,
    setCategories,
    reset,
  } = useLibraryStore();

  const [loading, setLoading] = useState(true);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [docContent, setDocContent] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [drawerVisible, setDrawerVisible] = useState(false);
  const [viewMode, setViewMode] = useState('cards'); // 'cards' or 'list'

  // Fetch knowledge bases
  const fetchKnowledgeBases = useCallback(async () => {
    try {
      setLoading(true);
      const data = await libraryAPI.listKnowledgeBases();
      setKnowledgeBases(data.knowledge_bases || []);
    } catch (err) {
      console.error('Failed to fetch knowledge bases:', err);
      message.error('获取知识库列表失败');
    } finally {
      setLoading(false);
    }
  }, [setKnowledgeBases]);

  useEffect(() => {
    fetchKnowledgeBases();
    return () => reset();
  }, [fetchKnowledgeBases, reset]);

  // Fetch KB details
  const fetchKBDetails = useCallback(async (kbId) => {
    try {
      const [kbDetails, cats] = await Promise.all([
        libraryAPI.getKnowledgeBase(kbId),
        libraryAPI.getCategories(kbId),
      ]);
      setCurrentKB(kbDetails);
      setDocuments(kbDetails.documents || []);
      setCategories(cats.categories || []);
      setDrawerVisible(true);
    } catch (err) {
      console.error('Failed to fetch KB details:', err);
      message.error('获取知识库详情失败');
    }
  }, [setCurrentKB, setDocuments, setCategories]);

  // Fetch document content
  const fetchDocument = useCallback(async (kbId, docId) => {
    try {
      const doc = await libraryAPI.getDocument(kbId, docId);
      setSelectedDoc(doc);
      setDocContent(doc.content || '');
    } catch (err) {
      console.error('Failed to fetch document:', err);
      message.error('获取文档内容失败');
    }
  }, []);

  // Delete knowledge base
  const handleDelete = useCallback(async (kbId) => {
    try {
      await libraryAPI.deleteKnowledgeBase(kbId);
      message.success('删除成功');
      fetchKnowledgeBases();
    } catch (err) {
      console.error('Failed to delete:', err);
      message.error('删除失败');
    }
  }, [fetchKnowledgeBases]);

  // Download knowledge base
  const handleDownload = useCallback(async (kbId, kbName) => {
    try {
      const response = await libraryAPI.downloadKnowledgeBase(kbId);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${kbName}.zip`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      message.success('下载开始');
    } catch (err) {
      console.error('Failed to download:', err);
      message.error('下载失败');
    }
  }, []);

  // Search within knowledge base
  const handleSearch = useCallback(async (kbId, query) => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }
    try {
      const results = await libraryAPI.search(kbId, query);
      setSearchResults(results.results || []);
    } catch (err) {
      console.error('Search failed:', err);
    }
  }, []);

  // Get documents by category
  const getDocsByCategory = () => {
    const grouped = {};
    documents.forEach(doc => {
      const cat = doc.category || '其他';
      if (!grouped[cat]) {
        grouped[cat] = [];
      }
      grouped[cat].push(doc);
    });
    return grouped;
  };

  const groupedDocs = getDocsByCategory();

  return (
    <div className="library-container">
      <AntTitle level={3}>📚 知识库</AntTitle>
      
      {loading ? (
        <Card loading={loading} />
      ) : knowledgeBases.length === 0 ? (
        <Empty 
          description="暂无知识库" 
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        >
          <Button type="primary" onClick={() => window.location.href = '/upload'}>
            前往上传
          </Button>
        </Empty>
      ) : (
        <Row gutter={[16, 16]}>
          {knowledgeBases.map((kb) => (
            <Col xs={24} sm={12} lg={8} key={kb.id}>
              <Card
                className="kb-card"
                hoverable
                onClick={() => fetchKBDetails(kb.id)}
                actions={[
                  <DownloadOutlined 
                    key="download" 
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDownload(kb.id, kb.name);
                    }}
                  />,
                  <Popconfirm
                    key="delete"
                    title="确定要删除这个知识库吗？"
                    onConfirm={(e) => {
                      e.stopPropagation();
                      handleDelete(kb.id);
                    }}
                    onCancel={(e) => e.stopPropagation()}
                    okText="确定"
                    cancelText="取消"
                  >
                    <DeleteOutlined 
                      onClick={(e) => e.stopPropagation()}
                    />
                  </Popconfirm>,
                ]}
              >
                <Card.Meta
                  avatar={<FolderOutlined style={{ fontSize: 32, color: '#1890ff' }} />}
                  title={kb.name}
                  description={
                    <Space direction="vertical" size="small">
                      <Text type="secondary">
                        文档数：{kb.total_docs}
                      </Text>
                      <div>
                        {(kb.categories || []).slice(0, 3).map(cat => (
                          <Tag key={cat} size="small">{cat}</Tag>
                        ))}
                        {(kb.categories || []).length > 3 && (
                          <Tag size="small">+{kb.categories.length - 3}</Tag>
                        )}
                      </div>
                    </Space>
                  }
                />
              </Card>
            </Col>
          ))}
        </Row>
      )}

      {/* Knowledge Base Details Drawer */}
      <Drawer
        title={currentKB?.name || '知识库详情'}
        placement="right"
        width={720}
        onClose={() => {
          setDrawerVisible(false);
          setSelectedDoc(null);
          setSearchQuery('');
          setSearchResults([]);
        }}
        open={drawerVisible}
      >
        {selectedDoc ? (
          // Document View
          <Card 
            title={
              <Space>
                <FileTextOutlined />
                <span>{selectedDoc.title}</span>
                <Tag>{selectedDoc.category}</Tag>
              </Space>
            }
            extra={
              <Button onClick={() => setSelectedDoc(null)}>
                返回列表
              </Button>
            }
          >
            <div style={{ maxHeight: '70vh', overflow: 'auto' }}>
              <ReactMarkdown>{docContent}</ReactMarkdown>
            </div>
          </Card>
        ) : (
          // KB Details View
          <Tabs
            defaultActiveKey="docs"
            items={[
              {
                key: 'docs',
                label: (
                  <span>
                    <FileTextOutlined />
                    文档列表
                  </span>
                ),
                children: (
                  <Space direction="vertical" style={{ width: '100%' }}>
                    <Search
                      placeholder="搜索文档..."
                      allowClear
                      onSearch={(value) => handleSearch(currentKB?.id, value)}
                      onChange={(e) => {
                        setSearchQuery(e.target.value);
                        if (!e.target.value) {
                          setSearchResults([]);
                        }
                      }}
                    />
                    
                    {searchQuery && searchResults.length > 0 ? (
                      // Search Results
                      <List
                        header={<Text strong>搜索结果 ({searchResults.length})</Text>}
                        dataSource={searchResults}
                        renderItem={(item) => (
                          <List.Item
                            onClick={() => fetchDocument(currentKB?.id, item.id)}
                            style={{ cursor: 'pointer' }}
                          >
                            <List.Item.Meta
                              title={item.title}
                              description={<Tag>{item.category}</Tag>}
                            />
                          </List.Item>
                        )}
                      />
                    ) : searchQuery ? (
                      <Empty description="未找到匹配的文档" />
                    ) : (
                      // Category View
                      <Space direction="vertical" style={{ width: '100%' }}>
                        <Space style={{ marginBottom: 16 }}>
                          <Button 
                            icon={<AppstoreOutlined />} 
                            type={viewMode === 'cards' ? 'primary' : 'default'}
                            onClick={() => setViewMode('cards')}
                          />
                          <Button 
                            icon={<BarsOutlined />} 
                            type={viewMode === 'list' ? 'primary' : 'default'}
                            onClick={() => setViewMode('list')}
                          />
                        </Space>
                        
                        {Object.entries(groupedDocs).map(([category, docs]) => (
                          <Card 
                            key={category} 
                            size="small" 
                            title={
                              <Space>
                                <Tag color="blue">{category}</Tag>
                                <Text type="secondary">({docs.length})</Text>
                              </Space>
                            }
                            style={{ marginBottom: 16 }}
                          >
                            {viewMode === 'cards' ? (
                              <Row gutter={[8, 8]}>
                                {docs.map(doc => (
                                  <Col span={12} key={doc.id}>
                                    <Card
                                      size="small"
                                      onClick={() => fetchDocument(currentKB?.id, doc.id)}
                                      style={{ cursor: 'pointer' }}
                                    >
                                      <Text ellipsis={{ tooltip: doc.title }}>
                                        {doc.title}
                                      </Text>
                                    </Card>
                                  </Col>
                                ))}
                              </Row>
                            ) : (
                              <List
                                dataSource={docs}
                                renderItem={(doc) => (
                                  <List.Item
                                    onClick={() => fetchDocument(currentKB?.id, doc.id)}
                                    style={{ cursor: 'pointer' }}
                                  >
                                    <List.Item.Meta
                                      title={doc.title}
                                      description={doc.tags?.slice(0, 3).join(', ')}
                                    />
                                  </List.Item>
                                )}
                              />
                            )}
                          </Card>
                        ))}
                      </Space>
                    )}
                  </Space>
                ),
              },
              {
                key: 'info',
                label: (
                  <span>
                    <AppstoreOutlined />
                    信息
                  </span>
                ),
                children: (
                  <Descriptions column={1} bordered>
                    <Descriptions.Item label="名称">
                      {currentKB?.name}
                    </Descriptions.Item>
                    <Descriptions.Item label="文档数">
                      {currentKB?.total_docs}
                    </Descriptions.Item>
                    <Descriptions.Item label="分类">
                      {(currentKB?.categories || []).map(cat => (
                        <Tag key={cat} color="blue">{cat}</Tag>
                      ))}
                    </Descriptions.Item>
                    <Descriptions.Item label="创建时间">
                      {currentKB?.created_at}
                    </Descriptions.Item>
                    <Descriptions.Item label="路径">
                      {currentKB?.base_path}
                    </Descriptions.Item>
                  </Descriptions>
                ),
              },
            ]}
          />
        )}
      </Drawer>
    </div>
  );
};

export default LibraryPage;
