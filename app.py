# Flask Web应用 - ACM实验室官网与后台管理系统

import secrets
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, send_from_directory
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
from werkzeug.utils import secure_filename
import sqlite3
import json
from datetime import datetime
from flask import Blueprint
from flask_socketio import SocketIO, emit
from models import db
from api.innovation import innovation_bp
from api.notifications import notifications_bp
from api.analytics import analytics_bp

# 添加缓存装饰器导入
from functools import lru_cache
import time

# 简单的时间缓存装饰器
def timed_lru_cache(seconds: int = 300, maxsize: int = 128):
    def wrapper_cache(func):
        cached_func = lru_cache(maxsize=maxsize)(func)
        cached_func.lifetime = seconds
        cached_func.expiration = time.time() + cached_func.lifetime
        
        def wrapped_func(*args, **kwargs):
            if time.time() >= cached_func.expiration:
                cached_func.cache_clear()
                cached_func.expiration = time.time() + cached_func.lifetime
            return cached_func(*args, **kwargs)
        
        # 正确传递cache_clear方法
        wrapped_func.cache_clear = cached_func.cache_clear
        return wrapped_func
    return wrapper_cache

# 缓存数据库查询函数
@timed_lru_cache(seconds=300)  # 5分钟缓存
def get_all_team_members():
    """获取所有团队成员（带缓存）"""
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM team_members ORDER BY order_index, created_at DESC').fetchall()
        return [dict(row) for row in rows]

@timed_lru_cache(seconds=300)  # 5分钟缓存
def get_all_papers():
    """获取所有论文（带缓存）"""
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM papers ORDER BY order_index, created_at DESC').fetchall()
        papers = []
        for row in rows:
            paper = dict(row)
            # 解析JSON格式的作者列表
            try:
                import json
                if paper['authors']:
                    paper['authors'] = json.loads(paper['authors'])
                else:
                    paper['authors'] = []
            except:
                paper['authors'] = []
            papers.append(paper)
        return papers

def get_paper_by_id(paper_id: int):
    """根据ID获取论文"""
    with get_db() as conn:
        row = conn.execute('SELECT * FROM papers WHERE id = ?', (paper_id,)).fetchone()
        if not row:
            return None
        
        paper = dict(row)
        # 解析JSON格式的作者列表
        try:
            import json
            if paper['authors']:
                paper['authors'] = json.loads(paper['authors'])
            else:
                paper['authors'] = []
        except:
            paper['authors'] = []
        return paper

def create_paper(title: str, authors: list, journal: str = '', year: int = 2024, 
                abstract: str = '', category: str = 'theory', citation_count: int = 0,
                status: str = 'published', pdf_url: str = '', doi: str = '', 
                code_url: str = '', video_url: str = '', demo_url: str = ''):
    """创建新论文"""
    with get_db() as conn:
        # 获取当前最大排序索引
        max_order = conn.execute('SELECT COALESCE(MAX(order_index), 0) FROM papers').fetchone()[0]
        new_order = max_order + 1
        
        # 处理作者列表
        authors_json = json.dumps(authors) if authors else '[]'
        
        cursor = conn.execute('''
            INSERT INTO papers (title, authors, journal, year, abstract, category, 
                              citation_count, status, order_index, pdf_url, doi, 
                              code_url, video_url, demo_url, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (title, authors_json, journal, year, abstract, category, 
              citation_count, status, new_order, pdf_url, doi, code_url, video_url, demo_url))
        
        paper_id = cursor.lastrowid
        conn.commit()
        
        # 清理缓存，确保下次获取数据时是最新的
        get_all_papers.cache_clear()
        
        return paper_id

def update_paper(paper_id: int, **kwargs):
    """更新论文信息"""
    with get_db() as conn:
        # 检查论文是否存在
        paper = conn.execute('SELECT * FROM papers WHERE id = ?', (paper_id,)).fetchone()
        if not paper:
            raise ValueError("论文不存在")
        
        # 构建更新字段
        fields = []
        values = []
        
        # 处理特殊字段
        if 'authors' in kwargs:
            authors = kwargs['authors']
            if isinstance(authors, list):
                authors_json = json.dumps(authors)
            else:
                authors_json = str(authors)
            fields.append('authors = ?')
            values.append(authors_json)
        
        # 处理其他字段
        for key in ['title', 'journal', 'year', 'abstract', 'category', 
                   'citation_count', 'status', 'pdf_url', 'doi', 'code_url', 
                   'video_url', 'demo_url']:
            if key in kwargs:
                fields.append(f'{key} = ?')
                values.append(kwargs[key])
        
        if fields:
            fields.append('updated_at = CURRENT_TIMESTAMP')
            values.append(paper_id)
            query = f'UPDATE papers SET {", ".join(fields)} WHERE id = ?'
            conn.execute(query, values)
            conn.commit()
            
            # 清理缓存，确保下次获取数据时是最新的
            get_all_papers.cache_clear()

def delete_paper(paper_id: int):
    """删除论文"""
    with get_db() as conn:
        # 检查论文是否存在
        paper = conn.execute('SELECT * FROM papers WHERE id = ?', (paper_id,)).fetchone()
        if not paper:
            raise ValueError("论文不存在")
        
        conn.execute('DELETE FROM papers WHERE id = ?', (paper_id,))
        conn.commit()
        
        # 清理缓存，确保下次获取数据时是最新的
        get_all_papers.cache_clear()

def reorder_papers(paper_ids: list):
    """重新排序论文"""
    with get_db() as conn:
        for index, paper_id in enumerate(paper_ids):
            conn.execute(
                'UPDATE papers SET order_index = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                (index + 1, paper_id)
            )
        conn.commit()
        
        # 清理缓存，确保下次获取数据时是最新的排序
        get_all_papers.cache_clear()
        print(f"✅ 论文排序已更新，缓存已清理")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY', secrets.token_hex(16)),
    PERMANENT_SESSION_LIFETIME=timedelta(days=1),
    SESSION_REFRESH_EACH_REQUEST=True,
    JSON_AS_ASCII=False,  # 确保JSON中的中文字符正确显示
    SEND_FILE_MAX_AGE_DEFAULT=31536000,  # 启用静态文件缓存，1年过期
)

# 数据库配置
DATABASE = 'acm_lab.db'

# SQLAlchemy配置
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库
db.init_app(app)

# 初始化SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading', logger=True, engineio_logger=True)
app.extensions['socketio'] = socketio

# WebSocket事件处理
@socketio.on('connect')
def handle_connect():
    """客户端连接时触发"""
    print(f"客户端已连接: {request.sid}")
    from flask_socketio import join_room
    join_room('default')
    emit('connected', {'data': '连接成功'})

@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开连接时触发"""
    print(f"客户端已断开: {request.sid}")
    from flask_socketio import leave_room, rooms
    # 从所有房间中移除客户端
    current_rooms = list(rooms())
    for room in current_rooms:
        if room != request.sid:  # 不要离开自己的房间
            leave_room(room)

@socketio.on('join_page')
def handle_join_page(data):
    """客户端加入特定页面"""
    page = data.get('page', 'home')
    print(f"客户端 {request.sid} 加入页面: {page}")
    from flask_socketio import join_room, leave_room, rooms
    # 先离开之前的页面房间
    current_rooms = list(rooms())
    for room in current_rooms:
        if room != request.sid and room != 'default':
            leave_room(room)
    # 加入新页面房间
    join_room(page)
    emit('joined_page', {'page': page})

# 通知函数已移动到 socket_utils.py 模块中
def notify_page_refresh(page_type, data=None):
    """通知特定页面刷新（兼容性函数）"""
    try:
        from socket_utils import notify_page_refresh as notify
        notify(page_type, data)
    except Exception as e:
        print(f"通知页面刷新失败: {e}")
        # 暂时忽略通知错误，不影响主要功能
        pass

# 使用独立的数据库工具模块
from db_utils import get_db, init_db

# 初始化数据库
from db_utils import init_db
init_db()

# 注册API蓝图
app.register_blueprint(innovation_bp)
app.register_blueprint(notifications_bp)
app.register_blueprint(analytics_bp, url_prefix='/api/analytics')

# 注册新的API蓝图
from api.team_leader import team_leader_bp
from api.innovation_project import innovation_project_bp
from api.team import team_bp  # 重新启用团队成员API

app.register_blueprint(team_leader_bp)
app.register_blueprint(innovation_project_bp)
app.register_blueprint(team_bp)  # 重新注册团队成员API

@app.before_request
def ensure_permanent_session():
    """确保会话持久化"""
    if session.get('username'):
        session.permanent = True

@app.before_request
def track_visits():
    """追踪页面访问 - 优化版本，减少数据库查询"""
    # 跳过以下路径的访问统计
    skip_paths = [
        '/static/', 
        '/api/', 
        '/favicon.ico',
        '/admin/login',  # 避免登录页面重复统计
    ]
    
    # 跳过POST请求和AJAX请求
    if request.method != 'GET':
        return
        
    # 跳过指定路径
    for path in skip_paths:
        if request.path.startswith(path):
            return
    
    # 跳过AJAX请求
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return
    
    # 为每个会话生成唯一ID
    if not session.get('session_id'):
        import uuid
        session['session_id'] = str(uuid.uuid4())
    
    # 使用异步方式记录访问，避免阻塞页面加载
    try:
        from threading import Thread
        def async_record_visit():
            try:
                from api.analytics import record_visit
                record_visit(request.path)
            except Exception as e:
                print(f"异步访问统计记录失败: {e}")
        
        # 在后台线程中记录访问
        Thread(target=async_record_visit, daemon=True).start()
    except Exception as e:
        # 访问统计失败不应影响正常页面访问
        print(f"访问统计线程启动失败: {e}")

@app.after_request
def add_header(response):
    """优化响应头 - 缓存和安全设置"""
    # 生产环境优化缓存
    if not app.debug:
        # 静态文件长期缓存
        if request.endpoint == 'static':
            response.cache_control.max_age = 31536000  # 1年
            response.cache_control.public = True
        # API响应短期缓存
        elif request.path.startswith('/api/'):
            response.cache_control.max_age = 300  # 5分钟
            response.cache_control.public = True
        # 页面缓存
        else:
            response.cache_control.max_age = 1800  # 30分钟
            response.cache_control.public = True
    else:
        # 开发环境禁用缓存
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    
    # 添加安全头部
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # 启用Gzip压缩提示
    response.headers['Vary'] = 'Accept-Encoding'
    
    return response

# 数据库操作辅助函数
def get_user_by_username(username):
    """根据用户名获取用户信息"""
    with get_db() as conn:
        return conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()

def update_user(username, **kwargs):
    """更新用户信息"""
    with get_db() as conn:
        # 构建动态更新语句
        fields = []
        values = []
        for key, value in kwargs.items():
            if key in ['display_name', 'avatar', 'password']:
                fields.append(f'{key} = ?')
                values.append(value)
        
        if fields:
            fields.append('updated_at = CURRENT_TIMESTAMP')
            values.append(username)
            query = f'UPDATE users SET {", ".join(fields)} WHERE username = ?'
            conn.execute(query, values)
            conn.commit()

def get_all_research_projects():
    """获取所有研究项目"""
    with get_db() as conn:
        rows = conn.execute(
            'SELECT * FROM research_projects ORDER BY order_index, created_at'
        ).fetchall()
        
        projects = []
        for row in rows:
            project = dict(row)
            # 解析JSON格式的成员列表
            if project['members']:
                try:
                    project['members'] = json.loads(project['members'])
                except:
                    project['members'] = []
            else:
                project['members'] = []
            projects.append(project)
        
        return projects

# 模拟数据（保持兼容性，实际数据从数据库读取）
projects_data = []
applications_data = []
team_data = []
research_data = []

# 实验室官网首页路由
@app.route('/')
def index():
    """实验室官网首页"""
    return render_template('frontend/index.html')


@app.route('/api/frontend/team-leaders')
def get_frontend_team_leaders():
    """前端获取团队核心领导数据"""
    try:
        from models.team_leader import TeamLeader
        leaders = TeamLeader.query.filter_by(status='active').order_by(TeamLeader.sort_order).all()
        return jsonify([leader.to_dict() for leader in leaders])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/frontend/innovation-projects')
def get_frontend_innovation_projects():
    """前端获取科创成果数据"""
    try:
        from models.innovation_project import InnovationProject
        projects = InnovationProject.query.filter_by(status='active').order_by(InnovationProject.sort_order).all()
        return jsonify([project.to_dict() for project in projects])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 前端页面路由
@app.route('/algorithm')
def algorithm():
    return render_template('frontend/algorithm.html')

@app.route('/matrix')
def matrix():
    return render_template('frontend/matrix.html')

@app.route('/blog-details')
def blog_details():
    return render_template('frontend/Blog details.html')



@app.route('/notification/<int:notification_id>')
def notification_detail(notification_id):
    """通知详情页面"""
    try:
        print(f"🔍 尝试加载通知详情: ID={notification_id}")
        
        with get_db() as conn:
            cursor = conn.execute('SELECT * FROM notifications WHERE id = ?', (notification_id,))
            notification = cursor.fetchone()
            
            print(f"📊 数据库查询结果: {notification is not None}")
            
            if not notification:
                print(f"❌ 通知不存在: ID={notification_id}")
                # 如果通知不存在，返回404页面或重定向到动态页面
                return redirect(url_for('dynamic'))
            
            print(f"📋 通知状态: {notification['status']}")
            
            # 仅允许已发布的通知访问
            if notification['status'] != 'published':
                print(f"❌ 通知未发布: ID={notification_id}, status={notification['status']}")
                return redirect(url_for('dynamic'))
                
            # 增加浏览量
            conn.execute('UPDATE notifications SET view_count = view_count + 1 WHERE id = ?', (notification_id,))
            conn.commit()
            
            # 将数据库行转换为字典
            notification_data = dict(notification)
            print(f"✅ 通知数据准备完成: {notification_data.get('title', 'Unknown')}")
            
            # 处理Markdown内容转换为HTML
            if notification_data.get('content'):
                try:
                    from api.notifications import markdown_to_html, is_markdown_content
                    content = notification_data['content']
                    
                    # 智能检测markdown内容并转换
                    if is_markdown_content(content):
                        notification_data['content'] = markdown_to_html(content)
                        print("📝 Markdown内容已转换")
                    # 如果不是markdown但包含HTML标签，直接使用
                    elif '<' in content and '>' in content:
                        print("📝 检测到HTML内容，直接使用")
                        pass  # 保持HTML内容不变
                    else:
                        # 简单文本格式化
                        content = content.replace('\n\n', '</p><p>')
                        content = content.replace('\n', '<br>')
                        notification_data['content'] = f'<p>{content}</p>'
                        print("📝 文本内容已格式化")
                except Exception as e:
                    print(f"⚠️ 内容处理出错: {e}")
                    # 如果处理失败，保持原内容
                    pass
            
            # 获取上一篇和下一篇通知（按order_index和publish_date排序，与API端点保持一致）
            # 处理order_index字段，如果为None则使用0
            order_index = notification_data.get('order_index', 0) or 0
            publish_date = notification_data.get('publish_date')
            
            # 获取上一篇（在列表中位置更靠前的：order_index更小的，或相同order_index但publish_date更新的）
            prev_cursor = conn.execute('''
                SELECT id, title, excerpt FROM notifications 
                WHERE status = 'published' AND (
                    (COALESCE(order_index, 0) < ? OR (COALESCE(order_index, 0) = ? AND publish_date > ?))
                )
                ORDER BY COALESCE(order_index, 0) DESC, publish_date ASC 
                LIMIT 1
            ''', (order_index, order_index, publish_date))
            prev_notification = prev_cursor.fetchone()
            
            # 获取下一篇（在列表中位置更靠后的：order_index更大的，或相同order_index但publish_date更早的）
            next_cursor = conn.execute('''
                SELECT id, title, excerpt FROM notifications 
                WHERE status = 'published' AND (
                    (COALESCE(order_index, 0) > ? OR (COALESCE(order_index, 0) = ? AND publish_date < ?))
                )
                ORDER BY COALESCE(order_index, 0) ASC, publish_date DESC 
                LIMIT 1
            ''', (order_index, order_index, publish_date))
            next_notification = next_cursor.fetchone()
            
            print(f"📄 导航链接: 上一篇={prev_notification is not None}, 下一篇={next_notification is not None}")
            
            # 处理发布日期格式化
            publish_date_str = ''
            pd = notification_data.get('publish_date')
            if pd:
                dt_obj = None
                try:
                    # 若为字符串，尝试解析为 datetime
                    if isinstance(pd, str):
                        try:
                            dt_obj = datetime.fromisoformat(pd)
                        except Exception:
                            try:
                                dt_obj = datetime.strptime(pd, '%Y-%m-%d %H:%M:%S')
                            except Exception:
                                dt_obj = None
                    else:
                        dt_obj = pd
                except Exception:
                    dt_obj = None
                
                if dt_obj:
                    publish_date_str = dt_obj.strftime('%Y年%m月%d日')
                else:
                    # 退化处理：仅取日期部分并做中文格式化
                    try:
                        date_part = str(pd).split(' ')[0]
                        y, m, d = date_part.split('-')
                        publish_date_str = f"{int(y)}年{int(m)}月{int(d)}日"
                    except Exception:
                        publish_date_str = str(pd)
            
            print(f"📅 发布日期: {publish_date_str}")
            print(f"🎯 准备渲染模板...")
            
            return render_template('frontend/notification_detail.html', 
                                 notification=notification_data, 
                                 publish_date_str=publish_date_str,
                                 prev_notification=dict(prev_notification) if prev_notification else None,
                                 next_notification=dict(next_notification) if next_notification else None)
    except Exception as e:
        print(f"❌ Error loading notification detail: {e}")
        import traceback
        traceback.print_exc()
        return redirect(url_for('dynamic'))

@app.route('/dynamic')
def dynamic():
    return render_template('frontend/dynamic.html')





@app.route('/introduction')
def introduction():
    return render_template('frontend/Introduction to the Laboratory.html')

@app.route('/charter')
def charter():
    return render_template('frontend/Laboratory Charter.html')

@app.route('/paper')
def paper():
    """论文页面"""
    try:
        papers = get_all_papers()
        return render_template('frontend/paper.html', papers=papers)
    except Exception as e:
        print(f"Error loading papers for frontend: {e}")
        return render_template('frontend/paper.html', papers=[])

@app.route('/project-recruitment')
def project_recruitment():
    return render_template('frontend/Project team recruitment.html')

@app.route('/algorithm-recruitment')
def algorithm_recruitment():
    return render_template('frontend/Recruitment for the Algorithm Group.html')

@app.route('/innovation')
def innovation():
    return render_template('frontend/science and technology innovation.html')

@app.route('/team')
def team():
    return render_template('frontend/team.html')

# 后台管理系统路由
@app.route('/admin')
def admin_home():
    """后台管理系统入口"""
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    return redirect(url_for('dashboard'))




@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """后台管理登录页面"""
    # 检查当前登录状态
    if request.method == 'GET' and session.get('username'):
        return redirect(url_for('dashboard'))
    
    # 检查自动登录标记
    if request.method == 'GET' and session.get('auto_login_user'):
        auto_username = session.get('auto_login_user')
        user = get_user_by_username(auto_username)
        if user:
            # 自动登录
            session['username'] = auto_username
            session['role'] = user['role']
            session.permanent = True
            # 清除自动登录标记
            session.pop('auto_login_user', None)
            return redirect(url_for('dashboard'))
        else:
            # 用户不存在，清除标记
            session.pop('auto_login_user', None)
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username and password:
            user = get_user_by_username(username)
            if user and check_password_hash(user['password'], password):
                session['username'] = username
                session['role'] = user['role']
                session.permanent = True
                return redirect(url_for('dashboard'))
            else:
                return render_template('admin/login.html', error='用户名或密码错误')
        else:
            return render_template('admin/login.html', error='请输入用户名和密码')
    
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    """后台管理登出"""
    # 清除所有session数据
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
def dashboard():
    """后台管理控制面板"""
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/dashboard.html', 
                          username=display_name,
                          display_name=display_name,
                          avatar_url=avatar_url,
                          projects=projects_data,
                          applications=applications_data,
                          active_nav='dashboard')

# 新增后台页面路由
@app.route('/admin/home')
def admin_home_page():
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/home.html', 
                          username=display_name, 
                          display_name=display_name, 
                          avatar_url=avatar_url, 
                          active_nav='home')

@app.route('/admin/team')
def admin_team_page():
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/team.html', 
                          username=display_name, 
                          display_name=display_name, 
                          avatar_url=avatar_url, 
                          active_nav='team')

@app.route('/admin/papers')
def admin_papers_page():
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/papers.html', 
                          username=display_name, 
                          display_name=display_name, 
                          avatar_url=avatar_url, 
                          active_nav='papers')

@app.route('/admin/innovation')
def admin_innovation_page():
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/innovation.html', 
                          username=display_name, 
                          display_name=display_name, 
                          avatar_url=avatar_url, 
                          active_nav='innovation')

@app.route('/admin/activities')
def admin_activities_page():
    if 'username' not in session:
        return redirect(url_for('admin_login'))
    
    current_user = get_user_by_username(session['username'])
    display_name = current_user['display_name'] if current_user else session['username']
    avatar_url = current_user['avatar'] if current_user else ''
    
    return render_template('admin/activities.html', 
                          username=display_name, 
                          display_name=display_name, 
                          avatar_url=avatar_url, 
                          active_nav='activities')

# API接口
@app.route('/api/projects')
def get_projects():
    """获取项目数据API"""
    return jsonify(projects_data)

@app.route('/api/applications')
def get_applications():
    """获取申请数据API"""
    return jsonify(applications_data)

# 团队成员 API - 已移至 api/team.py Blueprint

# 前端活动数据API
@app.route('/api/frontend/activities')
def get_frontend_activities():
    """获取前端首页显示的活动数据（前3个）"""
    try:
        with get_db() as conn:
            cursor = conn.execute('''
                SELECT id, title, excerpt, category, author, publish_date, reading_time, tags
                FROM notifications 
                WHERE status = 'published'
                ORDER BY order_index ASC, publish_date DESC
                LIMIT 3
            ''')
            activities = []
            for row in cursor.fetchall():
                activity = dict(row)
                # 格式化日期
                if activity['publish_date']:
                    try:
                        date_obj = datetime.strptime(activity['publish_date'], '%Y-%m-%d %H:%M:%S')
                        activity['formatted_date'] = date_obj.strftime('%Y.%m.%d')
                    except:
                        activity['formatted_date'] = activity['publish_date']
                else:
                    activity['formatted_date'] = '未知日期'
                activities.append(activity)
            return jsonify(activities)
    except Exception as e:
        print(f"Error fetching frontend activities: {e}")
        return jsonify([])

# 调试API - 查看所有通知数据


# 团队成员创建 API - 已移至 api/team.py Blueprint

# 团队成员更新 API - 已移至 api/team.py Blueprint

# 团队成员删除 API - 已移至 api/team.py Blueprint

# 团队成员排序 API - 已移至 api/team.py Blueprint

# 论文 API
@app.route('/api/papers', methods=['GET'])
def get_papers_api():
    """获取所有论文"""
    try:
        papers = get_all_papers()
        print(f"📚 返回论文数据: {len(papers)} 篇")
        print(f"📊 论文ID顺序: {[p['id'] for p in papers]}")
        return jsonify(papers)
    except Exception as e:
        print(f"Error fetching papers: {e}")
        return jsonify([])

@app.route('/api/frontend/papers', methods=['GET'])
def get_frontend_papers_api():
    """获取前三个论文用于前端成果展示"""
    try:
        papers = get_all_papers()
        # 只返回前三个论文
        top_papers = papers[:3]
        return jsonify(top_papers)
    except Exception as e:
        print(f"Error fetching frontend papers: {e}")
        return jsonify([])

@app.route('/api/papers', methods=['POST'])
def create_paper_api():
    """创建新论文"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    data = request.get_json(force=True) or {}
    title = str(data.get('title', '')).strip()
    authors = data.get('authors', [])
    journal = str(data.get('journal', '')).strip()
    year = data.get('year', 2024)
    abstract = str(data.get('abstract', '')).strip()
    category = str(data.get('category', 'theory')).strip()
    citation_count = int(data.get('citation_count', 0))
    status = str(data.get('status', 'published')).strip()
    pdf_url = str(data.get('pdf_url', '')).strip()
    doi = str(data.get('doi', '')).strip()
    code_url = str(data.get('code_url', '')).strip()
    video_url = str(data.get('video_url', '')).strip()
    demo_url = str(data.get('demo_url', '')).strip()
    
    if not title:
        return jsonify({"error": "标题不能为空"}), 400
    
    try:
        paper_id = create_paper(
            title=title,
            authors=authors,
            journal=journal,
            year=year,
            abstract=abstract,
            category=category,
            citation_count=citation_count,
            status=status,
            pdf_url=pdf_url,
            doi=doi,
            code_url=code_url,
            video_url=video_url,
            demo_url=demo_url
        )
        
        # 返回新创建的论文信息
        paper = get_paper_by_id(paper_id)
        
        # 通知前端刷新论文页面
        notify_page_refresh('papers', paper)
        
        return jsonify(paper), 201
    except Exception as e:
        print(f"Error creating paper: {e}")
        return jsonify({"error": "创建失败"}), 500

@app.route('/api/papers/<int:paper_id>', methods=['PUT', 'PATCH'])
def update_paper_api(paper_id: int):
    """更新论文信息"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    data = request.get_json(force=True) or {}
    
    try:
        # 检查论文是否存在
        paper = get_paper_by_id(paper_id)
        if not paper:
            return jsonify({"error": "论文不存在"}), 404
        
        # 构建更新数据
        update_data = {}
        for key in ['title', 'journal', 'year', 'abstract', 'category', 'citation_count', 
                   'status', 'pdf_url', 'doi', 'code_url', 'video_url', 'demo_url']:
            if key in data:
                if key == 'year' or key == 'citation_count':
                    update_data[key] = int(data[key])
                else:
                    update_data[key] = str(data[key]).strip()
        
        if 'authors' in data:
            update_data['authors'] = data['authors']
        
        if update_data:
            update_paper(paper_id, **update_data)
        
        # 返回更新后的论文信息
        updated_paper = get_paper_by_id(paper_id)
        
        # 通知前端刷新论文页面
        notify_page_refresh('papers', updated_paper)
        
        return jsonify(updated_paper)
    except Exception as e:
        print(f"Error updating paper: {e}")
        return jsonify({"error": "更新失败"}), 500

@app.route('/api/papers/<int:paper_id>', methods=['DELETE'])
def delete_paper_api(paper_id: int):
    """删除论文"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        # 检查论文是否存在
        paper = get_paper_by_id(paper_id)
        if not paper:
            return jsonify({"error": "论文不存在"}), 404
        
        delete_paper(paper_id)
        
        # 通知前端刷新论文页面
        notify_page_refresh('papers', {'deleted': True, 'paper_id': paper_id})
        
        return jsonify({"success": True})
    except Exception as e:
        print(f"Error deleting paper: {e}")
        return jsonify({"error": "删除失败"}), 500

# 论文排序 API
@app.route('/api/papers/reorder', methods=['POST'])
def reorder_papers_api():
    """重新排序论文"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    data = request.get_json(force=True) or {}
    paper_ids = data.get('paper_ids', [])
    
    print(f"📤 收到排序请求: {paper_ids}")
    
    if not isinstance(paper_ids, list):
        return jsonify({"error": "参数错误"}), 400
    
    try:
        print(f"🔄 开始执行排序...")
        reorder_papers(paper_ids)
        print(f"✅ 排序执行完成")
        
        # 强制清理缓存
        get_all_papers.cache_clear()
        print(f"✅ 缓存已强制清理")
        
        # 延迟发送通知，避免立即触发前端数据重新获取
        import threading
        import time
        
        def delayed_notification():
            time.sleep(1)  # 延迟1秒发送通知
            try:
                notify_page_refresh('papers', {'reordered': True})
                print(f"✅ 延迟通知发送成功")
            except Exception as notify_error:
                print(f"⚠️ 延迟通知发送失败: {notify_error}")
        
        # 在后台线程中发送延迟通知
        notification_thread = threading.Thread(target=delayed_notification)
        notification_thread.daemon = True
        notification_thread.start()
        
        return jsonify({"success": True})
    except Exception as e:
        print(f"❌ 排序执行失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": "排序失败"}), 500

# 研究领域 API - 已移至 api/team.py Blueprint
# 删除重复路由定义，避免冲突

# ========================= 团队成员 API =========================
# 团队成员API已移至 api/team.py Blueprint
# ========================= 团队成员 API 结束 =========================

# 兼容原有的路由（保持向后兼容）
@app.route('/login', methods=['GET', 'POST'])
def login():
    """兼容原有登录路由，重定向到新的管理登录"""
    return redirect(url_for('admin_login'))

@app.route('/logout')
def logout():
    """兼容原有登出路由"""
    session.clear()
    return redirect(url_for('admin_logout'))

# 管理员资料与安全 API
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def _allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/api/admin/profile', methods=['GET'])
def get_admin_profile():
    if 'username' not in session:
        return jsonify({"error": "未授权"}), 401
    
    user = get_user_by_username(session['username'])
    if not user:
        return jsonify({"error": "用户不存在"}), 404
    
    return jsonify({
        "username": user['username'],
        "display_name": user['display_name'] or user['username'],
        "role": user['role'],
        "avatar_url": user['avatar'] or ''
    })

@app.route('/api/admin/profile', methods=['PUT'])
def update_admin_profile():
    if 'username' not in session:
        return jsonify({"error": "未授权"}), 401
    
    data = request.get_json(force=True) or {}
    new_display = str(data.get('display_name', '')).strip()
    new_username = str(data.get('username', '')).strip()

    current_username = session['username']
    user = get_user_by_username(current_username)
    if not user:
        return jsonify({"error": "用户不存在"}), 404

    # 更新显示名
    if new_display:
        update_user(current_username, display_name=new_display)
    
    # 更新用户名（需要额外处理）
    if new_username and new_username != current_username:
        existing_user = get_user_by_username(new_username)
        if existing_user:
            return jsonify({"error": "用户名已存在"}), 400
        
        # 在数据库中更新用户名
        with get_db() as conn:
            conn.execute(
                'UPDATE users SET username = ?, updated_at = CURRENT_TIMESTAMP WHERE username = ?',
                (new_username, current_username)
            )
            conn.commit()
        
        session['username'] = new_username

    return jsonify({"success": True})

@app.route('/api/admin/password', methods=['PUT'])
def change_admin_password():
    if 'username' not in session:
        return jsonify({"error": "未授权"}), 401
    
    data = request.get_json(force=True) or {}
    current_password = str(data.get('current_password', '')).strip()
    new_password = str(data.get('new_password', '')).strip()
    
    if not current_password or not new_password:
        return jsonify({"error": "参数不完整"}), 400
    
    user = get_user_by_username(session['username'])
    if not user or not check_password_hash(user['password'], current_password):
        return jsonify({"error": "当前密码错误"}), 400
    
    # 更新密码
    new_password_hash = generate_password_hash(new_password)
    update_user(session['username'], password=new_password_hash)
    
    return jsonify({"success": True})

@app.route('/api/admin/avatar', methods=['POST'])
def upload_admin_avatar():
    if 'username' not in session:
        return jsonify({"error": "未授权"}), 401
    
    if 'avatar' not in request.files:
        return jsonify({"error": "未找到上传文件"}), 400
    
    file = request.files['avatar']
    if file.filename == '':
        return jsonify({"error": "文件名为空"}), 400
    
    if not _allowed_file(file.filename):
        return jsonify({"error": "不支持的文件类型"}), 400

    filename = secure_filename(file.filename)
    name, ext = os.path.splitext(filename)
    save_dir = os.path.join('static', 'uploads', 'avatars')
    os.makedirs(save_dir, exist_ok=True)
    new_filename = f"{session['username']}_{secrets.token_hex(4)}{ext}"
    save_path = os.path.join(save_dir, new_filename)
    file.save(save_path)

    # 更新用户头像URL
    rel_url = f"/static/uploads/avatars/{new_filename}"
    update_user(session['username'], avatar=rel_url)

    return jsonify({"success": True, "avatar_url": rel_url})



if __name__ == '__main__':
    print("=" * 60)
    print("🚀 ACM算法研究实验室管理系统")
    print("=" * 60)
    print("🌐 访问地址:")
    print("   前台: http://127.0.0.1:5000")
    print("   后台: http://127.0.0.1:5000/admin")
    print("👤 默认管理员账号:")
    print("   用户名: admin")
    print("   密码: admin123")
    print("=" * 60)
    
    # 创建新的数据库表
    with app.app_context():
        db.create_all()
        print("📊 数据库表初始化完成")
        
        # 记录程序启动
        try:
            from api.analytics import record_program_start, reset_session_statistics
            record_program_start()
            print("📈 访问统计系统已启动")
            
            # 重置当前会话的统计数据
            reset_session_statistics()
            print("🔄 会话统计数据已重置")
        except Exception as e:
            print(f"访问统计系统启动失败: {e}")
    
    # 注册程序退出时的清理函数
    import atexit
    def cleanup():
        try:
            with app.app_context():
                from api.analytics import record_program_stop, save_session_history
                # 保存会话历史数据
                save_session_history()
                print("💾 会话历史数据已保存")
                
                # 记录程序停止
                record_program_stop()
                print("📉 程序运行记录已更新")
        except Exception as e:
            print(f"程序停止记录失败: {e}")
    
    atexit.register(cleanup)
    
    # 开发环境启用调试模式，禁用自动重载以避免watchdog兼容性问题
    import os
    debug_mode = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    socketio.run(app, debug=debug_mode, host='0.0.0.0', port=5000, use_reloader=False)