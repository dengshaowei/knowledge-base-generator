# ===========================================
# 知识库生成器 (Knowledge Base Generator)
# ===================================

一个现代化的 Web 服务，用于上传文件夹/压缩包，自动解析文档并整理成结构化知识库。

## 功能特性

- 📤 **大文件上传**: 支持分片上传，最大 5GB，断点续传
- 📄 **多格式支持**: HTML、Markdown、TXT 自动解析
- 🗂️ **智能分类**: 按主题、日期、关键词自动分类
- 📚 **知识库输出**: Markdown 格式，支持搜索
- 📋 **飞书兼容**: 生成飞书文档结构

## 技术栈

- **前端**: React 18 + Ant Design 5
- **后端**: Python FastAPI
- **任务队列**: Celery + Redis
- **文件存储**: 本地存储
- **数据库**: SQLite

## 快速开始

### 使用 Docker 部署（推荐）

```bash
# 一键部署
chmod +x deploy.sh
./deploy.sh
```

部署完成后访问:
- 前端界面: http://localhost:5060
- API 文档: http://localhost:8000/docs

### 手动部署

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动 Redis（需要先安装）
redis-server

# 启动 Celery Worker
celery -A app.utils.tasks worker --loglevel=info &

# 启动 API 服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 开发模式
npm start

# 生产构建
npm run build
```

## 项目结构

```
knowledge-base-generator/
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── pages/              # 页面组件
│   │   │   ├── Upload.jsx      # 上传页面
│   │   │   ├── Progress.jsx    # 进度监控
│   │   │   └── Library.jsx     # 知识库浏览
│   │   ├── components/         # 公共组件
│   │   ├── store/              # 状态管理
│   │   ├── utils/              # 工具函数
│   │   └── styles/             # 样式文件
│   ├── nginx/                  # Nginx 配置
│   └── Dockerfile
├── backend/                     # FastAPI 后端
│   ├── app/
│   │   ├── api/                # API 路由
│   │   │   ├── upload.py       # 上传接口
│   │   │   ├── tasks.py        # 任务查询
│   │   │   └── library.py      # 知识库接口
│   │   ├── services/           # 业务逻辑
│   │   │   ├── parser.py       # 文件解析
│   │   │   ├── classifier.py   # 智能分类
│   │   │   └── generator.py    # 知识库生成
│   │   ├── models/             # 数据模型
│   │   ├── utils/              # 工具函数
│   │   └── main.py             # 主入口
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml          # Docker 编排
├── deploy.sh                    # 一键部署脚本
└── README.md
```

## API 文档

### 上传接口

#### 初始化上传
```http
POST /api/upload/init
Content-Type: application/json

{
  "filename": "documents.zip",
  "file_size": 104857600,
  "total_chunks": 10
}
```

#### 上传分片
```http
POST /api/upload/chunk
Content-Type: multipart/form-data

session_id: "uuid-string"
chunk_index: 0
chunk: <binary data>
```

#### 完成上传
```http
POST /api/upload/complete
Content-Type: application/json

{
  "session_id": "uuid-string"
}
```

#### 开始处理
```http
POST /api/upload/process
Content-Type: application/json

{
  "session_id": "uuid-string",
  "kb_name": "我的知识库"
}
```

### 任务接口

#### 查询任务状态
```http
GET /api/tasks/{task_id}
```

#### 获取进度
```http
GET /api/tasks/{task_id}/progress
```

### 知识库接口

#### 列出知识库
```http
GET /api/library/
```

#### 获取知识库详情
```http
GET /api/library/{kb_id}
```

#### 搜索文档
```http
GET /api/library/{kb_id}/search?q=关键词
```

#### 下载知识库
```http
GET /api/library/{kb_id}/download
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| REDIS_URL | Redis 连接地址 | redis://localhost:6379/0 |
| CELERY_BROKER_URL | Celery 消息队列 | redis://localhost:6379/0 |
| DEBUG | 调试模式 | false |

### 文件大小限制

- 单文件最大: 5GB
- 分片大小: 10MB

## 开发指南

### 添加新的文件解析器

在 `backend/app/services/parser.py` 中添加新的解析方法:

```python
def _parse_custom(self, file_path: Path) -> Dict:
    # 实现解析逻辑
    return {
        'title': '...',
        'content': '...',
        # ...
    }
```

### 添加新的分类规则

在 `backend/app/services/classifier.py` 中修改 `DEFAULT_CATEGORIES`:

```python
DEFAULT_CATEGORIES = {
    '新分类': {
        'keywords': {'keyword1', 'keyword2'},
        'priority': 10
    },
    # ...
}
```

## 部署注意事项

1. **磁盘空间**: 确保有足够空间存储上传的文件和生成的知识库
2. **内存**: 推荐至少 2GB RAM
3. **端口**: 确保 6379, 8000, 8080 端口未被占用
4. **权限**: 确保数据目录有读写权限

## 故障排查

### 服务无法启动

```bash
# 查看日志
docker-compose logs -f

# 检查端口占用
lsof -i :8000
```

### 上传失败

- 检查文件大小是否超过 5GB
- 检查网络连接
- 查看后端日志

### 处理卡住

- 检查 Celery Worker 是否运行
- 检查 Redis 连接
- 查看任务队列状态

## License

MIT License
