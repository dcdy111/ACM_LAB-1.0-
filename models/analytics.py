from models import db
from datetime import datetime
import json

class VisitRecord(db.Model):
    """访问记录表"""
    __tablename__ = 'visit_records'
    
    id = db.Column(db.Integer, primary_key=True)
    ip_address = db.Column(db.String(45), nullable=False)  # 支持IPv6
    user_agent = db.Column(db.Text)
    page_url = db.Column(db.String(500), nullable=False)
    referer = db.Column(db.String(500))
    visit_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    session_id = db.Column(db.String(128))
    is_unique_visitor = db.Column(db.Boolean, default=False)  # 是否为当日首次访问
    
    def to_dict(self):
        return {
            'id': self.id,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'page_url': self.page_url,
            'referer': self.referer,
            'visit_time': self.visit_time.strftime('%Y-%m-%d %H:%M:%S') if self.visit_time else None,
            'session_id': self.session_id,
            'is_unique_visitor': self.is_unique_visitor
        }

class SiteStatistics(db.Model):
    """网站统计表"""
    __tablename__ = 'site_statistics'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True)  # 统计日期
    total_visits = db.Column(db.Integer, default=0)  # 总访问次数
    unique_visitors = db.Column(db.Integer, default=0)  # 独立访客数
    page_views = db.Column(db.Integer, default=0)  # 页面浏览量
    bounce_rate = db.Column(db.Float, default=0.0)  # 跳出率
    avg_session_duration = db.Column(db.Float, default=0.0)  # 平均会话时长（秒）
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.strftime('%Y-%m-%d') if self.date else None,
            'total_visits': self.total_visits,
            'unique_visitors': self.unique_visitors,
            'page_views': self.page_views,
            'bounce_rate': self.bounce_rate,
            'avg_session_duration': self.avg_session_duration,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }

class ProgramRunRecord(db.Model):
    """程序运行记录表"""
    __tablename__ = 'program_run_records'
    
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)  # 程序结束时间，如果为空则表示正在运行
    duration = db.Column(db.Float)  # 运行时长（秒）
    version = db.Column(db.String(50))  # 程序版本
    status = db.Column(db.String(20), default='running')  # running, stopped, crashed
    pid = db.Column(db.Integer)  # 进程ID
    host_info = db.Column(db.Text)  # 主机信息（JSON格式）
    
    def to_dict(self):
        return {
            'id': self.id,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'duration': self.duration,
            'version': self.version,
            'status': self.status,
            'pid': self.pid,
            'host_info': json.loads(self.host_info) if self.host_info else None
        }

class GlobalStatistics(db.Model):
    """全局统计表（存储网站整体统计数据）"""
    __tablename__ = 'global_statistics'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), nullable=False, unique=True)
    value = db.Column(db.Text)  # JSON格式存储复杂数据
    description = db.Column(db.String(500))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        try:
            value = json.loads(self.value) if self.value else None
        except json.JSONDecodeError:
            value = self.value
            
        return {
            'id': self.id,
            'key': self.key,
            'value': value,
            'description': self.description,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        } 