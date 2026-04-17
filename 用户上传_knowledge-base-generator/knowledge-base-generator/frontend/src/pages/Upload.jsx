import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Upload, 
  Button, 
  Progress, 
  Alert, 
  Input, 
  Card, 
  Typography,
  Space,
  message 
} from 'antd';
import { 
  InboxOutlined, 
  FileTextOutlined, 
  FolderOutlined,
  CheckCircleOutlined
} from '@ant-design/icons';
import { uploadAPI } from '../utils/api';
import { useUploadStore } from '../store';

const { Title, Text } = Typography;
const { Dragger } = Upload;

const CHUNK_SIZE = 10 * 1024 * 1024; // 10MB chunks

const UploadPage = () => {
  const navigate = useNavigate();
  const {
    sessionId,
    filename,
    fileSize,
    totalChunks,
    uploadedChunks,
    isUploading,
    isProcessing,
    progress,
    currentStep,
    error,
    setSession,
    updateProgress,
    setUploading,
    setProcessing,
    setTaskId,
    setCurrentStep,
    setError,
    reset,
  } = useUploadStore();

  const [kbName, setKbName] = useState('');
  const [uploadComplete, setUploadComplete] = useState(false);

  // Split file into chunks
  const splitIntoChunks = useCallback((file) => {
    const chunks = [];
    let start = 0;
    while (start < file.size) {
      const end = Math.min(start + CHUNK_SIZE, file.size);
      chunks.push(file.slice(start, end));
      start = end;
    }
    return chunks;
  }, []);

  // Upload file with chunked upload
  const uploadFile = useCallback(async (file) => {
    try {
      reset();
      setError(null);
      
      const chunks = splitIntoChunks(file);
      const total = chunks.length;
      
      setSession(
        null, // sessionId will be set after init
        file.name,
        file.size,
        total
      );
      
      // Initialize upload session
      setCurrentStep('初始化上传...');
      const initResult = await uploadAPI.initUpload(file.name, file.size, total);
      setSession(
        initResult.session_id,
        file.name,
        file.size,
        total
      );
      
      setUploading(true);
      setCurrentStep('上传中...');
      
      // Upload chunks
      for (let i = 0; i < total; i++) {
        await uploadAPI.uploadChunk(initResult.session_id, i, chunks[i]);
        updateProgress(i + 1);
      }
      
      setCurrentStep('组装文件...');
      const completeResult = await uploadAPI.completeUpload(initResult.session_id);
      setUploadComplete(true);
      
      message.success('文件上传完成！');
      return completeResult;
      
    } catch (err) {
      console.error('Upload error:', err);
      setError(err.message || '上传失败');
      return null;
    }
  }, [splitIntoChunks, reset, setError, setSession, setUploading, setCurrentStep, updateProgress]);

  // Handle file upload
  const handleUpload = useCallback(async (file) => {
    const result = await uploadFile(file);
    if (result) {
      setSession(result.session_id, result.filename, result.file_size, totalChunks);
    }
    return false; // Prevent default upload behavior
  }, [uploadFile, setSession, totalChunks]);

  // Start processing
  const handleStartProcessing = useCallback(async () => {
    if (!sessionId) {
      message.error('请先上传文件');
      return;
    }

    try {
      setProcessing(true);
      setCurrentStep('开始处理...');
      
      const result = await uploadAPI.startProcessing(sessionId, kbName || null);
      setTaskId(result.task_id);
      
      message.success('处理已开始，正在跳转...');
      navigate(`/progress/${result.task_id}`);
      
    } catch (err) {
      console.error('Processing error:', err);
      setError(err.message || '处理失败');
      setProcessing(false);
    }
  }, [sessionId, kbName, setProcessing, setCurrentStep, setTaskId, navigate, setError]);

  // Custom upload props
  const uploadProps = {
    name: 'file',
    multiple: false,
    showUploadList: false,
    accept: '.html,.htm,.md,.markdown,.txt,.zip,.tar,.gz,.tgz',
    beforeUpload: handleUpload,
    disabled: isUploading || isProcessing,
  };

  return (
    <div className="upload-container">
      <Title level={3}>📤 上传文件</Title>
      
      <Card style={{ marginBottom: 24 }}>
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <Text>支持上传文件夹（ZIP压缩包）或单个文件，支持格式：HTML、MD、TXT</Text>
          
          {!isUploading && !uploadComplete && (
            <Dragger {...uploadProps} className="upload-dragger">
              <p className="ant-upload-drag-icon">
                <InboxOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">
                支持单个大文件上传，最大 5GB
              </p>
            </Dragger>
          )}
          
          {(isUploading || uploadComplete) && (
            <div className="upload-progress">
              <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                <Card size="small">
                  <Space>
                    <FileTextOutlined />
                    <Text strong>{filename}</Text>
                    <Text type="secondary">
                      ({(fileSize / 1024 / 1024).toFixed(2)} MB)
                    </Text>
                    {uploadComplete && (
                      <CheckCircleOutlined style={{ color: '#52c41a' }} />
                    )}
                  </Space>
                </Card>
                
                <Progress 
                  percent={progress} 
                  status={uploadComplete ? 'success' : 'active'}
                  format={(percent) => `${percent}% (${uploadedChunks}/${totalChunks} chunks)`}
                />
                
                <Text type="secondary">{currentStep}</Text>
              </Space>
            </div>
          )}
          
          {error && (
            <Alert
              message="上传错误"
              description={error}
              type="error"
              showIcon
            />
          )}
          
          {uploadComplete && (
            <Card title="✨ 上传完成" size="small">
              <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                <Input
                  placeholder="输入知识库名称（可选）"
                  value={kbName}
                  onChange={(e) => setKbName(e.target.value)}
                  addonBefore="知识库名称"
                />
                
                <Space>
                  <Button 
                    type="primary" 
                    size="large"
                    onClick={handleStartProcessing}
                    loading={isProcessing}
                    icon={<FolderOutlined />}
                  >
                    开始生成知识库
                  </Button>
                  
                  <Button 
                    onClick={() => {
                      reset();
                      setUploadComplete(false);
                    }}
                  >
                    重新上传
                  </Button>
                </Space>
              </Space>
            </Card>
          )}
        </Space>
      </Card>
      
      <Card title="📋 上传说明" size="small">
        <Space direction="vertical">
          <Text>• 支持的文件格式：HTML、Markdown(.md)、纯文本(.txt)</Text>
          <Text>• 支持ZIP压缩包，系统会自动解压并处理其中的文档</Text>
          <Text>• 文件大小限制：最大 5GB</Text>
          <Text>• 使用分片上传技术，支持断点续传</Text>
          <Text>• 上传完成后，系统会自动进行文档解析和分类</Text>
        </Space>
      </Card>
    </div>
  );
};

export default UploadPage;
