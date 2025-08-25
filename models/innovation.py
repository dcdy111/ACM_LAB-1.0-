from . import db
from datetime import datetime

class InnovationStats(db.Model):
    """项目统计模型"""
    __tablename__ = 'innovation_stats'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='统计项名称')
    value = db.Column(db.Integer, default=0, comment='统计数值')
    icon = db.Column(db.String(100), comment='图标类名')
    description = db.Column(db.String(200), comment='描述文本')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'value': self.value,
            'icon': self.icon,
            'description': self.description,
            'status': self.status,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class ProjectField(db.Model):
    """项目领域分布模型"""
    __tablename__ = 'project_fields'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, comment='领域名称')
    percentage = db.Column(db.Integer, default=0, comment='百分比')
    color = db.Column(db.String(20), default='#6C63FF', comment='显示颜色')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'percentage': self.percentage,
            'color': self.color,
            'status': self.status,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class Achievement(db.Model):
    """成果与荣誉模型"""
    __tablename__ = 'achievements'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, comment='成果标题')
    type = db.Column(db.String(50), nullable=False, comment='类型: award/patent')
    description = db.Column(db.Text, comment='描述内容')
    date = db.Column(db.Date, comment='获得时间')
    icon = db.Column(db.String(100), comment='图标类名')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    
    # 扩展字段，用于不同类型的特殊信息
    extra_data = db.Column(db.JSON, comment='扩展数据（如专利数量、进度等）')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'type': self.type,
            'description': self.description,
            'date': self.date.isoformat() if self.date else None,
            'icon': self.icon,
            'status': self.status,
            'sort_order': self.sort_order,
            'extra_data': self.extra_data,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class InnovationCarousel(db.Model):
    """科创轮播图模型"""
    __tablename__ = 'innovation_carousel'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, comment='轮播图标题')
    description = db.Column(db.Text, comment='描述内容')
    image_url = db.Column(db.String(500), comment='图片URL')
    image_file = db.Column(db.String(255), comment='上传的图片文件名')
    link_url = db.Column(db.String(500), comment='链接地址')
    status = db.Column(db.String(20), default='active', comment='状态: active/inactive')
    sort_order = db.Column(db.Integer, default=0, comment='排序顺序')
    
    # 显示设置
    text_position = db.Column(db.String(50), default='bottom-left', comment='文字位置: bottom-left/bottom-right/center')
    overlay_opacity = db.Column(db.Float, default=0.3, comment='遮罩透明度')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'image_url': self.image_url,
            'image_file': self.image_file,
            'link_url': self.link_url,
            'status': self.status,
            'sort_order': self.sort_order,
            'text_position': self.text_position,
            'overlay_opacity': self.overlay_opacity,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @property
    def image_display_url(self):
        """获取图片显示URL"""
        if self.image_file:
            return f'/static/uploads/carousel/{self.image_file}'
        elif self.image_url:
            return self.image_url
        else:
            return '/static/images/default-carousel.jpg' 