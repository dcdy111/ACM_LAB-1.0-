from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
from models import db
from models.innovation import InnovationStats, ProjectField, Achievement, InnovationCarousel
from socket_utils import notify_page_refresh

innovation_bp = Blueprint('innovation', __name__, url_prefix='/api/innovation')

# 允许的图片文件扩展名
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def ensure_upload_dir():
    """确保上传目录存在"""
    upload_dir = os.path.join(current_app.static_folder, 'uploads', 'carousel')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    return upload_dir

# ============ 项目统计管理 ============

@innovation_bp.route('/stats', methods=['GET'])
def get_stats():
    """获取项目统计列表"""
    try:
        stats = InnovationStats.query.order_by(InnovationStats.sort_order.asc()).all()
        return jsonify([stat.to_dict() for stat in stats])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/stats', methods=['POST'])
def create_stats():
    """创建项目统计"""
    try:
        data = request.json
        
        # 获取最大排序值
        max_sort = db.session.query(db.func.max(InnovationStats.sort_order)).scalar() or 0
        
        stats = InnovationStats(
            name=data.get('name'),
            value=data.get('value', 0),
            icon=data.get('icon'),
            description=data.get('description'),
            status=data.get('status', 'active'),
            sort_order=max_sort + 1
        )
        
        db.session.add(stats)
        db.session.commit()
        
        return jsonify(stats.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/stats/<int:stats_id>', methods=['PUT'])
def update_stats(stats_id):
    """更新项目统计"""
    try:
        stats = InnovationStats.query.get_or_404(stats_id)
        data = request.json
        
        stats.name = data.get('name', stats.name)
        stats.value = data.get('value', stats.value)
        stats.icon = data.get('icon', stats.icon)
        stats.description = data.get('description', stats.description)
        stats.status = data.get('status', stats.status)
        stats.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify(stats.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/stats/<int:stats_id>', methods=['DELETE'])
def delete_stats(stats_id):
    """删除项目统计"""
    try:
        stats = InnovationStats.query.get_or_404(stats_id)
        db.session.delete(stats)
        db.session.commit()
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/stats/reorder', methods=['POST'])
def reorder_stats():
    """重新排序项目统计"""
    try:
        data = request.json
        stats_ids = data.get('stats_ids', [])
        
        for index, stats_id in enumerate(stats_ids):
            stats = InnovationStats.query.get(stats_id)
            if stats:
                stats.sort_order = index
                stats.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({'message': '排序保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ============ 项目领域分布管理 ============

@innovation_bp.route('/fields', methods=['GET'])
def get_fields():
    """获取项目领域列表"""
    try:
        fields = ProjectField.query.order_by(ProjectField.sort_order.asc()).all()
        return jsonify([field.to_dict() for field in fields])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/fields', methods=['POST'])
def create_field():
    """创建项目领域"""
    try:
        data = request.json
        
        # 获取最大排序值
        max_sort = db.session.query(db.func.max(ProjectField.sort_order)).scalar() or 0
        
        field = ProjectField(
            name=data.get('name'),
            percentage=data.get('percentage', 0),
            color=data.get('color', '#6C63FF'),
            status=data.get('status', 'active'),
            sort_order=max_sort + 1
        )
        
        db.session.add(field)
        db.session.commit()
        
        return jsonify(field.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/fields/<int:field_id>', methods=['PUT'])
def update_field(field_id):
    """更新项目领域"""
    try:
        field = ProjectField.query.get_or_404(field_id)
        data = request.json
        
        field.name = data.get('name', field.name)
        field.percentage = data.get('percentage', field.percentage)
        field.color = data.get('color', field.color)
        field.status = data.get('status', field.status)
        field.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify(field.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/fields/<int:field_id>', methods=['DELETE'])
def delete_field(field_id):
    """删除项目领域"""
    try:
        field = ProjectField.query.get_or_404(field_id)
        db.session.delete(field)
        db.session.commit()
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/fields/reorder', methods=['POST'])
def reorder_fields():
    """重新排序项目领域"""
    try:
        data = request.json
        field_ids = data.get('field_ids', [])
        
        for index, field_id in enumerate(field_ids):
            field = ProjectField.query.get(field_id)
            if field:
                field.sort_order = index
                field.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({'message': '排序保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ============ 成果与荣誉管理 ============

@innovation_bp.route('/achievements', methods=['GET'])
def get_achievements():
    """获取成果与荣誉列表"""
    try:
        achievements = Achievement.query.order_by(Achievement.sort_order.asc()).all()
        return jsonify([achievement.to_dict() for achievement in achievements])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/achievements', methods=['POST'])
def create_achievement():
    """创建成果与荣誉"""
    try:
        data = request.json
        
        # 获取最大排序值
        max_sort = db.session.query(db.func.max(Achievement.sort_order)).scalar() or 0
        
        achievement = Achievement(
            title=data.get('title'),
            type=data.get('type'),
            description=data.get('description'),
            date=datetime.strptime(data.get('date'), '%Y-%m-%d').date() if data.get('date') else None,
            icon=data.get('icon'),
            status=data.get('status', 'active'),
            extra_data=data.get('extra_data'),
            sort_order=max_sort + 1
        )
        
        db.session.add(achievement)
        db.session.commit()
        
        return jsonify(achievement.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/achievements/<int:achievement_id>', methods=['PUT'])
def update_achievement(achievement_id):
    """更新成果与荣誉"""
    try:
        achievement = Achievement.query.get_or_404(achievement_id)
        data = request.json
        
        achievement.title = data.get('title', achievement.title)
        achievement.type = data.get('type', achievement.type)
        achievement.description = data.get('description', achievement.description)
        if data.get('date'):
            achievement.date = datetime.strptime(data.get('date'), '%Y-%m-%d').date()
        achievement.icon = data.get('icon', achievement.icon)
        achievement.status = data.get('status', achievement.status)
        achievement.extra_data = data.get('extra_data', achievement.extra_data)
        achievement.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify(achievement.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/achievements/<int:achievement_id>', methods=['DELETE'])
def delete_achievement(achievement_id):
    """删除成果与荣誉"""
    try:
        achievement = Achievement.query.get_or_404(achievement_id)
        db.session.delete(achievement)
        db.session.commit()
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/achievements/reorder', methods=['POST'])
def reorder_achievements():
    """重新排序成果与荣誉"""
    try:
        data = request.json
        achievement_ids = data.get('achievement_ids', [])
        
        for index, achievement_id in enumerate(achievement_ids):
            achievement = Achievement.query.get(achievement_id)
            if achievement:
                achievement.sort_order = index
                achievement.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({'message': '排序保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ============ 轮播图管理 ============

@innovation_bp.route('/carousel', methods=['GET'])
def get_carousel():
    """获取轮播图列表"""
    try:
        carousels = InnovationCarousel.query.order_by(InnovationCarousel.sort_order.asc()).all()
        result = []
        for carousel in carousels:
            carousel_dict = carousel.to_dict()
            carousel_dict['image_display_url'] = carousel.image_display_url
            result.append(carousel_dict)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/carousel', methods=['POST'])
def create_carousel():
    """创建轮播图"""
    try:
        data = request.json
        
        # 获取最大排序值
        max_sort = db.session.query(db.func.max(InnovationCarousel.sort_order)).scalar() or 0
        
        carousel = InnovationCarousel(
            title=data.get('title'),
            description=data.get('description'),
            image_url=data.get('image_url'),
            link_url=data.get('link_url'),
            status=data.get('status', 'active'),
            text_position=data.get('text_position', 'bottom-left'),
            overlay_opacity=data.get('overlay_opacity', 0.3),
            sort_order=max_sort + 1
        )
        
        db.session.add(carousel)
        db.session.commit()
        
        result = carousel.to_dict()
        result['image_display_url'] = carousel.image_display_url
        
        # 通知前端刷新主页轮播图
        notify_page_refresh('home', {'created': True, 'carousel': result})
        
        return jsonify(result), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/carousel/<int:carousel_id>', methods=['PUT'])
def update_carousel(carousel_id):
    """更新轮播图"""
    try:
        carousel = InnovationCarousel.query.get_or_404(carousel_id)
        data = request.json
        
        carousel.title = data.get('title', carousel.title)
        carousel.description = data.get('description', carousel.description)
        carousel.image_url = data.get('image_url', carousel.image_url)
        carousel.link_url = data.get('link_url', carousel.link_url)
        carousel.status = data.get('status', carousel.status)
        carousel.text_position = data.get('text_position', carousel.text_position)
        carousel.overlay_opacity = data.get('overlay_opacity', carousel.overlay_opacity)
        carousel.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        result = carousel.to_dict()
        result['image_display_url'] = carousel.image_display_url
        
        # 通知前端刷新主页轮播图
        notify_page_refresh('home', {'updated': True, 'carousel': result})
        
        return jsonify(result)
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/carousel/<int:carousel_id>', methods=['DELETE'])
def delete_carousel(carousel_id):
    """删除轮播图"""
    try:
        carousel = InnovationCarousel.query.get_or_404(carousel_id)
        
        # 删除关联的图片文件
        if carousel.image_file:
            try:
                upload_dir = ensure_upload_dir()
                file_path = os.path.join(upload_dir, carousel.image_file)
                if os.path.exists(file_path):
                    os.remove(file_path)
            except:
                pass  # 忽略文件删除错误
        
        db.session.delete(carousel)
        db.session.commit()
        
        # 通知前端刷新主页轮播图
        notify_page_refresh('home', {'deleted': True, 'carousel_id': carousel_id})
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/carousel/reorder', methods=['POST'])
def reorder_carousel():
    """重新排序轮播图"""
    try:
        data = request.json
        carousel_ids = data.get('carousel_ids', [])
        
        for index, carousel_id in enumerate(carousel_ids):
            carousel = InnovationCarousel.query.get(carousel_id)
            if carousel:
                carousel.sort_order = index
                carousel.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        # 通知前端刷新主页轮播图
        notify_page_refresh('home', {'reordered': True})
        
        return jsonify({'message': '排序保存成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/carousel/upload', methods=['POST'])
def upload_carousel_image():
    """上传轮播图图片"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有选择文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        if file and allowed_file(file.filename):
            # 生成唯一文件名
            filename = secure_filename(file.filename)
            name, ext = os.path.splitext(filename)
            unique_filename = f"{uuid.uuid4().hex}{ext}"
            
            # 确保上传目录存在
            upload_dir = ensure_upload_dir()
            file_path = os.path.join(upload_dir, unique_filename)
            
            # 保存文件
            file.save(file_path)
            
            # 返回文件信息
            return jsonify({
                'filename': unique_filename,
                'url': f'/static/uploads/carousel/{unique_filename}',
                'message': '上传成功'
            })
        else:
            return jsonify({'error': '不支持的文件格式'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ 前端数据接口 ============

def create_utf8_json_response(data):
    """创建UTF-8编码的JSON响应"""
    from flask import Response
    import json
    json_str = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return Response(json_str, content_type='application/json; charset=utf-8')

@innovation_bp.route('/frontend/stats', methods=['GET'])
def get_frontend_stats():
    """获取前端显示的项目统计"""
    try:
        stats = InnovationStats.query.filter_by(status='active').order_by(InnovationStats.sort_order.asc()).all()
        return create_utf8_json_response([stat.to_dict() for stat in stats])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/frontend/fields', methods=['GET'])
def get_frontend_fields():
    """获取前端显示的项目领域分布"""
    try:
        fields = ProjectField.query.filter_by(status='active').order_by(ProjectField.sort_order.asc()).all()
        return create_utf8_json_response([field.to_dict() for field in fields])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/frontend/achievements', methods=['GET'])
def get_frontend_achievements():
    """获取前端显示的成果与荣誉"""
    try:
        achievements = Achievement.query.filter_by(status='active').order_by(Achievement.sort_order.asc()).all()
        
        # 按类型分组
        result = {
            'awards': [],
            'patents': []
        }
        
        for achievement in achievements:
            achievement_dict = achievement.to_dict()
            if achievement.type == 'award':
                result['awards'].append(achievement_dict)
            elif achievement.type == 'patent':
                result['patents'].append(achievement_dict)
        
        return create_utf8_json_response(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_bp.route('/frontend/carousel', methods=['GET'])
def get_frontend_carousel():
    """获取前端显示的轮播图"""
    try:
        carousels = InnovationCarousel.query.filter_by(status='active').order_by(InnovationCarousel.sort_order.asc()).all()
        result = []
        for carousel in carousels:
            carousel_dict = carousel.to_dict()
            carousel_dict['image_display_url'] = carousel.image_display_url
            result.append(carousel_dict)
        
        return create_utf8_json_response(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500 