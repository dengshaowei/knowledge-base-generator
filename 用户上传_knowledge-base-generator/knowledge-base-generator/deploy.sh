#!/bin/bash

# ===========================================
# Knowledge Base Generator 一键部署脚本
# ===========================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 显示横幅
show_banner() {
    echo ""
    echo "╔════════════════════════════════════════════════════════╗"
    echo "║       知识库生成器 - 一键部署脚本 v1.0                   ║"
    echo "║       Knowledge Base Generator Deployment Script        ║"
    echo "╚════════════════════════════════════════════════════════╝"
    echo ""
}

# 检查前置条件
check_requirements() {
    log_info "检查系统前置条件..."
    
    # 检查 Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        exit 1
    fi
    log_success "Docker 已安装: $(docker --version)"
    
    # 检查 Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        exit 1
    fi
    log_success "Docker Compose 已安装: $(docker-compose --version)"
    
    # 检查端口
    PORTS=(6379 8000 8080)
    for port in "${PORTS[@]}"; do
        if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
            log_warning "端口 $port 已被占用"
        else
            log_success "端口 $port 可用"
        fi
    done
}

# 初始化目录
init_directories() {
    log_info "初始化目录..."
    
    mkdir -p uploads temp knowledge_base_output
    chmod -R 777 uploads temp knowledge_base_output
    
    log_success "目录初始化完成"
}

# 清理旧容器
cleanup_old() {
    log_info "清理旧容器..."
    
    docker-compose down --remove-orphans 2>/dev/null || true
    
    log_success "清理完成"
}

# 构建镜像
build_images() {
    log_info "构建 Docker 镜像..."
    
    docker-compose build --no-cache
    
    log_success "镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    docker-compose up -d
    
    # 等待服务启动
    log_info "等待服务健康检查..."
    sleep 10
    
    # 检查服务状态
    if docker-compose ps | grep -q "Up"; then
        log_success "服务启动成功"
    else
        log_error "部分服务启动失败，请检查日志"
        docker-compose logs
        exit 1
    fi
}

# 检查服务健康状态
check_health() {
    log_info "检查服务健康状态..."
    
    local max_attempts=30
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        # 检查 Redis
        if docker exec kb-redis redis-cli ping &>/dev/null; then
            log_success "Redis 健康"
        else
            log_warning "Redis 未就绪"
        fi
        
        # 检查 Backend
        if curl -sf http://localhost:8000/health &>/dev/null; then
            log_success "Backend API 健康"
        else
            log_warning "Backend API 未就绪"
        fi
        
        # 检查 Frontend
        if curl -sf http://localhost:8080 &>/dev/null; then
            log_success "Frontend 健康"
            break
        else
            log_warning "Frontend 未就绪"
        fi
        
        attempt=$((attempt + 1))
        log_info "等待服务启动... ($attempt/$max_attempts)"
        sleep 2
    done
    
    if [ $attempt -ge $max_attempts ]; then
        log_error "服务启动超时"
        docker-compose logs
        exit 1
    fi
}

# 显示部署信息
show_deploy_info() {
    echo ""
    echo "╔════════════════════════════════════════════════════════╗"
    echo "║                   部署完成！                           ║"
    echo "╚════════════════════════════════════════════════════════╝"
    echo ""
    echo "📱 访问地址:"
    echo "   前端界面: http://localhost:8080"
    echo "   API文档:  http://localhost:8000/docs"
    echo ""
    echo "🔧 服务状态:"
    docker-compose ps
    echo ""
    echo "📁 数据目录:"
    echo "   ./uploads              - 上传文件"
    echo "   ./knowledge_base_output - 生成的知識庫"
    echo ""
    echo "🔑 常用命令:"
    echo "   查看日志:  docker-compose logs -f"
    echo "   停止服务:  docker-compose down"
    echo "   重启服务:  docker-compose restart"
    echo "   重新部署:  ./deploy.sh"
    echo ""
}

# 主函数
main() {
    show_banner
    
    log_info "开始部署知识库生成器..."
    echo ""
    
    check_requirements
    init_directories
    cleanup_old
    build_images
    start_services
    check_health
    
    show_deploy_info
    
    log_success "部署完成！"
}

# 执行主函数
main "$@"
