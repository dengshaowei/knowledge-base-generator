import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  Card, 
  Title, 
  Progress, 
  Button, 
  Alert, 
  Space, 
  Typography,
  Result,
  Spin
} from 'antd';
import { 
  CheckCircleOutlined, 
  CloseCircleOutlined,
  HomeOutlined,
  FolderOutlined,
  ReloadOutlined
} from '@ant-design/icons';
import { tasksAPI } from '../utils/api';

const { Text, Title: AntTitle } = Typography;

const ProgressPage = () => {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState('pending');
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState('');
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);

  // Poll for status updates
  const fetchStatus = useCallback(async () => {
    if (!taskId) return;
    
    try {
      const data = await tasksAPI.getTaskProgress(taskId);
      setStatus(data.status);
      setProgress(data.progress || 0);
      setCurrentStep(data.current_step || '');
      
      if (data.error) {
        setError(data.error);
      }
      
      if (data.result) {
        setResult(data.result);
      }
      
      setLoading(false);
      
    } catch (err) {
      console.error('Failed to fetch status:', err);
      setError(err.message);
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    if (!taskId) return;
    
    fetchStatus();
    
    // Poll every 2 seconds while processing
    const interval = setInterval(() => {
      if (status === 'pending' || status === 'processing') {
        fetchStatus();
      }
    }, 2000);
    
    return () => clearInterval(interval);
  }, [taskId, status, fetchStatus]);

  const getStatusIcon = () => {
    switch (status) {
      case 'completed':
      case 'SUCCESS':
        return <CheckCircleOutlined style={{ fontSize: 64, color: '#52c41a' }} />;
      case 'failed':
      case 'FAILURE':
        return <CloseCircleOutlined style={{ fontSize: 64, color: '#ff4d4f' }} />;
      default:
        return <Spin size="large" />;
    }
  };

  const getStatusTitle = () => {
    switch (status) {
      case 'completed':
      case 'SUCCESS':
        return '处理完成！';
      case 'failed':
      case 'FAILURE':
        return '处理失败';
      case 'pending':
        return '等待处理...';
      case 'processing':
      case 'PROCESSING':
        return '处理中...';
      default:
        return '加载中...';
    }
  };

  if (loading) {
    return (
      <Card className="progress-container">
        <Space direction="vertical" style={{ width: '100%', textAlign: 'center' }}>
          <Spin size="large" />
          <Text>正在获取任务状态...</Text>
        </Space>
      </Card>
    );
  }

  return (
    <div className="progress-container">
      <AntTitle level={3}>📊 任务进度</AntTitle>
      
      <Card>
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          {/* Status Icon and Title */}
          <div style={{ textAlign: 'center', padding: '20px 0' }}>
            {getStatusIcon()}
            <AntTitle level={4} style={{ marginTop: 16, marginBottom: 0 }}>
              {getStatusTitle()}
            </AntTitle>
          </div>
          
          {/* Progress Bar */}
          {(status === 'pending' || status === 'processing' || status === 'PROCESSING') && (
            <div style={{ padding: '0 40px' }}>
              <Progress 
                percent={progress} 
                status="active"
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068',
                }}
              />
              <Text type="secondary" style={{ display: 'block', textAlign: 'center' }}>
                {currentStep}
              </Text>
            </div>
          )}
          
          {/* Error Message */}
          {error && (
            <Alert
              message="错误"
              description={error}
              type="error"
              showIcon
            />
          )}
          
          {/* Result */}
          {result && (
            <Card title="📁 生成结果" size="small">
              <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                <Text>
                  <strong>知识库名称：</strong> {result.result?.knowledge_base_name || '-'}
                </Text>
                <Text>
                  <strong>文档总数：</strong> {result.result?.total_documents || 0}
                </Text>
                <Text>
                  <strong>分类：</strong> {result.result?.categories?.join(', ') || '-'}
                </Text>
                <Text>
                  <strong>输出路径：</strong> {result.result?.output_path || '-'}
                </Text>
              </Space>
            </Card>
          )}
          
          {/* Actions */}
          <Space style={{ justifyContent: 'center', width: '100%' }}>
            {status === 'completed' || status === 'SUCCESS' ? (
              <>
                <Button 
                  type="primary" 
                  size="large"
                  icon={<FolderOutlined />}
                  onClick={() => navigate('/library')}
                >
                  查看知识库
                </Button>
                <Button 
                  size="large"
                  icon={<HomeOutlined />}
                  onClick={() => navigate('/upload')}
                >
                  返回上传
                </Button>
              </>
            ) : status === 'failed' || status === 'FAILURE' ? (
              <>
                <Button 
                  size="large"
                  icon={<ReloadOutlined />}
                  onClick={() => navigate('/upload')}
                >
                  重新上传
                </Button>
                <Button 
                  onClick={fetchStatus}
                  icon={<ReloadOutlined />}
                >
                  刷新状态
                </Button>
              </>
            ) : (
              <Button 
                onClick={fetchStatus}
                icon={<ReloadOutlined />}
              >
                刷新状态
              </Button>
            )}
          </Space>
        </Space>
      </Card>
    </div>
  );
};

export default ProgressPage;
