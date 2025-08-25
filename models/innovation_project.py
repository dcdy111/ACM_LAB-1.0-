from . import db
from datetime import datetime

class InnovationProject(db.Model):
    """科创成果模型"""
    __tablename__ = 'innovation_projects'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, comment='项目标题')
    description = db.Column(db.Text, comment='项目描述')
    image_url = db.Column(db.String(500), comment='项目图片URL')
    category = db.Column(db.String(50), default='国家级创新创业项目', comment='项目类别')
    tags = db.Column(db.Text, comment='技术标签，逗号分隔')
    detail_url = db.Column(db.String(500), comment='详情链接')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'image_url': self.image_url,
            'category': self.category,
            'tags': self.tags,
            'detail_url': self.detail_url,
            'status': self.status,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        } 