from . import db
from datetime import datetime

class TeamLeader(db.Model):
    """团队核心领导模型"""
    __tablename__ = 'team_leaders'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='姓名')
    position = db.Column(db.String(100), nullable=False, comment='职位')
    description = db.Column(db.Text, comment='个人简介')
    image_url = db.Column(db.String(500), comment='头像URL')
    email = db.Column(db.String(100), comment='邮箱')
    google_scholar = db.Column(db.String(200), comment='Google Scholar链接')
    github = db.Column(db.String(200), comment='GitHub链接')
    border_color = db.Column(db.String(20), default='primary', comment='头像边框颜色: primary/secondary/accent')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'position': self.position,
            'description': self.description,
            'image_url': self.image_url,
            'email': self.email,
            'google_scholar': self.google_scholar,
            'github': self.github,
            'border_color': self.border_color,
            'status': self.status,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        } 