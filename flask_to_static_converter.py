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
            '/',                      # 首页
            '/algorithm',             # 算法页面
            '/matrix',                # 矩阵页面
            '/dynamic',               # 动态页面
            '/paper',                 # 论文页面
            '/team',                  # 团队页面
            '/innovation',            # 科技创新页面
            '/introduction',          # 实验室介绍
            '/algorithm-recruitment', # 算法组招生
            '/project-recruitment',   # 项目组招生
            '/blog-details',          # 博客详情
        ]
        
        # 需要导出的数据表和对应的API端点
        self.data_endpoints = {
            'team_members': '/api/team',
            'papers': '/api/papers',
            'frontend_papers': '/api/frontend/papers',
            'algorithms': '/api/frontend/algorithms',
            'algorithm_awards': '/api/frontend/algorithm-awards',
            'project_overview': '/api/frontend/project-overview',
            'innovation_projects': '/api/frontend/innovation-projects',
            'advisors': '/api/advisors',
            'activities': '/api/frontend/activities',
            'innovation_stats': '/api/innovation/stats',
            'innovation_carousel': '/api/innovation/carousel',
            'achievements': '/api/innovation/achievements',
            'training_projects': '/api/innovation/training-projects',
            'intellectual_properties': '/api/innovation/intellectual-properties',
            'enterprise_cooperations': '/api/innovation/enterprise-cooperations',
            'research_data': '/api/research',
            'research_categories': '/api/research/categories',
            'grades': '/api/grades',
            'research_areas': '/api/research-areas',
            'notifications': '/api/notifications',
        }
        
        # 需要复制的静态资源目录和文件
        self.static_dirs = [
            'static/css',
            'static/js', 
            'static/images',
            'static/uploads',
            'static/highlight.css',
            'static/highlight.js',
            'static/socket-client.js'
        ]
        
        # 额外需要检查和复制的字体文件和其他资源
        self.additional_assets = [
            'static/fonts',
            'static/webfonts',
            'static/*.woff',
            'static/*.woff2',
            'static/*.ttf',
            'static/*.eot',
            'static/*.svg'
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
                            
                            # 特殊处理通知数据，修复card_style中的图片路径
                            if data_name == 'notifications' and isinstance(data, list):
                                for notification in data:
                                    if notification.get('card_style'):
                                        notification['card_style'] = self._fix_notification_card_style(notification['card_style'])
                            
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
                # 获取所有已发布的通知，包含order_index字段以保持排序
                cursor = conn.execute('''
                    SELECT id, title, content, author, category, publish_date, 
                           reading_time, view_count, excerpt, status, order_index, 
                           card_style, tags, raw_content, source_file, source_type, 
                           created_at, updated_at, word_count
                    FROM notifications 
                    WHERE status = 'published'
                    ORDER BY order_index ASC, publish_date DESC
                ''')
                notifications = cursor.fetchall()
                
                # 保存为有序数组而不是对象，以保持排序
                notification_list = []
                notification_details = {}  # 保留原有格式用于详情页面
                
                for notification in notifications:
                    notif_dict = dict(notification)
                    notification_id = notif_dict['id']
                    
                    # 修复card_style中的图片路径
                    if notif_dict.get('card_style'):
                        notif_dict['card_style'] = self._fix_notification_card_style(notif_dict['card_style'])
                    
                    # 添加到有序数组
                    notification_list.append(notif_dict)
                    
                    # 保留原有的对象格式用于详情页面
                    notification_details[notification_id] = notif_dict
                
                # 保存通知详情数据（对象格式，用于详情页面）
                json_file = self.data_dir / "notification_details.json"
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(notification_details, f, ensure_ascii=False, indent=2)
                
                # 保存有序通知数组（用于列表显示）
                ordered_json_file = self.data_dir / "notifications_ordered.json"
                with open(ordered_json_file, 'w', encoding='utf-8') as f:
                    json.dump(notification_list, f, ensure_ascii=False, indent=2)
                
                logger.info(f"    ✅ notification_details: {len(notifications)} 条记录")
                logger.info(f"    ✅ notifications_ordered: {len(notification_list)} 条记录（保持顺序）")
                
        except Exception as e:
            logger.error(f"    ❌ notification_details: 导出失败 - {e}")
    
    def _fix_notification_card_style(self, card_style_str: str) -> str:
        """修复通知数据中card_style的图片路径"""
        if not card_style_str:
            return card_style_str
            
        try:
            # 解析JSON
            card_style = json.loads(card_style_str)
            
            # 如果是image类型且有imageUrl，修复路径
            if card_style.get('type') == 'image' and card_style.get('imageUrl'):
                image_url = card_style['imageUrl']
                
                # 将/static/uploads/转换为./uploads/
                if image_url.startswith('/static/uploads/'):
                    card_style['imageUrl'] = './uploads/' + image_url[len('/static/uploads/'):]
                    logger.debug(f"    🔧 修复图片路径: {image_url} -> {card_style['imageUrl']}")
            
            # 重新序列化为JSON字符串
            return json.dumps(card_style, ensure_ascii=False)
            
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"    ⚠️ 修复card_style失败: {e}")
            return card_style_str
    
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
                            
                            # 确定输出文件名 - 处理特殊路由映射
                            filename = self._get_output_filename(route)
                            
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
                # 按照与dynamic.html相同的排序方式获取通知ID列表
                cursor = conn.execute('''
                    SELECT id FROM notifications 
                    WHERE status = 'published'
                    ORDER BY order_index ASC, publish_date DESC
                ''')
                notification_ids = [row[0] for row in cursor.fetchall()]
                
                logger.info(f"    📋 按显示顺序获取到 {len(notification_ids)} 个通知: {notification_ids}")
                
                # 创建notifications目录
                notifications_dir = self.output_dir / "notification"
                notifications_dir.mkdir(exist_ok=True)
                
                # 为每个通知生成页面，并正确计算上一页/下一页链接
                for i, notification_id in enumerate(notification_ids):
                    try:
                        with self.app.test_client() as client:
                            response = client.get(f'/notification/{notification_id}')
                            
                            if response.status_code == 200:
                                html_content = response.get_data(as_text=True)
                                
                                # 修复上一页/下一页链接为正确的顺序
                                html_content = self._fix_notification_navigation(
                                    html_content, notification_ids, i
                                )
                                
                                html_content = self._process_html_content(html_content, f'/notification/{notification_id}')
                                
                                html_file = notifications_dir / f"{notification_id}.html"
                                with open(html_file, 'w', encoding='utf-8') as f:
                                    f.write(html_content)
                                
                                logger.info(f"    ✅ notification/{notification_id}.html: 渲染成功")
                            
                    except Exception as e:
                        logger.error(f"    ❌ notification/{notification_id}: 渲染失败 - {e}")
                
        except Exception as e:
            logger.error(f"  ❌ 渲染通知详情页面失败: {e}")
    
    def _fix_notification_navigation(self, html_content: str, notification_ids: list, current_index: int) -> str:
        """
        修复通知详情页面的上一页/下一页导航链接，按照dynamic.html的显示顺序
        
        Args:
            html_content: 原始HTML内容
            notification_ids: 按正确顺序排列的通知ID列表
            current_index: 当前通知在列表中的索引
            
        Returns:
            修复后的HTML内容
        """
        try:
            current_id = notification_ids[current_index]
            
            # 计算上一篇和下一篇的ID（按照显示顺序）
            prev_id = notification_ids[current_index - 1] if current_index > 0 else None
            next_id = notification_ids[current_index + 1] if current_index < len(notification_ids) - 1 else None
            
            logger.info(f"    🔗 修复导航链接 - 当前: {current_id}, 上一篇: {prev_id}, 下一篇: {next_id}")
            
            # 修复上一篇链接
            if prev_id:
                # 查找并替换上一篇链接 - 匹配各种可能的格式
                prev_patterns = [
                    rf"href=['\"]?/notification/\d+['\"]?",  # 绝对路径格式
                    rf"href=['\"]?\d+\.html['\"]?",         # 相对路径格式
                ]
                
                # 先找到上一篇的区域，然后替换其中的链接
                prev_section_pattern = r'(<article class="post-prev">.*?<a\s+href=[\'"]?)([^\'">]+)([\'"]?.*?</article>)'
                prev_match = re.search(prev_section_pattern, html_content, re.DOTALL)
                if prev_match:
                    new_prev_link = f"{prev_match.group(1)}{prev_id}.html{prev_match.group(3)}"
                    html_content = html_content.replace(prev_match.group(0), new_prev_link)
                    logger.info(f"      ✅ 修复上一篇链接: {prev_id}.html")
            
            # 修复下一篇链接
            if next_id:
                # 先找到下一篇的区域，然后替换其中的链接
                next_section_pattern = r'(<article class="post-next">.*?<a\s+href=[\'"]?)([^\'">]+)([\'"]?.*?</article>)'
                next_match = re.search(next_section_pattern, html_content, re.DOTALL)
                if next_match:
                    new_next_link = f"{next_match.group(1)}{next_id}.html{next_match.group(3)}"
                    html_content = html_content.replace(next_match.group(0), new_next_link)
                    logger.info(f"      ✅ 修复下一篇链接: {next_id}.html")
            
            return html_content
            
        except Exception as e:
            logger.error(f"    ❌ 修复通知导航链接失败: {e}")
            return html_content
    
    def _get_output_filename(self, route: str) -> str:
        """
        获取路由对应的输出文件名
        处理特殊字符和空格的文件名映射
        
        Args:
            route: Flask路由
            
        Returns:
            安全的HTML文件名
        """
        # 特殊路由映射表
        route_filename_mapping = {
            '/': 'index.html',
            '/algorithm-recruitment': 'algorithm-recruitment.html',
            '/project-recruitment': 'project-recruitment.html', 
            '/blog-details': 'blog-details.html',
        }
        
        # 检查是否有特殊映射
        if route in route_filename_mapping:
            return route_filename_mapping[route]
        
        # 默认处理：去掉开头的斜杠并添加.html
        return f"{route.strip('/')}.html"
    
    def _process_html_content(self, html_content: str, route: str) -> str:
        """
        处理HTML内容，完美复刻原版效果
        
        Args:
            html_content: 原始HTML内容
            route: 当前路由
            
        Returns:
            处理后的HTML内容，保持100%原版效果
        """
        # 1. 嵌入静态数据到HTML中（保持原有结构）
        html_content = self._embed_static_data_safely(html_content, route)
        
        # 2. 智能替换WebSocket为静态模式（保留代码结构）
        html_content = self._convert_websocket_to_static(html_content)
        
        # 3. 修复资源路径（保持相对路径）
        html_content = self._fix_asset_paths_carefully(html_content, route)
        
        # 4. 修复页面跳转链接
        html_content = self._fix_navigation_links(html_content, route)
        
        # 5. 移除硬编码数据，使用数据库数据
        html_content = self._remove_hardcoded_data(html_content, route)
        
        # 6. 添加静态数据支持（渐进式增强，不破坏原有代码）
        html_content = self._add_static_data_support(html_content)
        
        return html_content
    
    # 此方法已被_convert_websocket_to_static替代
    
    def _embed_static_data_safely(self, html_content: str, route: str) -> str:
        """安全地将静态数据嵌入HTML中，不破坏原有结构"""
        try:
            # 加载所有需要的数据
            static_data = {}
            
            # 读取数据文件
            data_files = {
                'team_members': self.data_dir / 'team_members.json',
                'papers': self.data_dir / 'papers.json',
                'frontend_papers': self.data_dir / 'frontend_papers.json',
                'algorithms': self.data_dir / 'algorithms.json',
                'algorithm_awards': self.data_dir / 'algorithm_awards.json',
                'project_overview': self.data_dir / 'project_overview.json',
                'innovation_projects': self.data_dir / 'innovation_projects.json',
                'advisors': self.data_dir / 'advisors.json',
                'activities': self.data_dir / 'activities.json',
                'innovation_stats': self.data_dir / 'innovation_stats.json',
                'innovation_carousel': self.data_dir / 'innovation_carousel.json',
                'achievements': self.data_dir / 'achievements.json',
                'training_projects': self.data_dir / 'training_projects.json',
                'intellectual_properties': self.data_dir / 'intellectual_properties.json',
                'enterprise_cooperations': self.data_dir / 'enterprise_cooperations.json',
                'notification_details': self.data_dir / 'notification_details.json',
                'research_data': self.data_dir / 'research_data.json',
                'research_categories': self.data_dir / 'research_categories.json',
                'grades': self.data_dir / 'grades.json',
                'research_areas': self.data_dir / 'research_areas.json',
                'notifications': self.data_dir / 'notifications.json',
                'notifications_ordered': self.data_dir / 'notifications_ordered.json',
            }
            
            for key, file_path in data_files.items():
                if file_path.exists():
                    with open(file_path, 'r', encoding='utf-8') as f:
                        static_data[key] = json.load(f)
                else:
                    if key == 'notification_details':
                        static_data[key] = {}
                    elif key == 'notifications_ordered':
                        static_data[key] = []
                    else:
                        static_data[key] = []
            
            # 将数据嵌入到HTML中，在原有script之前
            data_script = f'''
    <!-- 静态数据注入 - 完美复刻模式 -->
    <script>
    // 静态数据存储
    window.STATIC_DATA = {json.dumps(static_data, ensure_ascii=False, indent=4)};
    
    // 原版兼容性标记
    window.STATIC_MODE = true;
    window.IS_STATIC_SITE = true;
    
    console.log('🎨 静态数据已加载，完美复刻模式启动:', Object.keys(window.STATIC_DATA));
    </script>'''
            
            # 在</head>标签前插入数据脚本
            html_content = html_content.replace('</head>', data_script + '\n</head>')
            
        except Exception as e:
            logger.error(f"安全嵌入静态数据失败: {e}")
        
        return html_content
    
    def _convert_websocket_to_static(self, html_content: str) -> str:
        """智能转换WebSocket为静态模式，完全禁用Socket.IO连接"""
        # 完全禁用Socket.IO连接，避免WebSocket错误
        websocket_override = '''
    <script>
    // WebSocket静态模式完全禁用 - 避免连接错误
    
    // 在Socket.IO库加载之前就进行拦截
    (function() {
        // 保存原始的WebSocket构造函数
        const OriginalWebSocket = window.WebSocket;
        const OriginalEventSource = window.EventSource;
        
        // 完全禁用WebSocket连接
        window.WebSocket = function() {
            console.log('🚫 静态模式：WebSocket连接已禁用');
            // 返回一个模拟的WebSocket对象，避免错误
            return {
                close: function() {},
                send: function() {},
                addEventListener: function() {},
                removeEventListener: function() {},
                readyState: 3, // CLOSED状态
                CONNECTING: 0,
                OPEN: 1,
                CLOSING: 2,
                CLOSED: 3
            };
        };
        
        // 禁用EventSource
        window.EventSource = function() {
            console.log('🚫 静态模式：EventSource连接已禁用');
            return {
                close: function() {},
                addEventListener: function() {},
                removeEventListener: function() {},
                readyState: 2 // CLOSED状态
            };
        };
        
        // 覆盖Socket.IO库
        window.io = function() {
            console.log('🔗 静态模式：Socket.IO已完全模拟，无实际连接');
            return {
                on: function(event, callback) { 
                    // 对于连接事件，立即触发回调以模拟成功连接
                    if (event === 'connect') {
                        setTimeout(callback, 10);
                    }
                },
                emit: function() { /* 静态模式：忽略发送事件 */ },
                connect: function() { 
                    console.log('🔗 静态模式：模拟Socket.IO连接成功'); 
                    return this;
                },
                disconnect: function() { /* 静态模式：忽略断开 */ },
                connected: true, // 模拟连接状态
                id: 'static-mode-socket',
                close: function() {},
                open: function() { return this; }
            };
        };
        
        // 立即标记为已连接，避免等待
        window.socketConnected = true;
        console.log('🚀 静态模式：Socket.IO已完全禁用，无连接错误');
        
        // 隐藏连接状态相关的UI元素和外部资源加载错误
        setTimeout(function() {
            // 隐藏可能的连接状态提示元素
            const connectionElements = [
                '.connection-status',
                '.socket-status', 
                '.connection-error',
                '.offline-indicator',
                '[class*="connection"]',
                '[class*="socket"]',
                '[id*="connection"]',
                '[id*="socket"]'
            ];
            
            connectionElements.forEach(selector => {
                const elements = document.querySelectorAll(selector);
                elements.forEach(el => {
                    if (el && el.style) {
                        el.style.display = 'none';
                        console.log('🚫 隐藏连接状态元素:', selector);
                    }
                });
            });
            
            // 特别处理可能显示在左下角的连接错误提示
            const errorMessages = document.querySelectorAll('*');
            errorMessages.forEach(el => {
                if (el.textContent && 
                    (el.textContent.includes('WebSocket') || 
                     el.textContent.includes('connection') || 
                     el.textContent.includes('连接') ||
                     el.textContent.includes('offline') ||
                     el.textContent.includes('断开') ||
                     el.textContent.includes('Failed to load') ||
                     el.textContent.includes('ERR_FILE_NOT_FOUND'))) {
                    const computedStyle = window.getComputedStyle(el);
                    if (computedStyle.position === 'fixed' || 
                        computedStyle.position === 'absolute') {
                        el.style.display = 'none';
                        console.log('🚫 隐藏连接错误提示:', el.textContent.substring(0, 50));
                    }
                }
            });
            
            // 禁用外部统计脚本的错误提示
            window.addEventListener('error', function(e) {
                if (e.target && e.target.src && 
                    (e.target.src.includes('busuanzi') || 
                     e.target.src.includes('analytics') ||
                     e.target.src.includes('track'))) {
                    e.preventDefault();
                    e.stopPropagation();
                    console.log('🚫 静态模式：已忽略外部统计脚本加载错误');
                    return false;
                }
            }, true);
        }, 100);
    })();
    
    // 覆盖fetch API，使其支持静态数据
    if (window.STATIC_MODE) {
        const originalFetch = window.fetch;
        window.fetch = function(url, options) {
            // API路径映射到静态数据
            const apiMap = {
                '/api/team': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.team_members || [])}),
                '/api/papers': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.papers || [])}),
                '/api/frontend/papers': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.frontend_papers || [])}),
                '/api/algorithms': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.algorithms || [])}),
                '/api/algorithm-awards': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.algorithm_awards || [])}),
                '/api/frontend/algorithm-awards': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.algorithm_awards || [])}),
                '/api/frontend/innovation-projects': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.innovation_projects || [])}),
                '/api/advisors': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.advisors || [])}),
                '/api/frontend/advisors': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.advisors || [])}),
                '/api/frontend/activities': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.activities || [])}),
                '/api/innovation/stats': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.innovation_stats || {})}),
                '/api/innovation/carousel': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.innovation_carousel || [])}),
                '/api/innovation/achievements': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.achievements || [])}),
                '/api/innovation/training-projects': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.training_projects || [])}),
                '/api/innovation/intellectual-properties': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.intellectual_properties || [])}),
                '/api/innovation/enterprise-cooperations': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.enterprise_cooperations || [])}),
                '/api/research': () => {
                    const researchDataRaw = window.STATIC_DATA.research_data || {};
                    // 保持原始API响应格式，包含data和pagination信息
                    return Promise.resolve({ok: true, json: () => Promise.resolve(researchDataRaw)});
                },
                '/api/research/categories': () => {
                    const categoriesData = window.STATIC_DATA.research_categories || {};
                    // 保持原始API响应格式：{data: [...], success: true}
                    return Promise.resolve({ok: true, json: () => Promise.resolve(categoriesData)});
                },
                '/api/grades': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.grades || [])}),
                '/api/research-areas': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.research_areas || [])}),
                // 添加项目概览API端点
                '/api/frontend/project-overview': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.project_overview || [])}),
                // 添加科创页面缺失的API端点
                '/api/innovation/frontend/stats': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.innovation_stats || {})}),
                '/api/innovation/frontend/achievements': () => {
                    const achievementsData = window.STATIC_DATA.achievements || [];
                    // 按type分组数据，符合前端期望的数据结构
                    const groupedData = {
                        awards: achievementsData.filter(item => item.type === 'award'),
                        patents: achievementsData.filter(item => item.type === 'patent')
                    };
                    return Promise.resolve({ok: true, json: () => Promise.resolve(groupedData)});
                },
                '/api/innovation/frontend/carousel': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.innovation_carousel || [])}),
                '/api/innovation/frontend/training-projects': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.training_projects || [])}),
                '/api/innovation/frontend/intellectual-properties': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.intellectual_properties || [])}),
                '/api/innovation/frontend/enterprise-cooperations': () => Promise.resolve({ok: true, json: () => Promise.resolve(window.STATIC_DATA.enterprise_cooperations || [])}),
                // 通知相关API端点
                '/api/notifications': () => {
                    // 使用有序数组而不是对象值，保持正确的排序
                    const notifications = window.STATIC_DATA.notifications_ordered || [];
                    console.log('🔄 静态模式API调用 /api/notifications:', notifications.length, '条通知（保持排序）');
                    return Promise.resolve({ok: true, json: () => Promise.resolve(notifications)});
                }
            };
            
                            // 处理带参数的API请求
            if (typeof url === 'string') {
                // 处理algorithm-awards API的查询参数（时间戳等）
                if (url.startsWith('/api/frontend/algorithm-awards?') || url.startsWith('/api/algorithm-awards?')) {
                    console.log('🔄 静态模式API调用 (algorithm-awards):', url);
                    const awards = window.STATIC_DATA.algorithm_awards || [];
                    console.log('🏆 返回algorithm_awards数据:', awards.length, '条记录');
                    return Promise.resolve({ok: true, json: () => Promise.resolve(awards)});
                }
                
                // 处理algorithms API的查询参数（时间戳等）
                if (url.startsWith('/api/frontend/algorithms?') || url.startsWith('/api/algorithms?')) {
                    console.log('🔄 静态模式API调用 (algorithms):', url);
                    const algorithms = window.STATIC_DATA.algorithms || [];
                    console.log('🧮 返回algorithms数据:', algorithms.length, '条记录');
                    return Promise.resolve({ok: true, json: () => Promise.resolve(algorithms)});
                }
                
                // 处理research API的查询参数
                if (url.startsWith('/api/research?') || url === '/api/research') {
                    console.log('🔄 静态模式API调用 (带参数):', url);
                    // 解析查询参数
                    const urlObj = new URL(url, 'http://localhost');
                    const category = urlObj.searchParams.get('category');
                    const page = parseInt(urlObj.searchParams.get('page')) || 1;
                    const perPage = parseInt(urlObj.searchParams.get('per_page')) || 6;
                    
                    // 修复数据结构 - 正确提取嵌套的data数组
                    let researchDataRaw = window.STATIC_DATA.research_data || {};
                    let data = [];
                    
                    if (Array.isArray(researchDataRaw)) {
                        data = researchDataRaw;
                    } else if (researchDataRaw.data && Array.isArray(researchDataRaw.data)) {
                        data = researchDataRaw.data;
                    }
                    
                    console.log('🔍 原始研究数据:', researchDataRaw);
                    console.log('🔍 提取的数据数组:', data, '长度:', data.length);
                    
                    // 按分类过滤
                    if (category && category !== 'all') {
                        data = data.filter(item => item.category === category);
                        console.log('🔍 按分类过滤后:', category, '数据长度:', data.length);
                    }
                    
                    // 分页处理
                    const startIndex = (page - 1) * perPage;
                    const endIndex = startIndex + perPage;
                    const paginatedData = data.slice(startIndex, endIndex);
                    
                    console.log('🔍 分页结果:', `第${page}页`, '从', startIndex, '到', endIndex, '共', paginatedData.length, '条');
                    
                    return Promise.resolve({
                        ok: true, 
                        json: () => Promise.resolve({
                            data: paginatedData,
                            pagination: {
                                page: page,
                                per_page: perPage,
                                total: data.length,
                                total_pages: Math.ceil(data.length / perPage)
                            },
                            success: true
                        })
                    });
                }
                
                // 检查是否是简单API请求
                if (apiMap[url]) {
                    console.log('🔄 静态模式API调用:', url);
                    return apiMap[url]();
                }
            }
            
            // 其他请求使用原版fetch
            return originalFetch(url, options);
        };
    }
    </script>
        '''
        
        # 在</head>前插入WebSocket覆盖脚本
        html_content = html_content.replace('</head>', websocket_override + '\n</head>')
        
        return html_content
    
    def _fix_asset_paths_carefully(self, html_content: str, route: str = None) -> str:
        """谨慎修复资源路径，处理各种路径格式，确保GitHub Pages部署正常"""
        # 判断是否为通知详情页面
        is_notification_detail = route and route.startswith('/notification/')
        prefix = "../" if is_notification_detail else "./"
        
        # 1. 修复HTML标签中的静态资源路径
        path_patterns = [
            # 标准的/static/路径 - 更精确的匹配
            (r'src="/static/([^"]*)"', f'src="{prefix}\\1"'),
            (r'href="/static/([^"]*)"', f'href="{prefix}\\1"'),
            
            # 绝对路径格式（如 /D:/static/ 或 C:\static\）
            (r'src="[A-Za-z]:[/\\][^"]*[/\\]static[/\\]([^"]*)"', f'src="{prefix}\\1"'),
            (r'href="[A-Za-z]:[/\\][^"]*[/\\]static[/\\]([^"]*)"', f'href="{prefix}\\1"'),
            
            # 处理包含完整路径的static引用（跳过外部链接和含 ${...} 的JS模板字符串）
            (r'src="(?!https?://|//)[^"$]*[/\\]static[/\\]([^"$]*)"', f'src="{prefix}\\1"'),
            (r'href="(?!https?://|//)[^"$]*[/\\]static[/\\]([^"$]*)"', f'href="{prefix}\\1"'),
        ]
        
        for pattern, replacement in path_patterns:
            html_content = re.sub(pattern, replacement, html_content, flags=re.IGNORECASE)
        
        # 2. 特别处理本地CSS和JS文件（确保路径正确）
        # 修复highlight.css和highlight.js
        html_content = re.sub(r'href="[^"]*highlight\.css"', f'href="{prefix}highlight.css"', html_content)
        html_content = re.sub(r'src="[^"]*highlight\.js"', f'src="{prefix}highlight.js"', html_content)
        
        # 修复其他本地CSS和JS文件
        # （跳过 http(s):// 和 // 开头的外部CDN链接，否则会被误改成不存在的本地文件）
        html_content = re.sub(r'href="(?!https?://|//)[^"]*/(css/[^"]*)"', f'href="{prefix}\\1"', html_content)
        html_content = re.sub(r'src="(?!https?://|//)[^"]*/(js/[^"]*)"', f'src="{prefix}\\1"', html_content)
        html_content = re.sub(r'src="[^"]*socket-client\.js"', f'src="{prefix}socket-client.js"', html_content)
        
        # 3. 修复预加载资源路径
        html_content = re.sub(r'<link[^>]+rel="preload"[^>]+href="[^"]*(/static/[^"]*)"', 
                            lambda m: m.group(0).replace(m.group(1), prefix + m.group(1).replace('/static/', '')), 
                            html_content)
        
        # 4. 修复JavaScript中的静态路径引用
        if is_notification_detail:
            # 对于通知详情页面，修复JavaScript中的路径引用
            html_content = re.sub(r"'/static/([^']*)'", f"'{prefix}\\1'", html_content)
            html_content = re.sub(r'"/static/([^"]*)"', f'"{prefix}\\1"', html_content)
            html_content = re.sub(r"`/static/([^`]*)`", f"`{prefix}\\1`", html_content)
        else:
            html_content = re.sub(r"'/static/([^']*)'", f"'{prefix}\\1'", html_content)
            html_content = re.sub(r'"/static/([^"]*)"', f'"{prefix}\\1"', html_content)
            html_content = re.sub(r"`/static/([^`]*)`", f"`{prefix}\\1`", html_content)
        
        # 5. 修复CSS内联样式中的背景图片路径
        css_bg_pattern = r'background-image:\s*url\([\'"]?/static/([^\'")]*)[\'"]?\)'
        html_content = re.sub(css_bg_pattern, f'background-image: url("{prefix}\\1")', html_content)
        
        css_bg_pattern2 = r'background:\s*url\([\'"]?/static/([^\'")]*)[\'"]?\)'
        html_content = re.sub(css_bg_pattern2, f'background: url("{prefix}\\1")', html_content)
        
        # 6. 修复路径问题，特别保护外部CDN链接
        # 首先标记和保护外部HTTPS链接
        external_placeholders = {}
        placeholder_counter = 0
        
        # 查找所有外部HTTPS链接并保护
        external_pattern = r'(href|src)="(https?://[^"]*)"'
        def protect_external(match):
            nonlocal placeholder_counter
            attr = match.group(1)
            url = match.group(2)
            placeholder = f"EXTERNAL_LINK_{placeholder_counter}"
            external_placeholders[placeholder] = url
            placeholder_counter += 1
            return f'{attr}="{placeholder}"'
        
        html_content = re.sub(external_pattern, protect_external, html_content)
        
        # 现在可以安全地修复双斜杠问题（不会影响外部链接）
        # 保留 JS 模板字符串里的 https:// 以及 // 开头的协议相对链接
        html_content = re.sub(r'(src|href)="([^"]+)(?<!:)//', r'\1="\2/', html_content)
        
        # 恢复外部链接
        for placeholder, url in external_placeholders.items():
            html_content = html_content.replace(f'"{placeholder}"', f'"{url}"')
        
        # 7. 特别处理博客卡片中的图片路径（card_style中的imageUrl）
        html_content = self._fix_card_style_image_paths(html_content, is_notification_detail)
        
        # 8. 修复FontAwesome和其他字体图标的CDN链接（确保外部资源正常加载）
        html_content = self._ensure_external_resources(html_content)
        
        # 9. 最终验证关键外部资源链接
        html_content = self._validate_external_links(html_content)
        
        return html_content
    
    def _ensure_external_resources(self, html_content: str) -> str:
        """确保外部资源（如FontAwesome、Tailwind CSS等）正常加载"""
        # 修复所有外部CDN链接，确保协议正确
        external_fixes = [
            # 修复缺失的协议部分 
            (r'https?:([^/])', r'https://\1'),
            (r'href="https:/([^/])', r'href="https://\1'),
            (r'src="https:/([^/])', r'src="https://\1'),
            
            # 特别修复常见的CDN链接
            (r'https:/cdn\.tailwindcss\.com', r'https://cdn.tailwindcss.com'),
            (r'https:/fonts\.googleapis\.com', r'https://fonts.googleapis.com'),
            (r'https:/cdnjs\.cloudflare\.com', r'https://cdnjs.cloudflare.com'),
            (r'https:/cdn\.jsdelivr\.net', r'https://cdn.jsdelivr.net'),
            (r'https:/unpkg\.com', r'https://unpkg.com'),
        ]
        
        for pattern, replacement in external_fixes:
            original = html_content
            html_content = re.sub(pattern, replacement, html_content)
            if html_content != original:
                logger.info(f"  🔧 修复外部链接: {pattern[:30]}...")
        
        # 如果页面中包含FontAwesome图标但没有相应的CSS链接，添加CDN链接
        if 'fa fa-' in html_content or 'fas fa-' in html_content or 'far fa-' in html_content:
            # 检查是否已经有FontAwesome的链接
            if 'font-awesome' not in html_content and 'fontawesome' not in html_content:
                # 添加FontAwesome CDN链接
                fa_link = '''    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" integrity="sha512-iecdLmaskl7CVkqkXNQ/ZH/XLlvWZOJyj7Yy7tcenmpD1ypASozpmT/E0iPtmFIB46ZmdtAc9eNBvH0H/ZpiBw==" crossorigin="anonymous" referrerpolicy="no-referrer">'''
                
                # 在</head>标签前插入
                html_content = html_content.replace('</head>', fa_link + '\n</head>')
                logger.info("  ✅ 添加FontAwesome CDN链接以确保图标正常显示")
        
        # 确保Bootstrap图标也能正常加载
        if 'bi-' in html_content and 'bootstrap-icons' not in html_content:
            bi_link = '''    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css">'''
            html_content = html_content.replace('</head>', bi_link + '\n</head>')
            logger.info("  ✅ 添加Bootstrap Icons CDN链接")
        
        return html_content
    
    def _validate_external_links(self, html_content: str) -> str:
        """验证并修复关键的外部资源链接"""
        # 关键的外部资源检查列表
        critical_resources = [
            ('Tailwind CSS', r'cdn\.tailwindcss\.com'),
            ('FontAwesome', r'cdnjs\.cloudflare\.com.*font-awesome'),
            ('Google Fonts', r'fonts\.googleapis\.com'),
            ('Socket.IO', r'cdnjs\.cloudflare\.com.*socket\.io'),
        ]
        
        for resource_name, pattern in critical_resources:
            # 查找该资源的所有引用
            matches = re.findall(rf'(href|src)="([^"]*{pattern}[^"]*)"', html_content, re.IGNORECASE)
            
            for attr, url in matches:
                # 检查URL是否正确格式化
                if not url.startswith('https://'):
                    # 修复不完整的URL
                    if url.startswith('https:/'):
                        fixed_url = url.replace('https:/', 'https://')
                        html_content = html_content.replace(f'{attr}="{url}"', f'{attr}="{fixed_url}"')
                        logger.info(f"  🔧 修复{resource_name}链接: {url} -> {fixed_url}")
                    elif not url.startswith('http'):
                        # 添加协议
                        fixed_url = f"https://{url}"
                        html_content = html_content.replace(f'{attr}="{url}"', f'{attr}="{fixed_url}"')
                        logger.info(f"  🔧 添加协议到{resource_name}链接: {url} -> {fixed_url}")
                else:
                    logger.debug(f"  ✅ {resource_name}链接正常: {url}")
        
        return html_content
    
    def _fix_card_style_image_paths(self, html_content: str, is_notification_detail: bool = False) -> str:
        """修复博客卡片样式中的图片路径"""
        prefix = "../" if is_notification_detail else "./"
        
        # 查找并替换card_style中的图片路径
        def replace_image_url(match):
            full_match = match.group(0)
            image_path = match.group(1)
            
            # 处理各种路径格式并转换为正确的相对路径
            if image_path.startswith('/static/uploads/'):
                # /static/uploads/xxx -> ./uploads/xxx 或 ../uploads/xxx
                new_path = prefix + 'uploads/' + image_path[len('/static/uploads/'):]
            elif image_path.startswith('./uploads/'):
                # ./uploads/xxx -> ./uploads/xxx 或 ../uploads/xxx
                new_path = prefix + 'uploads/' + image_path[len('./uploads/'):]
            elif image_path.startswith('uploads/'):
                # uploads/xxx -> ./uploads/xxx 或 ../uploads/xxx
                new_path = prefix + image_path
            else:
                # 其他格式，尝试提取uploads后的路径
                uploads_index = image_path.find('uploads/')
                if uploads_index >= 0:
                    new_path = prefix + image_path[uploads_index:]
                else:
                    new_path = prefix + image_path.lstrip('./')
                
            return full_match.replace(image_path, new_path)
        
        # 修复各种格式的图片路径引用
        
        # 1. 修复JSON字符串中的imageUrl路径 - 处理各种格式
        # 最重要：处理/static/uploads/路径的JSON转义格式
        html_content = re.sub(r'\\"imageUrl\\":\\"/static/uploads/([^"]*)\\"', 
                            lambda m: f'\\"imageUrl\\":\\"{prefix}uploads/{m.group(1)}\\"', 
                            html_content)
        
        # 2. 标准JSON格式的/static/uploads/路径
        html_content = re.sub(r'"imageUrl":"/static/uploads/([^"]*)"', 
                            lambda m: f'"imageUrl":"{prefix}uploads/{m.group(1)}"', 
                            html_content)
        
        # 3. 修复HTML中的图片src属性
        html_content = re.sub(r'src="/static/uploads/([^"]*)"', 
                            f'src="{prefix}uploads/\\1"', 
                            html_content)
        
        # 4. 修复CSS样式中的背景图片
        html_content = re.sub(r'background-image:\s*url\([\'"]?/static/uploads/([^\'")]*)[\'"]?\)', 
                            f'background-image: url("{prefix}uploads/\\1")', 
                            html_content)
        
        # 6. 修复JSON转义格式路径
        html_content = re.sub(r'\\"imageUrl\\":\\"(\./uploads/[^"]*)\\"', replace_image_url, html_content)
        html_content = re.sub(r'\\"imageUrl\\":\\"(uploads/[^"]*)\\"', replace_image_url, html_content)
        
        # 7. 修复标准JSON格式路径  
        html_content = re.sub(r'"imageUrl":"(\./uploads/[^"]*)"', replace_image_url, html_content)
        html_content = re.sub(r'"imageUrl":"(uploads/[^"]*)"', replace_image_url, html_content)
        
        # 8. 修复任何包含uploads的imageUrl路径
        html_content = re.sub(r'"imageUrl":"([^"]*uploads/[^"]*)"', replace_image_url, html_content)
        
        # 9. 修复JavaScript模板字符串中的图片路径
        html_content = re.sub(r'\$\{[^}]*\}/static/uploads/([^\'"`]*)', 
                            f'{prefix}uploads/\\1', 
                            html_content)
        
        # 10. 修复CSS url()函数中的uploads路径引用
        html_content = re.sub(r"url\('([^']*uploads/[^']*)'\)", 
                            lambda m: f"url('{prefix}{m.group(1).lstrip('./')}')", html_content)
        
        html_content = re.sub(r"background:\s*url\('([^']*uploads/[^']*)'\)", 
                            lambda m: f"background: url('{prefix}{m.group(1).lstrip('./')}')", html_content)
        
        return html_content
    
    def _remove_hardcoded_data(self, html_content: str, route: str) -> str:
        """移除硬编码数据，确保使用数据库数据"""
        if route == '/algorithm':
            # 移除algorithm页面中硬编码的award-card内容
            # 保留容器结构，但清空内容，让JavaScript动态填充
            
            # 查找awards-grid容器内的硬编码award-card
            # 匹配从awards-grid开始到其结束标签前的所有硬编码内容
            awards_grid_pattern = r'(<div class="awards-grid" id="awardsGrid">)(.*?)(</div>\s*\n\s*<!-- 翻页控制 -->)'
            
            def replace_awards_grid(match):
                grid_start = match.group(1)
                # grid_content = match.group(2)  # 硬编码内容，将被移除
                pagination_start = match.group(3)
                
                # 只保留容器结构，移除所有硬编码的award-card
                new_content = '\n                <!-- 获奖数据将通过JavaScript动态加载，使用数据库数据 -->\n            '
                
                logger.info("🗑️ 移除algorithm页面硬编码的竞赛获奖数据，使用数据库数据")
                
                return grid_start + new_content + pagination_start
            
            html_content = re.sub(awards_grid_pattern, replace_awards_grid, html_content, flags=re.DOTALL)
            
            # 重要：保留算法研究模块的静态内容，不移除
            # algorithms-content 中的 competition-content, deep-learning-content, data-structures-content
            # 这些是原始模板中的硬编码内容，需要在静态网站中保留显示
            logger.info("✅ 保留algorithm页面算法研究模块的静态硬编码内容（深度学习、数据结构、竞赛算法）")
        
        return html_content
    
    def _add_static_data_support(self, html_content: str) -> str:
        """添加静态数据支持，渐进式增强原有功能"""
        # 静态增强脚本 - 不破坏原有代码，只做增强
        enhancement_script = '''
    <script>
    // 静态数据增强器 - 完美复刻模式
    document.addEventListener('DOMContentLoaded', function() {
        if (!window.STATIC_MODE) return; // 只在静态模式下运行
        
        console.log('🎨 启动静态数据增强器...');
        
        // 等待原版脚本执行完成后再增强
        setTimeout(function() {
            // 检查并增强原版的数据加载函数
            if (typeof window.loadTeamMembers === 'function') {
                const original = window.loadTeamMembers;
                window.loadTeamMembers = function() {
                    console.log('📊 静态模式：使用本地团队数据');
                    // 调用原版函数，数据会通过被覆盖的fetch获取
                    return original.apply(this, arguments);
                };
            }
            
            if (typeof window.loadPapers === 'function') {
                const original = window.loadPapers;
                window.loadPapers = function() {
                    console.log('📊 静态模式：使用本地论文数据');
                    return original.apply(this, arguments);
                };
            }
            
            if (typeof window.loadInnovationProjects === 'function') {
                const original = window.loadInnovationProjects;
                window.loadInnovationProjects = function() {
                    console.log('📊 静态模式：使用本地科创数据');
                    return original.apply(this, arguments);
                };
            }
            
            if (typeof window.loadActivities === 'function') {
                const original = window.loadActivities;
                window.loadActivities = function() {
                    console.log('📊 静态模式：使用本地活动数据');
                    return original.apply(this, arguments);
                };
            }
            
            if (typeof window.loadAlgorithms === 'function') {
                const original = window.loadAlgorithms;
                window.loadAlgorithms = function() {
                    console.log('📊 静态模式：使用本地算法数据');
                    return original.apply(this, arguments);
                };
            }
            
            // 手动触发原版的数据加载函数（如果存在）
            setTimeout(function() {
                if (typeof window.loadTeamMembers === 'function') window.loadTeamMembers();
                if (typeof window.loadTeamLeaders === 'function') window.loadTeamLeaders();
                if (typeof window.loadPapers === 'function') window.loadPapers();
                if (typeof window.loadInnovationProjects === 'function') window.loadInnovationProjects();
                if (typeof window.loadActivities === 'function') window.loadActivities();
                // 跳过 loadAlgorithms，保留algorithm页面的原始静态内容
                // if (typeof window.loadAlgorithms === 'function') window.loadAlgorithms();
                if (typeof window.loadInnovationData === 'function') window.loadInnovationData();
                
                console.log('✅ 静态数据增强完成，algorithm页面保留原始静态内容');
            }, 500);
            
        }, 100);
    });
    </script>
        '''
        
        # 在</body>前插入增强脚本
        html_content = html_content.replace('</body>', enhancement_script + '\n</body>')
        
        return html_content
    
    def _replace_dynamic_loading_with_static(self, html_content: str) -> str:
        """替换动态加载代码为静态数据渲染"""
        
        # 静态数据渲染脚本
        static_render_script = '''
        <script>
        // 静态数据渲染器
        window.StaticRenderer = {
            // 渲染团队成员
            renderTeamMembers: function(containerId, limit = null) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const teamData = window.STATIC_DATA.team_members || [];
                let allMembers = [];
                
                // 处理年级分组数据
                if (Array.isArray(teamData)) {
                    teamData.forEach(grade => {
                        if (grade.members && Array.isArray(grade.members)) {
                            grade.members.forEach(member => {
                                allMembers.push({
                                    ...member,
                                    grade: grade.grade || '未知年级'
                                });
                            });
                        }
                    });
                }
                
                // 按order_index排序
                allMembers.sort((a, b) => (a.order_index || 0) - (b.order_index || 0));
                
                // 限制数量
                if (limit) {
                    allMembers = allMembers.slice(0, limit);
                }
                
                if (allMembers.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无团队成员数据</p></div>';
                    return;
                }
                
                const membersHtml = allMembers.map(member => `
                    <div class="card-3d relative overflow-hidden bg-dark-light rounded-xl p-5 text-center hover:bg-gray-custom transition-colors group w-full max-w-xs mx-auto">
                        <div class="w-28 h-28 rounded-full overflow-hidden mx-auto mb-4 border-2 border-transparent group-hover:border-primary transition-colors">
                            <img src="${member.img || member.image_url || 'https://picsum.photos/200/200?random=' + Math.floor(Math.random() * 100)}" 
                                 alt="${member.name || '未知成员'}" 
                                 class="w-full h-full object-cover" 
                                 loading="lazy">
                        </div>
                        <h5 class="font-semibold text-white">${member.name || '未知成员'}</h5>
                        <p class="text-sm text-secondary">${member.position || member.role || '成员'}</p>
                        ${member.grade ? `<p class="text-xs text-gray-400 mt-1">${member.grade}</p>` : ''}
                        ${member.desc ? `<p class="text-xs text-gray-400 mt-2 line-clamp-2" title="${member.desc}">${member.desc.length > 50 ? member.desc.substring(0, 50) + '...' : member.desc}</p>` : ''}
                    </div>
                `).join('');
                
                container.innerHTML = membersHtml;
            },
            
            // 渲染指导老师
            renderAdvisors: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const advisors = window.STATIC_DATA.advisors || [];
                
                if (advisors.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无指导老师数据</p></div>';
                    return;
                }
                
                const advisorsHtml = advisors.map(advisor => `
                    <div class="card-3d relative overflow-hidden bg-dark-light rounded-xl p-5 text-center hover:bg-gray-custom transition-colors group w-full max-w-sm mx-auto">
                        <div class="flex justify-center mb-6">
                            <div class="w-40 h-40 rounded-full overflow-hidden border-4 border-transparent group-hover:border-primary transition-colors">
                                <img src="${advisor.image_url || 'https://picsum.photos/300/300?random=' + Math.floor(Math.random() * 100)}" alt="${advisor.name}" class="w-full h-full object-cover">
                            </div>
                        </div>
                        <h4 class="text-xl font-bold text-center mb-1">${advisor.name}</h4>
                        <p class="text-secondary text-center mb-4">${advisor.position}</p>
                        <p class="text-gray-400 text-center text-sm">${advisor.description || '暂无研究方向'}</p>
                        <div class="flex justify-center mt-6 space-x-4">
                            ${advisor.email ? `<a href="mailto:${advisor.email}" class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center hover:bg-primary transition-colors"><i class="fa fa-envelope-o"></i></a>` : ''}
                            ${advisor.google_scholar ? `<a href="${advisor.google_scholar}" target="_blank" class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center hover:bg-primary transition-colors"><i class="fa fa-google"></i></a>` : ''}
                            ${advisor.github ? `<a href="${advisor.github}" target="_blank" class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center hover:bg-primary transition-colors"><i class="fa fa-github"></i></a>` : ''}
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = advisorsHtml;
            },
            
            // 渲染论文
            renderPapers: function(containerId, limit = null) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                let papers = window.STATIC_DATA.frontend_papers || window.STATIC_DATA.papers || [];
                
                if (limit) {
                    papers = papers.slice(0, limit);
                }
                
                if (papers.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无论文数据</p></div>';
                    return;
                }
                
                const papersHtml = papers.map(paper => `
                    <div class="bg-dark rounded-xl overflow-hidden group hover:shadow-lg hover:shadow-primary/20 transition-all duration-300 transform hover:-translate-y-2">
                        <div class="h-48 bg-gray-custom flex items-center justify-center p-6 relative overflow-hidden">
                            <div class="text-center relative z-10">
                                <i class="fa fa-file-text-o text-6xl text-primary/70 group-hover:text-primary transition-colors"></i>
                                <p class="mt-4 text-gray-400">${paper.journal || '暂无期刊信息'}</p>
                            </div>
                            <div class="absolute inset-0 bg-gradient-to-br from-primary/10 to-secondary/10 opacity-0 group-hover:opacity-100 transition-opacity"></div>
                        </div>
                        <div class="p-6">
                            <div class="flex items-center gap-2 mb-3">
                                <span class="inline-block px-3 py-1 bg-primary/20 text-primary text-xs rounded-full">${paper.year || '未知年份'}</span>
                                ${paper.pdf_url ? '<span class="inline-block px-2 py-1 bg-green-500/20 text-green-400 text-xs rounded-full">📄 PDF</span>' : ''}
                                ${paper.code_url ? '<span class="inline-block px-2 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-full">💻 代码</span>' : ''}
                            </div>
                            <h4 class="text-xl font-semibold mb-3 group-hover:text-primary transition-colors line-clamp-2">${paper.title || '未命名论文'}</h4>
                            <div class="flex justify-between items-center">
                                <p class="text-sm text-gray-500 truncate flex-1 mr-2">${(paper.authors || []).join(', ') || '未知作者'}</p>
                                <a href="paper.html" class="text-secondary hover:text-white transition-colors flex-shrink-0">查看详情 →</a>
                            </div>
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = papersHtml;
            },
            
            // 渲染科创项目
            renderInnovationProjects: function(containerId, limit = null) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                let projects = window.STATIC_DATA.innovation_projects || [];
                
                if (limit) {
                    projects = projects.slice(0, limit);
                }
                
                if (projects.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无科创项目数据</p></div>';
                    return;
                }
                
                const projectsHtml = projects.map(project => `
                    <div class="bg-dark rounded-xl overflow-hidden group">
                        <div class="h-40 overflow-hidden">
                            <img src="${project.image_url || 'https://picsum.photos/400/300?random=' + Math.floor(Math.random() * 100)}" 
                                 alt="${project.title}" 
                                 class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500">
                        </div>
                        <div class="p-5">
                            <h5 class="text-lg font-semibold mb-2">${project.title}</h5>
                            <p class="text-gray-400 text-sm mb-3">${project.description}</p>
                            ${project.detail_url ? `<a href="${project.detail_url}" class="text-sm text-secondary hover:text-white transition-colors">查看详情 →</a>` : ''}
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = projectsHtml;
            },
            
            // 渲染活动
            renderActivities: function(containerId, limit = null) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                let activities = window.STATIC_DATA.activities || [];
                
                if (limit) {
                    activities = activities.slice(0, limit);
                }
                
                if (activities.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无活动数据</p></div>';
                    return;
                }
                
                const activitiesHtml = activities.map(activity => `
                    <div class="timeline-item">
                        <div class="timeline-date">${activity.formatted_date || '未知日期'}</div>
                        <h3 class="timeline-title">${activity.title || '未命名活动'}</h3>
                        <p class="timeline-desc">${activity.excerpt || '暂无描述'}</p>
                    </div>
                `).join('');
                
                container.innerHTML = activitiesHtml;
            },
            
            // 渲染所有团队成员（团队页面用）
            renderAllTeamMembers: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const teamData = window.STATIC_DATA.team_members || [];
                let html = '';
                
                teamData.forEach(gradeGroup => {
                    if (gradeGroup.members && gradeGroup.members.length > 0) {
                        // 按order_index排序
                        const sortedMembers = gradeGroup.members.sort((a, b) => (a.order_index || 0) - (b.order_index || 0));
                        
                        html += `
                            <div class="mb-12">
                                <h3 class="text-2xl font-bold mb-8 text-center text-primary">${gradeGroup.grade}</h3>
                                <div class="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
                                    ${sortedMembers.map(member => `
                                        <div class="card-3d relative overflow-hidden bg-dark-light rounded-xl p-5 text-center hover:bg-gray-custom transition-colors group">
                                            <div class="w-32 h-32 rounded-full overflow-hidden mx-auto mb-4 border-2 border-transparent group-hover:border-primary transition-colors">
                                                <img src="${member.img || member.image_url || 'https://picsum.photos/200/200?random=' + Math.floor(Math.random() * 100)}" 
                                                     alt="${member.name || '未知成员'}" 
                                                     class="w-full h-full object-cover">
                                            </div>
                                            <h5 class="font-semibold text-white mb-2">${member.name || '未知成员'}</h5>
                                            <p class="text-sm text-secondary mb-2">${member.position || member.role || '成员'}</p>
                                            ${member.desc ? `<p class="text-xs text-gray-400 mb-4">${member.desc}</p>` : ''}
                                            <div class="flex justify-center space-x-2">
                                                ${member.email ? `<a href="mailto:${member.email}" class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center hover:bg-primary transition-colors text-xs"><i class="fa fa-envelope"></i></a>` : ''}
                                                ${member.qq ? `<span class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center text-xs" title="QQ: ${member.qq}"><i class="fa fa-qq"></i></span>` : ''}
                                                ${member.wechat ? `<span class="w-8 h-8 rounded-full bg-gray-custom flex items-center justify-center text-xs" title="微信: ${member.wechat}"><i class="fa fa-wechat"></i></span>` : ''}
                                            </div>
                                        </div>
                                    `).join('')}
                                </div>
                            </div>
                        `;
                    }
                });
                
                if (html === '') {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无团队成员数据</p></div>';
                } else {
                    container.innerHTML = html;
                }
            },
            
            // 渲染所有论文（论文页面用）
            renderAllPapers: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const papers = window.STATIC_DATA.papers || [];
                
                if (papers.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无论文数据</p></div>';
                    return;
                }
                
                const papersHtml = papers.map(paper => `
                    <div class="bg-dark rounded-xl overflow-hidden hover:shadow-lg hover:shadow-primary/20 transition-all duration-300 transform hover:-translate-y-2">
                        <div class="p-6">
                            <div class="flex items-start justify-between mb-4">
                                <div class="flex items-center gap-2">
                                    <span class="inline-block px-3 py-1 bg-primary/20 text-primary text-xs rounded-full">${paper.year || '未知年份'}</span>
                                    ${paper.pdf_url ? '<span class="inline-block px-2 py-1 bg-green-500/20 text-green-400 text-xs rounded-full">📄 PDF</span>' : ''}
                                    ${paper.code_url ? '<span class="inline-block px-2 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-full">💻 代码</span>' : ''}
                                </div>
                                ${paper.citation_count ? `<span class="text-xs text-gray-400">引用: ${paper.citation_count}</span>` : ''}
                            </div>
                            <h4 class="text-xl font-semibold mb-3 hover:text-primary transition-colors">${paper.title || '未命名论文'}</h4>
                            <p class="text-sm text-gray-500 mb-3">${(paper.authors || []).join(', ') || '未知作者'}</p>
                            <p class="text-sm text-gray-400 mb-4">${paper.journal || '未知期刊'}</p>
                            ${paper.abstract ? `<p class="text-sm text-gray-300 mb-4 line-clamp-3">${paper.abstract}</p>` : ''}
                            <div class="flex justify-between items-center">
                                <div class="flex gap-2">
                                    ${paper.pdf_url ? `<a href="${paper.pdf_url}" target="_blank" class="px-3 py-1 bg-primary text-white text-xs rounded-full hover:bg-primary/80 transition-colors">查看PDF</a>` : ''}
                                    ${paper.code_url ? `<a href="${paper.code_url}" target="_blank" class="px-3 py-1 bg-secondary text-dark text-xs rounded-full hover:bg-secondary/80 transition-colors">查看代码</a>` : ''}
                                </div>
                            </div>
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = `<div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">${papersHtml}</div>`;
            },
            
            // 渲染所有科创项目（科创页面用）
            renderAllInnovation: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const projects = window.STATIC_DATA.innovation_projects || [];
                
                if (projects.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无科创项目数据</p></div>';
                    return;
                }
                
                const projectsHtml = projects.map(project => `
                    <div class="bg-dark rounded-xl overflow-hidden group hover:shadow-lg hover:shadow-primary/20 transition-all duration-300">
                        <div class="h-48 overflow-hidden">
                            <img src="${project.image_url || 'https://picsum.photos/600/400?random=' + Math.floor(Math.random() * 100)}" 
                                 alt="${project.title}" 
                                 class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500">
                        </div>
                        <div class="p-6">
                            <div class="flex items-center gap-2 mb-3">
                                <span class="inline-block px-3 py-1 bg-accent/20 text-accent text-xs rounded-full">${project.category || '项目'}</span>
                                ${project.status ? `<span class="inline-block px-2 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-full">${project.status}</span>` : ''}
                            </div>
                            <h4 class="text-xl font-semibold mb-3 group-hover:text-primary transition-colors">${project.title}</h4>
                            <p class="text-gray-300 mb-4">${project.description}</p>
                            ${project.tags ? `
                                <div class="flex flex-wrap gap-2 mb-4">
                                    ${project.tags.split(',').map(tag => `<span class="px-2 py-1 bg-gray-custom rounded-full text-xs">${tag.trim()}</span>`).join('')}
                                </div>
                            ` : ''}
                            <div class="flex justify-between items-center">
                                <div class="text-sm text-gray-400">
                                    ${project.start_date ? `开始时间: ${project.start_date}` : ''}
                                </div>
                                ${project.detail_url ? `<a href="${project.detail_url}" class="text-secondary hover:text-white transition-colors">查看详情 →</a>` : ''}
                            </div>
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = `<div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">${projectsHtml}</div>`;
            },
            
            // 渲染所有活动（动态页面用）
            renderAllActivities: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const activities = window.STATIC_DATA.activities || [];
                
                if (activities.length === 0) {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无活动数据</p></div>';
                    return;
                }
                
                const activitiesHtml = activities.map(activity => `
                    <div class="timeline-item bg-dark rounded-xl p-6 mb-6 hover:shadow-lg hover:shadow-primary/20 transition-all duration-300">
                        <div class="flex items-start gap-4">
                            <div class="flex-shrink-0">
                                <div class="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center">
                                    <i class="fa fa-calendar text-primary"></i>
                                </div>
                            </div>
                            <div class="flex-grow">
                                <div class="flex items-center gap-3 mb-2">
                                    <span class="text-sm text-secondary font-mono">${activity.formatted_date || '未知日期'}</span>
                                    ${activity.category ? `<span class="px-2 py-1 bg-accent/20 text-accent text-xs rounded-full">${activity.category}</span>` : ''}
                                </div>
                                <h3 class="text-xl font-semibold mb-3 text-primary">${activity.title || '未命名活动'}</h3>
                                <p class="text-gray-300 mb-4">${activity.content || activity.excerpt || '暂无描述'}</p>
                                ${activity.participants ? `<p class="text-sm text-gray-400">参与者: ${activity.participants}</p>` : ''}
                            </div>
                        </div>
                    </div>
                `).join('');
                
                container.innerHTML = activitiesHtml;
            },
            
            // 渲染算法数据（算法页面用）
            renderAlgorithms: function(containerId) {
                const container = document.getElementById(containerId);
                if (!container) return;
                
                const algorithms = window.STATIC_DATA.algorithms || [];
                const awards = window.STATIC_DATA.algorithm_awards || [];
                
                let html = '';
                
                // 渲染算法成果
                if (algorithms.length > 0) {
                    html += `
                        <div class="mb-12">
                            <h3 class="text-2xl font-bold mb-8 text-center text-primary">算法成果</h3>
                            <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                                ${algorithms.map(algorithm => `
                                    <div class="bg-dark rounded-xl p-6 hover:shadow-lg hover:shadow-primary/20 transition-all duration-300">
                                        <h4 class="text-lg font-semibold mb-3 text-primary">${algorithm.name || '未命名算法'}</h4>
                                        <p class="text-gray-300 mb-4">${algorithm.description || '暂无描述'}</p>
                                        <div class="flex items-center gap-2 mb-3">
                                            ${algorithm.complexity ? `<span class="px-2 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-full">复杂度: ${algorithm.complexity}</span>` : ''}
                                            ${algorithm.category ? `<span class="px-2 py-1 bg-green-500/20 text-green-400 text-xs rounded-full">${algorithm.category}</span>` : ''}
                                        </div>
                                        ${algorithm.code_url ? `<a href="${algorithm.code_url}" target="_blank" class="text-secondary hover:text-white transition-colors">查看代码 →</a>` : ''}
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    `;
                }
                
                // 渲染竞赛获奖
                if (awards.length > 0) {
                    html += `
                        <div class="mb-12">
                            <h3 class="text-2xl font-bold mb-8 text-center text-accent">竞赛获奖</h3>
                            <div class="grid md:grid-cols-2 gap-6">
                                ${awards.map(award => `
                                    <div class="bg-dark rounded-xl p-6 hover:shadow-lg hover:shadow-accent/20 transition-all duration-300">
                                        <div class="flex items-start gap-4">
                                            <div class="flex-shrink-0">
                                                <div class="w-12 h-12 rounded-full bg-accent/20 flex items-center justify-center">
                                                    <i class="fa fa-trophy text-accent"></i>
                                                </div>
                                            </div>
                                            <div class="flex-grow">
                                                <h4 class="text-lg font-semibold mb-2 text-accent">${award.competition_name || '未知竞赛'}</h4>
                                                <p class="text-secondary mb-2">${award.award_level || '未知奖项'}</p>
                                                <p class="text-sm text-gray-400 mb-2">${award.year || '未知年份'}</p>
                                                <p class="text-gray-300">${award.participants || '参赛者信息暂无'}</p>
                                            </div>
                                        </div>
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    `;
                }
                
                if (html === '') {
                    container.innerHTML = '<div class="text-center py-8"><p class="text-gray-400">暂无算法数据</p></div>';
                } else {
                    container.innerHTML = html;
                }
            }
        };
        
        // 页面加载完成后自动渲染数据
        document.addEventListener('DOMContentLoaded', function() {
            console.log('🎨 开始渲染静态数据...');
            
            // 自动检测页面类型并渲染相应数据
            const currentPath = window.location.pathname;
            
            // 首页数据渲染
            if (document.getElementById('teamMembersContainer')) {
                window.StaticRenderer.renderTeamMembers('teamMembersContainer', 8);
            }
            if (document.getElementById('teamLeadersContainer')) {
                window.StaticRenderer.renderAdvisors('teamLeadersContainer');
            }
            if (document.getElementById('papersContainer')) {
                window.StaticRenderer.renderPapers('papersContainer', 6);
            }
            if (document.getElementById('innovationProjectsContainer')) {
                window.StaticRenderer.renderInnovationProjects('innovationProjectsContainer', 3);
            }
            if (document.getElementById('activitiesContainer')) {
                window.StaticRenderer.renderActivities('activitiesContainer', 5);
            }
            
            // 团队页面数据渲染
            if (currentPath.includes('team') || document.getElementById('allTeamMembersContainer')) {
                if (document.getElementById('allTeamMembersContainer')) {
                    window.StaticRenderer.renderAllTeamMembers('allTeamMembersContainer');
                }
                if (document.getElementById('allAdvisorsContainer')) {
                    window.StaticRenderer.renderAdvisors('allAdvisorsContainer');
                }
            }
            
            // 论文页面数据渲染
            if (currentPath.includes('paper') || document.getElementById('allPapersContainer')) {
                if (document.getElementById('allPapersContainer')) {
                    window.StaticRenderer.renderAllPapers('allPapersContainer');
                }
            }
            
            // 科创页面数据渲染
            if (currentPath.includes('innovation') || document.getElementById('allInnovationContainer')) {
                if (document.getElementById('allInnovationContainer')) {
                    window.StaticRenderer.renderAllInnovation('allInnovationContainer');
                }
            }
            
            // 动态页面数据渲染
            if (currentPath.includes('dynamic') || document.getElementById('allActivitiesContainer')) {
                if (document.getElementById('allActivitiesContainer')) {
                    window.StaticRenderer.renderAllActivities('allActivitiesContainer');
                }
            }
            
            // 算法页面数据渲染 - 跳过，保留原始静态内容
            // algorithm页面的算法研究模块使用原始模板的硬编码内容
            if (currentPath.includes('algorithm') || document.getElementById('algorithmsContainer')) {
                console.log('🎨 算法页面：保留原始静态算法研究内容，跳过动态渲染');
                // 不执行 renderAlgorithms，保持原始模板的硬编码内容
            }
            
            console.log('✅ 静态数据渲染完成');
        });
        </script>
        '''
        
        # 在</body>标签前插入静态渲染脚本
        html_content = html_content.replace('</body>', static_render_script + '\n</body>')
        
        # 移除动态加载相关的函数调用和定义
        # 注意：为了保留algorithm页面的原始静态内容，不移除loadAlgorithms相关代码
        dynamic_patterns = [
            # 函数调用
            r'loadTeamMembers\(\);?',
            r'loadTeamLeaders\(\);?',
            r'loadPapers\(\);?',
            r'loadInnovationProjects\(\);?',
            r'loadActivities\(\);?',
            # r'loadAlgorithms\(\);?',  # 保留算法相关代码
            r'loadInnovationData\(\);?',
            
            # 函数定义 - 更精确的匹配
            r'window\.loadTeamMembers\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            r'window\.loadTeamLeaders\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            r'window\.loadPapers\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            r'window\.loadInnovationProjects\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            r'window\.loadActivities\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            # r'window\.loadAlgorithms\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',  # 保留算法相关代码
            r'window\.loadInnovationData\s*=\s*async\s+function\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};?',
            
            # fetch调用
            r'fetch\s*\(\s*[\'\"]/api/[^\'\"]*[\'\"]\s*\)',
            r'fetch\s*\(\s*[\'\"]/api/[^\'\"]*[\'\"]\s*,\s*\{[^}]*\}\s*\)',
            
            # 实时更新相关
            r'setupRealtimeUpdates\(\);?',
            r'setupPapersRealtimeUpdates\(\);?',
            r'initSocketIO\(\);?',
        ]
        
        for pattern in dynamic_patterns:
            html_content = re.sub(pattern, '', html_content, flags=re.DOTALL | re.MULTILINE)
        
        return html_content
    
    # 此方法已被_convert_websocket_to_static中的fetch覆盖替代
    
    # 此方法已被_fix_asset_paths_carefully替代
    
    def _fix_navigation_links(self, html_content: str, route: str = None) -> str:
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
            "href='/algorithm-recruitment'": "href='algorithm-recruitment.html'",
            'href="/algorithm-recruitment"': 'href="algorithm-recruitment.html"',
            "href='/project-recruitment'": "href='project-recruitment.html'",
            'href="/project-recruitment"': 'href="project-recruitment.html"',
            "href='/blog-details'": "href='blog-details.html'",
            'href="/blog-details"': 'href="blog-details.html"',
        }
        
        # 判断是否为通知详情页面
        is_notification_detail = route and route.startswith('/notification/')
        
        # 对于非通知详情页面，修复主导航链接
        if not is_notification_detail:
            for old_link, new_link in navigation_links.items():
                html_content = html_content.replace(old_link, new_link)
        else:
            # 对于通知详情页面，修复主导航链接为返回上级目录
            navigation_links_for_notification = {
                "href='/'": "href='../index.html'",
                'href="/"': 'href="../index.html"',
                "href='/algorithm'": "href='../algorithm.html'",
                'href="/algorithm"': 'href="../algorithm.html"',
                "href='/matrix'": "href='../matrix.html'",
                'href="/matrix"': 'href="../matrix.html"',
                "href='/dynamic'": "href='../dynamic.html'",
                'href="/dynamic"': 'href="../dynamic.html"',
                "href='/paper'": "href='../paper.html'",
                'href="/paper"': 'href="../paper.html"',
                "href='/team'": "href='../team.html'",
                'href="/team"': 'href="../team.html"',
                "href='/innovation'": "href='../innovation.html'",
                'href="/innovation"': 'href="../innovation.html"',
                "href='/introduction'": "href='../introduction.html'",
                'href="/introduction"': 'href="../introduction.html"',
                "href='/algorithm-recruitment'": "href='../algorithm-recruitment.html'",
                'href="/algorithm-recruitment"': 'href="../algorithm-recruitment.html"',
                "href='/project-recruitment'": "href='../project-recruitment.html'",
                'href="/project-recruitment"': 'href="../project-recruitment.html"',
                "href='/blog-details'": "href='../blog-details.html'",
                'href="/blog-details"': 'href="../blog-details.html"',
            }
            
            for old_link, new_link in navigation_links_for_notification.items():
                html_content = html_content.replace(old_link, new_link)
        
        page_prefix = '../' if is_notification_detail else ''

        # 章程页没有单独的模板，指向实验室介绍页
        html_content = html_content.replace('href="/charter"', f'href="{page_prefix}introduction.html"')

        # 修复JavaScript中的页面跳转，如 window.location.href = '/dynamic'
        page_names = '|'.join(r.strip('/') for r in self.frontend_routes if r != '/')
        html_content = re.sub(
            rf"""(location\.href\s*=\s*)(['"])/({page_names})\2""",
            lambda m: f"{m.group(1)}{m.group(2)}{page_prefix}{m.group(3)}.html{m.group(2)}",
            html_content
        )

        # 移除指向不存在的PDF的下载按钮（把PDF放进 static/pdfs/ 后会自动恢复）
        static_root = Path(__file__).parent / 'static'
        html_content = re.sub(
            r'<a href="(?:\.\./|\./)(pdfs/[^"]+\.pdf)"[^>]*>.*?</a>',
            lambda m: m.group(0) if (static_root / m.group(1)).exists() else '',
            html_content,
            flags=re.DOTALL
        )

        # 修复通知详情链接
        if is_notification_detail:
            # 对于通知详情页面内的上一页/下一页链接，应该是同目录下的相对路径
            html_content = re.sub(
                r"href=['\"]?/notification/(\d+)['\"]?",
                r"href='\1.html'",
                html_content
            )
        else:
            # 对于其他页面的通知详情链接，指向notification子目录
            html_content = re.sub(
                r"href=['\"]?/notification/(\d+)['\"]?",
                r"href='notification/\1.html'",
                html_content
            )
        
        # 修复JavaScript中动态生成的通知详情链接
        if not is_notification_detail:
            # 修复href="/notification/${notification.id}"模式
            html_content = re.sub(
                r'href="/notification/\$\{notification\.id\}"',
                r'href="notification/${notification.id}.html"',
                html_content
            )
            
            # 修复href="/notification/" + notification.id模式
            html_content = re.sub(
                r'href="/notification/" \+ notification\.id',
                r'href="notification/" + notification.id + ".html"',
                html_content
            )
            
            # 修复模板字符串中的链接
            html_content = re.sub(
                r'"/notification/\$\{[^}]+\}"',
                lambda m: m.group(0).replace('"/notification/', '"notification/').replace('"', '.html"'),
                html_content
            )
        
        return html_content
    
    # 此方法已被_add_static_data_support替代
    
    def copy_static_assets(self):
        """复制静态资源文件，包括字体文件等关键资源"""
        logger.info("📦 开始复制静态资源...")
        
        project_root = Path('.')
        
        # 1. 复制主要的静态资源目录和文件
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
        
        # 2. 复制额外的字体和资源文件
        self._copy_additional_assets(project_root)
        
        # 3. 修复CSS文件中的字体路径
        self._fix_css_font_paths()
        
        # 4. 修复复制后的CSS文件中的路径引用
        self._fix_css_internal_paths()
        
        # 5. 修复复制后的JS文件中的 /static/ 路径（这些脚本只在根目录页面中使用）
        for js_file in (self.output_dir / 'js').rglob('*.js'):
            js_content = js_file.read_text(encoding='utf-8')
            fixed_content = re.sub(r"""(['"`])/static/""", r'\1./', js_content)
            if fixed_content != js_content:
                js_file.write_text(fixed_content, encoding='utf-8')
        
        logger.info("✅ 静态资源复制完成")
    
    def _copy_additional_assets(self, project_root: Path):
        """复制额外的资源文件，特别是字体文件"""
        logger.info("  🔤 检查并复制字体文件...")
        
        import glob
        
        for asset_pattern in self.additional_assets:
            if '*' in asset_pattern:
                # 处理通配符模式
                matching_files = glob.glob(str(project_root / asset_pattern))
                for file_path in matching_files:
                    file_path = Path(file_path)
                    if file_path.exists() and file_path.is_file():
                        # 计算相对于static目录的路径
                        try:
                            relative_path = file_path.relative_to(project_root / 'static')
                            target_path = self.output_dir / relative_path
                            target_path.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(file_path, target_path)
                            logger.info(f"    ✅ 复制字体文件: {file_path} -> {target_path}")
                        except ValueError:
                            # 文件不在static目录下，跳过
                            continue
            else:
                # 处理目录
                source_path = project_root / asset_pattern
                if source_path.exists() and source_path.is_dir():
                    target_path = self.output_dir / source_path.name
                    if target_path.exists():
                        shutil.rmtree(target_path)
                    shutil.copytree(source_path, target_path)
                    logger.info(f"    ✅ 复制资源目录: {asset_pattern} -> {target_path}")
    
    def _fix_css_font_paths(self):
        """修复CSS文件中的字体路径引用"""
        logger.info("  🎨 修复CSS文件中的字体路径...")
        
        css_dir = self.output_dir / 'css'
        if css_dir.exists():
            for css_file in css_dir.rglob('*.css'):
                try:
                    with open(css_file, 'r', encoding='utf-8') as f:
                        css_content = f.read()
                    
                    # 修复CSS中的字体路径
                    original_content = css_content
                    
                    # 修复相对路径的字体引用
                    css_content = re.sub(r'url\([\'"]?\.\.\/static\/([^\'")]*\.(woff2?|ttf|eot|svg))[\'"]?\)', 
                                       r'url("../\1")', css_content)
                    
                    css_content = re.sub(r'url\([\'"]?\/static\/([^\'")]*\.(woff2?|ttf|eot|svg))[\'"]?\)', 
                                       r'url("../\1")', css_content)
                    
                    # 修复fonts目录的引用
                    css_content = re.sub(r'url\([\'"]?fonts\/([^\'")]*)[\'"]?\)', 
                                       r'url("../fonts/\1")', css_content)
                    
                    css_content = re.sub(r'url\([\'"]?\.\/fonts\/([^\'")]*)[\'"]?\)', 
                                       r'url("../fonts/\1")', css_content)
                    
                    if css_content != original_content:
                        with open(css_file, 'w', encoding='utf-8') as f:
                            f.write(css_content)
                        logger.info(f"    ✅ 修复CSS字体路径: {css_file}")
                        
                except Exception as e:
                    logger.warning(f"    ⚠️ 修复CSS文件失败 {css_file}: {e}")
    
    def _fix_css_internal_paths(self):
        """修复CSS文件内部的路径引用"""
        logger.info("  🎨 修复CSS文件内部路径引用...")
        
        css_dir = self.output_dir / 'css'
        if css_dir.exists():
            for css_file in css_dir.rglob('*.css'):
                try:
                    with open(css_file, 'r', encoding='utf-8') as f:
                        css_content = f.read()
                    
                    original_content = css_content
                    
                    # 修复CSS中的静态资源路径引用
                    # 从 /static/xxx 转换为 ../xxx
                    css_content = re.sub(r'url\([\'"]?/static/([^\'")]*)[\'"]?\)', 
                                       r'url("../\1")', css_content)
                    
                    # 修复相对路径引用
                    css_content = re.sub(r'url\([\'"]?\.\.\/static\/([^\'")]*)[\'"]?\)', 
                                       r'url("../\1")', css_content)
                    
                    # 修复图片引用
                    css_content = re.sub(r'url\([\'"]?/images/([^\'")]*)[\'"]?\)', 
                                       r'url("../images/\1")', css_content)
                    
                    # 修复uploads引用
                    css_content = re.sub(r'url\([\'"]?/uploads/([^\'")]*)[\'"]?\)', 
                                       r'url("../uploads/\1")', css_content)
                    
                    if css_content != original_content:
                        with open(css_file, 'w', encoding='utf-8') as f:
                            f.write(css_content)
                        logger.info(f"    ✅ 修复CSS内部路径: {css_file}")
                        
                except Exception as e:
                    logger.warning(f"    ⚠️ 修复CSS内部路径失败 {css_file}: {e}")
    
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
    
    def generate_github_pages_config(self):
        """生成GitHub Pages相关配置文件"""
        logger.info("⚙️ 生成GitHub Pages配置文件...")
        
        # 1. 生成 .nojekyll 文件以确保所有文件都被发布
        nojekyll_file = self.output_dir / ".nojekyll"
        nojekyll_file.touch()
        logger.info("  ✅ 创建.nojekyll文件")
        
        # 2. 生成CNAME文件模板（如果用户有自定义域名）
        cname_template = self.output_dir / "CNAME.template"
        with open(cname_template, 'w', encoding='utf-8') as f:
            f.write("# 如果您有自定义域名，请将此文件重命名为 CNAME 并填入您的域名\n")
            f.write("# 例如: your-domain.com\n")
            f.write("# 然后删除这些注释行\n")
        
        # 3. 生成部署指南
        deploy_guide = f'''# GitHub Pages 部署指南

## 🚀 快速部署

### 方法一：GitHub Web界面上传

1. 在GitHub上创建新仓库（如：`acm-lab-website`）
2. 将 `static_site` 目录下的所有文件上传到仓库根目录
3. 进入仓库设置（Settings）
4. 滚动到 "Pages" 部分
5. 在 "Source" 下选择 "Deploy from a branch"
6. 选择 "main" 分支和 "/ (root)" 文件夹
7. 点击 "Save"
8. 等待几分钟，您的网站将在 `https://username.github.io/repository-name` 上线

### 方法二：Git命令行部署

```bash
# 进入静态网站目录
cd static_site

# 初始化Git仓库
git init

# 添加所有文件
git add .

# 提交更改
git commit -m "Initial commit: ACM Lab static website"

# 添加远程仓库（替换为您的仓库URL）
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git

# 推送到主分支
git push -u origin main
```

## ⚠️ 重要注意事项

1. **确保所有文件都在仓库根目录**：不要将静态文件放在子文件夹中
2. **检查文件大小**：GitHub有100MB单文件限制，确保图片等资源文件不超过此限制
3. **路径问题**：本转换器已自动修复所有路径，确保相对路径正确
4. **缓存问题**：GitHub Pages可能有缓存延迟，更新后需要等待几分钟

## 🔧 自定义域名（可选）

如果您有自定义域名：

1. 将 `CNAME.template` 重命名为 `CNAME`
2. 编辑CNAME文件，只包含您的域名（如：`www.example.com`）
3. 在您的域名注册商处设置DNS记录指向GitHub Pages

## 📊 验证部署

部署成功后，访问您的网站并检查：

- ✅ 页面样式正常显示
- ✅ 图片正确加载
- ✅ 页面导航正常工作
- ✅ 图标正常显示
- ✅ 响应式布局工作正常

## 🆘 常见问题

### 样式丢失
- 确保CSS文件路径正确
- 检查浏览器开发者工具的Network选项卡

### 图片无法显示  
- 确保图片文件已正确上传
- 检查图片路径大小写是否正确

### 图标不显示
- 检查网络连接，图标使用CDN加载
- 确保FontAwesome CDN链接有效

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
'''
        
        deploy_guide_file = self.output_dir / "DEPLOY_GUIDE.md"
        with open(deploy_guide_file, 'w', encoding='utf-8') as f:
            f.write(deploy_guide)
        
        logger.info("✅ GitHub Pages配置文件生成完成")
    
    def validate_github_pages_compatibility(self):
        """验证GitHub Pages兼容性"""
        logger.info("🔍 验证GitHub Pages兼容性...")
        
        # 检查关键文件是否存在
        critical_files = [
            "index.html",
            "css/critical.css",
            "js/common.js",
            "highlight.css",
            "highlight.js",
        ]
        
        missing_files = []
        for file_path in critical_files:
            full_path = self.output_dir / file_path
            if not full_path.exists():
                missing_files.append(file_path)
        
        if missing_files:
            logger.warning(f"  ⚠️ 缺失关键文件: {missing_files}")
        else:
            logger.info("  ✅ 所有关键文件存在")
        
        # 验证HTML文件中的外部链接
        html_files = list(self.output_dir.glob("*.html"))
        github_pages_issues = []
        
        for html_file in html_files:
            try:
                with open(html_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 检查常见的GitHub Pages问题
                issues = []
                
                # 检查是否有损坏的CDN链接
                broken_https_patterns = [
                    r'https:/[^/]',  # 缺少第二个斜杠
                    r'href="https:/[^/]',
                    r'src="https:/[^/]',
                ]
                
                for pattern in broken_https_patterns:
                    if re.search(pattern, content):
                        issues.append("发现损坏的HTTPS链接")
                        break
                
                # 检查是否有绝对路径
                if '/static/' in content:
                    issues.append("仍包含绝对路径 /static/")
                
                # 检查是否有本地文件路径
                local_path_patterns = [
                    r'[A-Za-z]:[/\\]',  # Windows路径
                    r'file://',         # file协议
                ]
                
                for pattern in local_path_patterns:
                    if re.search(pattern, content):
                        issues.append("包含本地文件路径")
                        break
                
                if issues:
                    github_pages_issues.append({
                        'file': html_file.name,
                        'issues': issues
                    })
            
            except Exception as e:
                logger.warning(f"  ⚠️ 验证文件失败 {html_file}: {e}")
        
        # 报告验证结果
        if github_pages_issues:
            logger.warning("  ⚠️ 发现GitHub Pages兼容性问题:")
            for issue in github_pages_issues:
                logger.warning(f"    - {issue['file']}: {', '.join(issue['issues'])}")
        else:
            logger.info("  ✅ GitHub Pages兼容性验证通过")
        
        # 验证关键外部资源
        self._validate_critical_external_resources()
    
    def _validate_critical_external_resources(self):
        """验证关键外部资源链接"""
        logger.info("  🔗 验证关键外部资源链接...")
        
        index_file = self.output_dir / "index.html"
        if not index_file.exists():
            logger.warning("  ⚠️ index.html文件不存在")
            return
        
        try:
            with open(index_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 关键资源检查
            critical_resources = {
                'Tailwind CSS': r'https://cdn\.tailwindcss\.com',
                'FontAwesome': r'https://cdnjs\.cloudflare\.com.*font-awesome',
                'Google Fonts': r'https://fonts\.googleapis\.com',
            }
            
            all_good = True
            for resource_name, pattern in critical_resources.items():
                if re.search(pattern, content):
                    logger.info(f"    ✅ {resource_name} 链接正常")
                else:
                    logger.warning(f"    ⚠️ {resource_name} 链接缺失或格式错误")
                    all_good = False
            
            if all_good:
                logger.info("  ✅ 所有关键外部资源验证通过")
        
        except Exception as e:
            logger.warning(f"  ⚠️ 验证外部资源失败: {e}")
    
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
            
            # 7. 生成GitHub Pages配置文件
            self.generate_github_pages_config()
            
            # 8. 验证GitHub Pages兼容性
            self.validate_github_pages_compatibility()
            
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
