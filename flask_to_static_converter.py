#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask应用静态网站转换器
将动态Flask应用转换为静态网站，用于GitHub Pages等静态托管服务

功能特点：
1. 数据库数据导出为JSON文件
2. 模板渲染为静态HTML
3. 静态资源复制
4. 修复页面间跳转链接
5. 轻量化部署优化

作者：AI Assistant
版本：1.0.0
"""

import os
import sys
import json
import shutil
import sqlite3
from pathlib import Path
from urllib.parse import urljoin, urlparse
from datetime import datetime
import re
import logging
from typing import Dict, List, Any, Optional

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入Flask应用
try:
    from app import app
    from db_utils import get_db
except ImportError as e:
    print(f"❌ 无法导入Flask应用: {e}")
    print("请确保在项目根目录运行此脚本")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('static_converter.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

class FlaskToStaticConverter:
    """Flask应用静态网站转换器"""
    
    def __init__(self, flask_app, output_dir: str = "static_site"):
        """
        初始化转换器
        
        Args:
            flask_app: Flask应用实例
            output_dir: 静态网站输出目录
        """
        self.app = flask_app
        self.output_dir = Path(output_dir)
        self.data_dir = self.output_dir / "data"
        self.assets_dir = self.output_dir / "assets"
        
        # 需要转换的前端路由
        self.frontend_routes = [
            '/',              # 首页
            '/algorithm',     # 算法页面
            '/matrix',        # 矩阵页面
            '/dynamic',       # 动态页面
            '/paper',         # 论文页面
            '/team',          # 团队页面
            '/innovation',    # 科技创新页面
            '/introduction',  # 实验室介绍
        ]
        
        # 需要导出的数据表和对应的API端点
        self.data_endpoints = {
            'team_members': '/api/team',
            'papers': '/api/papers',
            'frontend_papers': '/api/frontend/papers',
            'algorithms': '/api/algorithms',
            'algorithm_awards': '/api/algorithm-awards',
            'project_overview': '/api/project-overview',
            'innovation_projects': '/api/frontend/innovation-projects',
            'advisors': '/api/advisors',
            'activities': '/api/frontend/activities',
            'innovation_stats': '/api/innovation/stats',
            'innovation_carousel': '/api/innovation/carousel',
            'achievements': '/api/innovation/achievements',
            'training_projects': '/api/innovation/training-projects',
            'intellectual_properties': '/api/innovation/intellectual-properties',
            'enterprise_cooperations': '/api/innovation/enterprise-cooperations',
        }
        
        # 需要复制的静态资源目录
        self.static_dirs = [
            'static/css',
            'static/js',
            'static/images',
            'static/uploads',
            'static/highlight.css',
            'static/highlight.js',
            'static/socket-client.js'
        ]
        
        logger.info(f"🚀 初始化静态网站转换器，输出目录: {self.output_dir}")
    
    def create_output_structure(self):
        """创建输出目录结构"""
        logger.info("📁 创建输出目录结构...")
        
        # 创建主要目录
        directories = [
            self.output_dir,
            self.data_dir,
            self.assets_dir,
            self.output_dir / "css",
            self.output_dir / "js",
            self.output_dir / "images",
            self.output_dir / "uploads"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"  ✅ 创建目录: {directory}")
    
    def export_database_data(self):
        """导出数据库数据为JSON文件"""
        logger.info("📊 开始导出数据库数据...")
        
        with self.app.app_context():
            for data_name, endpoint in self.data_endpoints.items():
                try:
                    logger.info(f"  🔄 导出 {data_name} 数据...")
                    
                    # 使用Flask的test client获取API数据
                    with self.app.test_client() as client:
                        response = client.get(endpoint)
                        
                        if response.status_code == 200:
                            data = response.get_json()
                            
                            # 保存为JSON文件
                            json_file = self.data_dir / f"{data_name}.json"
                            with open(json_file, 'w', encoding='utf-8') as f:
                                json.dump(data, f, ensure_ascii=False, indent=2)
                            
                            logger.info(f"    ✅ {data_name}: {len(data) if isinstance(data, list) else 1} 条记录")
                        else:
                            logger.warning(f"    ⚠️ {data_name}: API返回错误 {response.status_code}")
                            
                except Exception as e:
                    logger.error(f"    ❌ {data_name}: 导出失败 - {e}")
        
        # 额外导出通知详情数据
        self._export_notification_details()
        
        logger.info("✅ 数据库数据导出完成")
    
    def _export_notification_details(self):
        """导出通知详情数据"""
        logger.info("  🔄 导出通知详情数据...")
        
        try:
            with get_db() as conn:
                # 获取所有已发布的通知
                cursor = conn.execute('''
                    SELECT id, title, content, author, category, publish_date, 
                           reading_time, view_count, excerpt
                    FROM notifications 
                    WHERE status = 'published'
                    ORDER BY order_index ASC, publish_date DESC
                ''')
                notifications = cursor.fetchall()
                
                notification_details = {}
                for notification in notifications:
                    notif_dict = dict(notification)
                    notification_id = notif_dict['id']
                    notification_details[notification_id] = notif_dict
                
                # 保存通知详情数据
                json_file = self.data_dir / "notification_details.json"
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(notification_details, f, ensure_ascii=False, indent=2)
                
                logger.info(f"    ✅ notification_details: {len(notifications)} 条记录")
                
        except Exception as e:
            logger.error(f"    ❌ notification_details: 导出失败 - {e}")
    
    def render_static_pages(self):
        """渲染静态HTML页面"""
        logger.info("🎨 开始渲染静态HTML页面...")
        
        with self.app.app_context():
            for route in self.frontend_routes:
                try:
                    logger.info(f"  🔄 渲染页面: {route}")
                    
                    with self.app.test_client() as client:
                        response = client.get(route)
                        
                        if response.status_code == 200:
                            html_content = response.get_data(as_text=True)
                            
                            # 处理HTML内容
                            html_content = self._process_html_content(html_content, route)
                            
                            # 确定输出文件名
                            if route == '/':
                                filename = "index.html"
                            else:
                                filename = f"{route.strip('/')}.html"
                            
                            # 保存HTML文件
                            html_file = self.output_dir / filename
                            with open(html_file, 'w', encoding='utf-8') as f:
                                f.write(html_content)
                            
                            logger.info(f"    ✅ {filename}: 渲染成功")
                        else:
                            logger.warning(f"    ⚠️ {route}: 页面返回错误 {response.status_code}")
                            
                except Exception as e:
                    logger.error(f"    ❌ {route}: 渲染失败 - {e}")
        
        # 渲染通知详情页面
        self._render_notification_pages()
        
        logger.info("✅ 静态HTML页面渲染完成")
    
    def _render_notification_pages(self):
        """渲染通知详情页面"""
        logger.info("  🔄 渲染通知详情页面...")
        
        try:
            with get_db() as conn:
                cursor = conn.execute('''
                    SELECT id FROM notifications 
                    WHERE status = 'published'
                ''')
                notification_ids = [row[0] for row in cursor.fetchall()]
                
                # 创建notifications目录
                notifications_dir = self.output_dir / "notification"
                notifications_dir.mkdir(exist_ok=True)
                
                for notification_id in notification_ids:
                    try:
                        with self.app.test_client() as client:
                            response = client.get(f'/notification/{notification_id}')
                            
                            if response.status_code == 200:
                                html_content = response.get_data(as_text=True)
                                html_content = self._process_html_content(html_content, f'/notification/{notification_id}')
                                
                                html_file = notifications_dir / f"{notification_id}.html"
                                with open(html_file, 'w', encoding='utf-8') as f:
                                    f.write(html_content)
                                
                                logger.info(f"    ✅ notification/{notification_id}.html: 渲染成功")
                            
                    except Exception as e:
                        logger.error(f"    ❌ notification/{notification_id}: 渲染失败 - {e}")
                
        except Exception as e:
            logger.error(f"  ❌ 渲染通知详情页面失败: {e}")
    
    def _process_html_content(self, html_content: str, route: str) -> str:
        """
        处理HTML内容，替换动态加载为静态数据
        
        Args:
            html_content: 原始HTML内容
            route: 当前路由
            
        Returns:
            处理后的HTML内容
        """
        # 1. 移除WebSocket相关代码
        html_content = self._remove_websocket_code(html_content)
        
        # 2. 替换API调用为静态数据加载
        html_content = self._replace_api_calls(html_content)
        
        # 3. 修复资源路径
        html_content = self._fix_asset_paths(html_content)
        
        # 4. 修复页面跳转链接
        html_content = self._fix_navigation_links(html_content)
        
        # 5. 添加静态数据加载脚本
        html_content = self._add_static_data_loader(html_content)
        
        return html_content
    
    def _remove_websocket_code(self, html_content: str) -> str:
        """移除WebSocket相关代码"""
        # 移除Socket.IO脚本
        html_content = re.sub(
            r'<script[^>]*socket\.io[^>]*></script>',
            '',
            html_content,
            flags=re.IGNORECASE
        )
        
        # 移除WebSocket连接代码
        html_content = re.sub(
            r'const\s+socket\s*=\s*io\([^)]*\);.*?(?=</script>|$)',
            '',
            html_content,
            flags=re.DOTALL
        )
        
        # 移除socket相关事件监听
        html_content = re.sub(
            r'socket\.[^;]+;',
            '',
            html_content
        )
        
        return html_content
    
    def _replace_api_calls(self, html_content: str) -> str:
        """替换API调用为静态数据加载"""
        # 替换fetch API调用
        api_replacements = {
            '/api/team': 'data/team_members.json',
            '/api/papers': 'data/papers.json',
            '/api/frontend/papers': 'data/frontend_papers.json',
            '/api/algorithms': 'data/algorithms.json',
            '/api/algorithm-awards': 'data/algorithm_awards.json',
            '/api/project-overview': 'data/project_overview.json',
            '/api/frontend/innovation-projects': 'data/innovation_projects.json',
            '/api/advisors': 'data/advisors.json',
            '/api/frontend/activities': 'data/activities.json',
            '/api/innovation/stats': 'data/innovation_stats.json',
            '/api/innovation/carousel': 'data/innovation_carousel.json',
            '/api/innovation/achievements': 'data/achievements.json',
            '/api/innovation/training-projects': 'data/training_projects.json',
            '/api/innovation/intellectual-properties': 'data/intellectual_properties.json',
            '/api/innovation/enterprise-cooperations': 'data/enterprise_cooperations.json',
        }
        
        for api_path, json_path in api_replacements.items():
            # 替换fetch调用
            html_content = html_content.replace(f"'{api_path}'", f"'{json_path}'")
            html_content = html_content.replace(f'"{api_path}"', f'"{json_path}"')
            html_content = html_content.replace(f"`{api_path}`", f"`{json_path}`")
        
        return html_content
    
    def _fix_asset_paths(self, html_content: str) -> str:
        """修复静态资源路径"""
        # 修复CSS和JS文件路径
        html_content = html_content.replace('/static/', './')
        
        # 修复上传文件路径
        html_content = html_content.replace('/static/uploads/', './uploads/')
        
        return html_content
    
    def _fix_navigation_links(self, html_content: str) -> str:
        """修复页面间跳转链接为相对路径"""
        # 修复导航链接
        navigation_links = {
            "href='/'": "href='index.html'",
            'href="/"': 'href="index.html"',
            "href='/algorithm'": "href='algorithm.html'",
            'href="/algorithm"': 'href="algorithm.html"',
            "href='/matrix'": "href='matrix.html'",
            'href="/matrix"': 'href="matrix.html"',
            "href='/dynamic'": "href='dynamic.html'",
            'href="/dynamic"': 'href="dynamic.html"',
            "href='/paper'": "href='paper.html'",
            'href="/paper"': 'href="paper.html"',
            "href='/team'": "href='team.html'",
            'href="/team"': 'href="team.html"',
            "href='/innovation'": "href='innovation.html'",
            'href="/innovation"': 'href="innovation.html"',
            "href='/introduction'": "href='introduction.html'",
            'href="/introduction"': 'href="introduction.html"',
        }
        
        for old_link, new_link in navigation_links.items():
            html_content = html_content.replace(old_link, new_link)
        
        # 修复通知详情链接
        html_content = re.sub(
            r"href=['\"]?/notification/(\d+)['\"]?",
            r"href='notification/\1.html'",
            html_content
        )
        
        return html_content
    
    def _add_static_data_loader(self, html_content: str) -> str:
        """添加静态数据加载脚本"""
        static_loader_script = '''
        <script>
        // 静态数据加载器
        window.StaticDataLoader = {
            cache: {},
            
            async loadData(endpoint) {
                if (this.cache[endpoint]) {
                    return this.cache[endpoint];
                }
                
                try {
                    const response = await fetch(endpoint);
                    const data = await response.json();
                    this.cache[endpoint] = data;
                    return data;
                } catch (error) {
                    console.error(`加载数据失败: ${endpoint}`, error);
                    return [];
                }
            },
            
            // 获取通知详情
            async getNotificationDetail(id) {
                const details = await this.loadData('data/notification_details.json');
                return details[id] || null;
            }
        };
        
        // 禁用实时同步功能
        if (typeof socket !== 'undefined') {
            socket = null;
        }
        
        // 替换原有的fetch函数，使其支持相对路径
        const originalFetch = window.fetch;
        window.fetch = function(url, options) {
            // 如果是相对路径且不是以./开头，添加./前缀
            if (typeof url === 'string' && !url.startsWith('http') && !url.startsWith('./') && !url.startsWith('/')) {
                url = './' + url;
            }
            return originalFetch(url, options);
        };
        </script>
        '''
        
        # 在</body>标签前插入脚本
        html_content = html_content.replace('</body>', static_loader_script + '\n</body>')
        
        return html_content
    
    def copy_static_assets(self):
        """复制静态资源文件"""
        logger.info("📦 开始复制静态资源...")
        
        project_root = Path('.')
        
        for static_path in self.static_dirs:
            source_path = project_root / static_path
            
            if source_path.exists():
                if source_path.is_dir():
                    # 复制整个目录
                    target_path = self.output_dir / source_path.name
                    if target_path.exists():
                        shutil.rmtree(target_path)
                    shutil.copytree(source_path, target_path)
                    logger.info(f"  ✅ 复制目录: {static_path} -> {target_path}")
                else:
                    # 复制单个文件
                    target_path = self.output_dir / source_path.name
                    shutil.copy2(source_path, target_path)
                    logger.info(f"  ✅ 复制文件: {static_path} -> {target_path}")
            else:
                logger.warning(f"  ⚠️ 静态资源不存在: {static_path}")
        
        logger.info("✅ 静态资源复制完成")
    
    def generate_index_page(self):
        """生成静态网站首页索引"""
        logger.info("📄 生成网站索引页面...")
        
        index_content = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ACM算法研究实验室 - 静态网站</title>
    <style>
        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            margin: 0;
            padding: 40px;
            min-height: 100vh;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .nav-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-top: 30px;
        }
        .nav-item {
            display: block;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            text-decoration: none;
            border-radius: 8px;
            text-align: center;
            transition: transform 0.3s ease;
        }
        .nav-item:hover {
            transform: translateY(-5px);
        }
        .info {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .timestamp {
            text-align: center;
            color: #666;
            margin-top: 30px;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏛️ ACM算法研究实验室</h1>
        
        <div class="info">
            <h3>📋 网站说明</h3>
            <p>这是从Flask动态网站转换而来的静态网站版本，包含了实验室的所有核心内容：</p>
            <ul>
                <li>✅ 实验室介绍和团队成员信息</li>
                <li>✅ 算法研究成果和竞赛获奖记录</li>
                <li>✅ 学术论文和科研项目展示</li>
                <li>✅ 科技创新成果和实验室动态</li>
                <li>✅ 完整的页面导航和数据展示</li>
            </ul>
            <p><strong>注意：</strong>此为静态版本，不支持实时数据更新和管理后台功能。</p>
        </div>
        
        <div class="nav-grid">
            <a href="index.html" class="nav-item">
                <h3>🏠 实验室首页</h3>
                <p>实验室概况和最新动态</p>
            </a>
            
            <a href="team.html" class="nav-item">
                <h3>👥 团队成员</h3>
                <p>实验室成员介绍</p>
            </a>
            
            <a href="algorithm.html" class="nav-item">
                <h3>🧮 算法研究</h3>
                <p>算法成果和竞赛获奖</p>
            </a>
            
            <a href="paper.html" class="nav-item">
                <h3>📚 学术论文</h3>
                <p>发表的学术论文</p>
            </a>
            
            <a href="innovation.html" class="nav-item">
                <h3>🚀 科技创新</h3>
                <p>创新项目和成果展示</p>
            </a>
            
            <a href="dynamic.html" class="nav-item">
                <h3>📢 实验室动态</h3>
                <p>最新通知和活动</p>
            </a>
            
            <a href="introduction.html" class="nav-item">
                <h3>ℹ️ 实验室介绍</h3>
                <p>详细介绍和发展历程</p>
            </a>
            
            <a href="matrix.html" class="nav-item">
                <h3>🎯 Matrix</h3>
                <p>特色展示页面</p>
            </a>
        </div>
        
        <div class="timestamp">
            <p>🕒 静态网站生成时间: ''' + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + '''</p>
            <p>🔧 由 Flask To Static Converter 自动生成</p>
        </div>
    </div>
</body>
</html>'''
        
        # 保存网站索引页面
        index_file = self.output_dir / "site_index.html"
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(index_content)
        
        logger.info("✅ 网站索引页面生成完成")
    
    def generate_readme(self):
        """生成README文件"""
        logger.info("📖 生成README文件...")
        
        readme_content = f'''# ACM算法研究实验室 - 静态网站

## 📋 项目说明

这是从Flask动态网站转换而来的静态网站版本，包含了实验室的所有核心展示内容。

## 🚀 特性

- ✅ **完整数据展示**: 包含团队成员、算法研究、学术论文、科技创新等所有数据
- ✅ **静态化部署**: 可直接部署到GitHub Pages、Netlify等静态托管服务
- ✅ **轻量化设计**: 移除了动态功能，保留核心展示功能
- ✅ **响应式布局**: 支持PC和移动端访问
- ✅ **SEO友好**: 静态HTML有利于搜索引擎收录

## 📁 文件结构

```
static_site/
├── index.html              # 实验室首页
├── site_index.html         # 网站导航首页
├── team.html               # 团队成员页面
├── algorithm.html          # 算法研究页面
├── paper.html              # 学术论文页面
├── innovation.html         # 科技创新页面
├── dynamic.html            # 实验室动态页面
├── introduction.html       # 实验室介绍页面
├── matrix.html             # Matrix展示页面
├── notification/           # 通知详情页面目录
├── data/                   # 静态数据文件
├── css/                    # 样式文件
├── js/                     # JavaScript文件
├── images/                 # 图片资源
└── uploads/                # 上传文件
```

## 🌐 部署方式

### GitHub Pages 部署

1. 将整个 `static_site` 目录内容上传到GitHub仓库
2. 在仓库设置中启用GitHub Pages
3. 选择主分支作为发布源
4. 访问 `https://username.github.io/repository-name`

### Netlify 部署

1. 将 `static_site` 目录压缩为zip文件
2. 登录Netlify并拖拽zip文件到部署区域
3. 等待部署完成并获取访问链接

### 本地预览

使用Python内置服务器：
```bash
cd static_site
python -m http.server 8000
```
然后访问 `http://localhost:8000`

## 📊 数据说明

- 所有数据已从SQLite数据库导出为JSON格式
- 数据文件位于 `data/` 目录下
- 页面通过JavaScript异步加载JSON数据
- 数据结构与原API接口保持一致

## ⚠️ 注意事项

- 这是静态版本，不支持数据编辑和管理功能
- 不支持用户登录和实时同步
- 如需更新数据，请重新运行转换器
- 建议定期从源网站更新静态版本

## 🔧 生成信息

- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- 转换器版本: 1.0.0
- 源项目: ACM算法研究实验室管理系统

## 📞 联系方式

如有问题或建议，请联系实验室管理员。
'''
        
        readme_file = self.output_dir / "README.md"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        
        logger.info("✅ README文件生成完成")
    
    def convert(self):
        """执行完整的转换流程"""
        logger.info("🚀 开始Flask到静态网站转换...")
        start_time = datetime.now()
        
        try:
            # 1. 创建输出目录结构
            self.create_output_structure()
            
            # 2. 导出数据库数据
            self.export_database_data()
            
            # 3. 渲染静态HTML页面
            self.render_static_pages()
            
            # 4. 复制静态资源
            self.copy_static_assets()
            
            # 5. 生成网站索引页面
            self.generate_index_page()
            
            # 6. 生成README文件
            self.generate_readme()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info(f"✅ 转换完成！耗时: {duration:.2f}秒")
            logger.info(f"📁 输出目录: {self.output_dir.absolute()}")
            logger.info(f"🌐 预览命令: cd {self.output_dir} && python -m http.server 8000")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 转换失败: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """主函数"""
    print("=" * 60)
    print("🏛️ Flask应用静态网站转换器")
    print("=" * 60)
    
    # 检查Flask应用是否正常
    try:
        with app.app_context():
            print("✅ Flask应用加载成功")
    except Exception as e:
        print(f"❌ Flask应用加载失败: {e}")
        return
    
    # 创建转换器实例
    converter = FlaskToStaticConverter(app)
    
    # 执行转换
    success = converter.convert()
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 转换成功完成！")
        print("=" * 60)
        print(f"📁 静态网站位置: {converter.output_dir.absolute()}")
        print("🌐 本地预览命令:")
        print(f"   cd {converter.output_dir}")
        print("   python -m http.server 8000")
        print("   然后访问: http://localhost:8000")
        print("\n🚀 部署建议:")
        print("   - GitHub Pages: 上传到GitHub仓库并启用Pages")
        print("   - Netlify: 拖拽整个文件夹到Netlify")
        print("   - Vercel: 连接GitHub仓库自动部署")
        print("=" * 60)
    else:
        print("\n❌ 转换失败，请查看日志了解详情")

if __name__ == "__main__":
    main()
