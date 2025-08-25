from . import db
from datetime import datetime

class ResearchProject(db.Model):
    """研究项目模型"""
    __tablename__ = 'research_projects'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, comment='项目标题')
    category = db.Column(db.String(50), nullable=False, comment='类别：人工智能/系统/理论/应用')
    desc = db.Column(db.Text, comment='项目描述')
    members = db.Column(db.Text, comment='成员标签，逗号分隔')
    order_index = db.Column(db.Integer, default=0, comment='排序索引')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        # 处理members字段
        members_list = []
        if self.members:
            members_list = [m.strip() for m in self.members.split(',') if m.strip()]
        
        return {
            'id': self.id,
            'title': self.title,
            'category': self.category,
            'desc': self.desc,
            'members': members_list,
            'order_index': self.order_index,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<ResearchProject {self.title}>' 