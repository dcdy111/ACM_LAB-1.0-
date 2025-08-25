"""
数据库工具模块
用于提供数据库连接功能，避免循环导入问题
"""

import sqlite3
import os
from contextlib import contextmanager

def get_db_path():
    """获取数据库文件路径"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acm_lab.db')
    return db_path

@contextmanager
def get_db():
    """
    获取数据库连接的上下文管理器
    
    Yields:
        sqlite3.Connection: 数据库连接对象
    """
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # 使结果可以通过列名访问
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    """初始化数据库表结构"""
    with get_db() as conn:
        # 创建用户表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'admin',
                display_name TEXT,
                avatar TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建团队成员表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                position TEXT,
                description TEXT,
                image_url TEXT,
                qq TEXT,
                wechat TEXT,
                email TEXT,
                group_name TEXT DEFAULT '算法组',
                status TEXT DEFAULT '在职',
                order_index INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建研究项目表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS research_projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT '人工智能',
                description TEXT,
                members TEXT,
                order_index INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建论文表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                authors TEXT,
                journal TEXT,
                year INTEGER,
                abstract TEXT,
                category TEXT DEFAULT 'theory',
                citation_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'published',
                order_index INTEGER DEFAULT 0,
                pdf_url TEXT,
                doi TEXT,
                code_url TEXT,
                video_url TEXT,
                demo_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建算法表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS algorithms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                description TEXT,
                author TEXT,
                complexity TEXT,
                code_url TEXT,
                demo_url TEXT,
                order_index INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建科创项目表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS innovation_projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                image_url TEXT,
                category TEXT DEFAULT '国家级创新创业项目',
                tags TEXT,
                detail_url TEXT,
                status TEXT DEFAULT 'active',
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建团队核心领导表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS team_leaders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                position TEXT NOT NULL,
                description TEXT,
                image_url TEXT,
                email TEXT,
                google_scholar TEXT,
                github TEXT,
                border_color TEXT DEFAULT 'primary',
                status TEXT DEFAULT 'active',
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建通知表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                raw_content TEXT,
                author TEXT,
                category TEXT DEFAULT '实验室制度',
                tags TEXT,
                excerpt TEXT,
                publish_date DATE,
                word_count INTEGER DEFAULT 0,
                reading_time INTEGER DEFAULT 5,
                status TEXT DEFAULT 'published',
                source_type TEXT DEFAULT 'online',
                source_file TEXT,
                card_style TEXT,
                order_index INTEGER DEFAULT 0,
                view_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建上传文件记录表
        conn.execute('''
            CREATE TABLE IF NOT EXISTS uploaded_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                notification_id INTEGER,
                original_filename TEXT,
                stored_filename TEXT,
                file_size INTEGER,
                upload_status TEXT DEFAULT 'success',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (notification_id) REFERENCES notifications (id) ON DELETE CASCADE
            )
        ''')
        
        # 检查并添加缺失的字段
        try:
            conn.execute('SELECT created_at FROM team_members LIMIT 1')
        except sqlite3.OperationalError:
            conn.execute('ALTER TABLE team_members ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
            print("已添加created_at字段到team_members表")
        
        try:
            conn.execute('SELECT updated_at FROM team_members LIMIT 1')
        except sqlite3.OperationalError:
            conn.execute('ALTER TABLE team_members ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
            print("已添加updated_at字段到team_members表")
        
        conn.commit()
        print("数据库初始化完成") 