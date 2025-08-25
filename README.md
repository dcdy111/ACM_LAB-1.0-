# ACM算法研究实验室管理系统

## 项目简介

ACM算法研究实验室管理系统是一个基于Flask的现代化Web应用，集成了实验室官网展示和后台管理功能。该系统采用前后端分离架构，支持实时数据更新、文档处理、访问统计等高级功能。系统提供了完整的实验室信息展示平台，包括团队成员、研究成果、科创项目、通知公告等内容管理。

## 功能特性

### 🏠 前台展示功能
- **实验室官网首页** - 展示实验室概况、最新动态、研究成果
- **团队成员展示** - 展示实验室成员信息、研究方向、联系方式
- **论文成果展示** - 展示实验室发表的学术论文和研究成果
- **科创成果展示** - 展示实验室的科技创新项目和成果
- **动态资讯** - 实验室最新动态、通知公告、活动信息
- **实验室介绍** - 实验室概况、章程、研究方向详细介绍
- **项目团队招募** - 展示招募信息和申请流程
- **算法组招募** - 专门的算法组招募页面
- **矩阵展示** - 团队成员矩阵式展示
- **博客详情** - 详细的博客文章展示

### 🔧 后台管理功能
- **用户管理** - 管理员账户管理、权限控制、头像上传
- **内容管理** - 团队成员、论文、通知、活动等内容管理
- **文件上传** - 支持图片、文档（PDF、Word、Markdown）上传
- **实时更新** - WebSocket实时数据推送，无需刷新页面
- **访问统计** - 详细的访问数据统计和分析
- **数据备份** - 自动数据备份和恢复功能
- **系统监控** - 程序运行状态、网络时间同步、系统资源监控

### 🚀 技术特性
- **实时通信** - 基于Socket.IO的WebSocket实时数据推送
- **文档处理** - 支持PDF、Word、Markdown文档内容提取
- **响应式设计** - 基于Tailwind CSS的现代化UI设计
- **缓存优化** - 智能缓存机制，提升系统性能
- **安全防护** - 密码加密、会话管理、文件上传安全控制
- **数据统计** - 完整的访问统计和用户行为分析
- **系统监控** - 程序运行记录、网络时间同步

## 技术栈

### 后端技术
- **Flask 2.3.3** - Python Web框架
- **Flask-SocketIO 5.3.6** - WebSocket实时通信
- **SQLAlchemy 3.0.5** - ORM数据库操作
- **SQLite** - 轻量级数据库
- **Werkzeug 2.3.7** - WSGI工具库

### 前端技术
- **Tailwind CSS** - 现代化CSS框架
- **Socket.IO Client** - 前端WebSocket客户端
- **Chart.js** - 数据可视化图表
- **Font Awesome** - 图标库
- **Google Fonts** - 字体库

### 文档处理
- **Markdown** - Markdown文档解析
- **PyPDF2** - PDF文档处理
- **python-docx** - Word文档处理
- **pdfplumber** - 高级PDF内容提取
- **docx2txt** - Word文档文本提取

### 系统监控
- **psutil** - 系统资源监控
- **requests** - HTTP请求库

## 安装部署

### 环境要求
- Python 3.8+
- pip 包管理器
- 现代浏览器（支持ES6+）

### 安装步骤

1. **克隆项目**
```bash
git clone <项目地址>
cd acm_lab_ai_make
```

2. **创建虚拟环境**
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **启动应用**
```bash
python app.py
```

### 访问地址
- **前台官网**: http://127.0.0.1:5000
- **后台管理**: http://127.0.0.1:5000/admin
- **默认管理员账号**: admin / admin123

## 项目结构

```
acm_lab_ai_make/
├── app.py                 # 主应用文件
├── requirements.txt       # 依赖包列表
├── README.md             # 项目说明文档
├── INSTALL.md            # 安装指南
├── .gitignore            # Git忽略文件
├── db_utils.py           # 数据库工具模块
├── socket_utils.py       # WebSocket工具模块
├── db_backup.py          # 数据库备份工具
├── backup_analytics.py   # 统计备份工具
├── acm_lab.db           # SQLite数据库文件
├── api/                  # API接口模块
│   ├── analytics.py      # 访问统计API
│   ├── innovation.py     # 科创成果API
│   ├── notifications.py  # 通知管理API
│   ├── team.py          # 团队成员API
│   ├── team_leader.py   # 团队领导API
│   └── innovation_project.py # 创新项目API
├── models/               # 数据模型
│   ├── __init__.py      # 模型初始化
│   ├── analytics.py     # 统计模型
│   ├── innovation.py    # 创新模型
│   ├── team_leader.py   # 团队领导模型
│   ├── team_member.py   # 团队成员模型
│   └── research_project.py # 研究项目模型
├── templates/            # 模板文件
│   ├── frontend/        # 前台模板
│   │   ├── index.html   # 首页
│   │   ├── team.html    # 团队成员
│   │   ├── paper.html   # 论文成果
│   │   ├── science and technology innovation.html # 科创成果
│   │   ├── dynamic.html # 动态资讯
│   │   ├── Introduction to the Laboratory.html # 实验室介绍
│   │   ├── Project team recruitment.html # 项目团队招募
│   │   ├── Recruitment for the Algorithm Group.html # 算法组招募
│   │   ├── matrix.html  # 矩阵展示
│   │   ├── Blog details.html # 博客详情
│   │   └── Laboratory Charter.html # 实验室章程
│   └── admin/           # 后台模板
│       ├── base.html    # 后台基础模板
│       ├── login.html   # 登录页面
│       ├── dashboard.html # 仪表板
│       ├── team.html    # 团队管理
│       ├── papers.html  # 论文管理
│       ├── activities.html # 活动管理
│       ├── innovation.html # 创新管理
│       └── home.html    # 首页管理
├── static/              # 静态资源
│   ├── css/            # 样式文件
│   ├── js/             # JavaScript文件
│   ├── images/         # 图片资源
│   └── uploads/        # 上传文件
├── backups/            # 数据备份
└── analytics_backups/  # 统计备份
```

## 核心功能模块

### 1. 实时通信模块
- **WebSocket连接管理** - 客户端连接、断开、房间管理
- **实时数据推送** - 页面内容更新、通知推送
- **事件处理** - 连接事件、页面切换事件处理

### 2. 文档处理模块
- **多格式支持** - PDF、Word、Markdown、TXT文档处理
- **内容提取** - 自动提取文档内容并转换为HTML
- **文件上传** - 安全的文件上传和存储机制

### 3. 访问统计模块
- **访问记录** - 详细的页面访问记录
- **统计分析** - 访问量、用户行为分析
- **数据可视化** - 图表展示统计数据
- **程序运行监控** - 记录程序启动和停止时间
- **网络时间同步** - 确保数据时间准确性

### 4. 内容管理模块
- **CRUD操作** - 完整的增删改查功能
- **排序管理** - 拖拽排序、优先级管理
- **状态控制** - 发布/草稿状态管理
- **文件管理** - 图片、文档上传和管理

### 5. 系统监控模块
- **资源监控** - CPU、内存使用情况
- **运行记录** - 程序运行状态记录
- **数据备份** - 自动备份和恢复
- **错误处理** - 异常捕获和日志记录

## API接口文档

### 认证接口
- `POST /admin/login` - 管理员登录
- `GET /admin/logout` - 管理员登出
- `POST /api/admin/change-password` - 修改密码
- `POST /api/admin/avatar` - 上传头像

### 团队成员管理
- `GET /api/team` - 获取团队成员列表
- `POST /api/team` - 创建团队成员
- `PUT /api/team/<id>` - 更新团队成员
- `DELETE /api/team/<id>` - 删除团队成员
- `POST /api/team/reorder` - 重新排序

### 论文管理
- `GET /api/papers` - 获取论文列表
- `POST /api/papers` - 创建论文
- `PUT /api/papers/<id>` - 更新论文
- `DELETE /api/papers/<id>` - 删除论文
- `POST /api/papers/reorder` - 重新排序

### 通知管理
- `GET /api/notifications` - 获取通知列表
- `POST /api/notifications` - 创建通知
- `PUT /api/notifications/<id>` - 更新通知
- `DELETE /api/notifications/<id>` - 删除通知
- `POST /api/notifications/upload` - 文档上传

### 访问统计
- `GET /api/analytics/visits` - 获取访问统计
- `GET /api/analytics/statistics` - 获取统计数据
- `GET /api/analytics/trends` - 获取趋势数据
- `GET /api/analytics/system-info` - 获取系统信息

### 科创成果管理
- `GET /api/innovation` - 获取科创成果列表
- `POST /api/innovation` - 创建科创成果
- `PUT /api/innovation/<id>` - 更新科创成果
- `DELETE /api/innovation/<id>` - 删除科创成果

## 配置说明

### 环境变量
```bash
# Flask配置
FLASK_DEBUG=True
SECRET_KEY=your-secret-key

# 数据库配置
DATABASE_URL=sqlite:///acm_lab.db

# 文件上传配置
UPLOAD_FOLDER=static/uploads
MAX_CONTENT_LENGTH=16777216  # 16MB
```

### 数据库配置
系统使用SQLite数据库，数据库文件位于项目根目录的`acm_lab.db`。首次运行时会自动创建数据库表结构。

## 开发指南

### 添加新功能
1. 在`api/`目录下创建新的API模块
2. 在`models/`目录下定义数据模型
3. 在`templates/`目录下创建前端模板
4. 在`app.py`中注册新的蓝图

### 代码规范
- 使用Python PEP 8代码规范
- 函数和类需要添加文档字符串
- 变量名使用下划线命名法
- 常量使用大写字母

### 测试
```bash
# 运行测试（需要先编写测试用例）
python -m pytest tests/
```

## 部署说明

### 生产环境部署
1. **使用Gunicorn**
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

2. **使用Nginx反向代理**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /socket.io {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

3. **使用Docker部署**
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

## 维护说明

### 数据备份
系统提供自动备份功能：
```bash
# 手动备份数据库
python db_backup.py

# 手动备份统计数据
python backup_analytics.py
```

### 日志管理
- 应用日志：`logs/app.log`
- 错误日志：`logs/error.log`
- 访问日志：`logs/access.log`

### 性能优化
- 启用缓存机制
- 使用CDN加速静态资源
- 数据库查询优化
- 图片压缩和优化

## 常见问题

### Q: 如何修改默认管理员密码？
A: 在数据库中直接修改users表的password字段，或使用后台的密码修改功能。

### Q: 如何添加新的文档格式支持？
A: 在`api/notifications.py`中的`ALLOWED_DOC_EXTENSIONS`添加新格式，并实现相应的处理函数。

### Q: 如何自定义主题样式？
A: 修改`templates/`目录下的模板文件，或自定义CSS样式。

### Q: 如何扩展访问统计功能？
A: 在`api/analytics.py`中添加新的统计维度，并在前端模板中展示。

### Q: WebSocket连接失败怎么办？
A: 检查防火墙设置，确保WebSocket端口（默认5000）未被阻止。

## 更新日志

### v1.0.0 (2024-01-01)
- 初始版本发布
- 基础功能实现
- 前后台分离架构
- 实时通信功能
- 访问统计系统
- 文档处理功能
- 系统监控功能

## 贡献指南

欢迎提交Issue和Pull Request来改进项目。在提交代码前，请确保：
1. 代码符合项目规范
2. 添加必要的测试用例
3. 更新相关文档

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 联系方式

- 项目维护者：[维护者姓名]
- 邮箱：[联系邮箱]
- 项目地址：[GitHub地址]

---

**注意**: 这是一个学术研究项目，仅供学习和研究使用。在生产环境中使用时，请确保进行充分的安全测试和配置。 