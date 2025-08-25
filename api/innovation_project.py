from flask import Blueprint, request, jsonify
from models import db
from models.innovation_project import InnovationProject
import os
from werkzeug.utils import secure_filename
from socket_utils import notify_page_refresh

innovation_project_bp = Blueprint('innovation_project', __name__)

# 文件上传配置
UPLOAD_FOLDER = 'static/uploads/innovation_projects'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@innovation_project_bp.route('/api/innovation-projects', methods=['GET'])
def get_innovation_projects():
    """获取所有科创成果"""
    try:
        projects = InnovationProject.query.filter_by(status='active').order_by(InnovationProject.sort_order).all()
        return jsonify([project.to_dict() for project in projects])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects/admin', methods=['GET'])
def get_innovation_projects_admin():
    """管理员获取所有科创成果（包括非活跃状态）"""
    try:
        projects = InnovationProject.query.order_by(InnovationProject.sort_order).all()
        return jsonify([project.to_dict() for project in projects])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects', methods=['POST'])
def create_innovation_project():
    """创建新的科创成果"""
    try:
        data = request.get_json()
        
        # 获取最大排序值
        max_order = db.session.query(db.func.max(InnovationProject.sort_order)).scalar() or 0
        
        project = InnovationProject(
            title=data['title'],
            description=data.get('description', ''),
            image_url=data.get('image_url', ''),
            category=data.get('category', '国家级创新创业项目'),
            tags=data.get('tags', ''),
            detail_url=data.get('detail_url', ''),
            status=data.get('status', 'active'),
            sort_order=max_order + 1
        )
        
        db.session.add(project)
        db.session.commit()
        
        # 通知前端刷新创新项目页面
        notify_page_refresh('innovation', project.to_dict())
        
        return jsonify(project.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects/<int:project_id>', methods=['PUT'])
def update_innovation_project(project_id):
    """更新科创成果信息"""
    try:
        project = InnovationProject.query.get_or_404(project_id)
        data = request.get_json()
        
        project.title = data['title']
        project.description = data.get('description', '')
        project.image_url = data.get('image_url', '')
        project.category = data.get('category', '国家级创新创业项目')
        project.tags = data.get('tags', '')
        project.detail_url = data.get('detail_url', '')
        project.status = data.get('status', 'active')
        
        db.session.commit()
        
        # 通知前端刷新创新项目页面
        notify_page_refresh('innovation', project.to_dict())
        
        return jsonify(project.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects/<int:project_id>', methods=['DELETE'])
def delete_innovation_project(project_id):
    """删除科创成果"""
    try:
        project = InnovationProject.query.get_or_404(project_id)
        db.session.delete(project)
        db.session.commit()
        
        # 通知前端刷新创新项目页面
        notify_page_refresh('innovation', {'deleted': True, 'project_id': project_id})
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects/reorder', methods=['POST'])
def reorder_innovation_projects():
    """重新排序科创成果"""
    try:
        data = request.get_json()
        project_ids = data.get('project_ids', [])
        
        for index, project_id in enumerate(project_ids):
            project = InnovationProject.query.get(project_id)
            if project:
                project.sort_order = index + 1
        
        db.session.commit()
        
        # 通知前端刷新创新项目页面
        notify_page_refresh('innovation', {'reordered': True})
        
        return jsonify({'message': '排序更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@innovation_project_bp.route('/api/innovation-projects/upload', methods=['POST'])
def upload_project_image():
    """上传科创成果图片"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        if file and allowed_file(file.filename):
            # 确保上传目录存在
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            filename = secure_filename(file.filename)
            # 添加时间戳避免文件名冲突
            import time
            timestamp = int(time.time())
            filename = f"{timestamp}_{filename}"
            
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            
            # 返回相对路径
            relative_path = f"/static/uploads/innovation_projects/{filename}"
            return jsonify({'image_url': relative_path})
        
        return jsonify({'error': '不支持的文件类型'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500 