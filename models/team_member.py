from . import db
from datetime import datetime

class TeamMember(db.Model):
    """团队成员模型（用于管理后台）"""
    __tablename__ = 'team_members'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='姓名')
    group = db.Column(db.String(50), nullable=False, comment='组别：算法组/项目组')
    position = db.Column(db.String(100), comment='角色/职位')
    role = db.Column(db.String(100), comment='角色（同position）')
    status = db.Column(db.String(20), default='在职', comment='状态：在职/试用期')
    desc = db.Column(db.Text, comment='个人简介')
    img = db.Column(db.String(500), comment='头像URL')
    qq = db.Column(db.String(50), comment='QQ号')
    wechat = db.Column(db.String(50), comment='微信号')
    email = db.Column(db.String(100), comment='邮箱')
    order_index = db.Column(db.Integer, default=0, comment='排序索引')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'group': self.group,
            'position': self.position or self.role,  # 兼容两个字段
            'role': self.role or self.position,      # 兼容两个字段
            'status': self.status,
            'desc': self.desc,
            'img': self.img,
            'qq': self.qq,
            'wechat': self.wechat,
            'email': self.email,
            'order_index': self.order_index,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<TeamMember {self.name}>' 