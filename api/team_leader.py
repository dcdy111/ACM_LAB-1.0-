from flask import Blueprint, request, jsonify
from models import db
from models.team_leader import TeamLeader
import os
from werkzeug.utils import secure_filename
# 导入Socket.IO通知工具
from socket_utils import notify_team_update

team_leader_bp = Blueprint('team_leader', __name__)

# 文件上传配置
UPLOAD_FOLDER = 'static/uploads/team_leaders'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@team_leader_bp.route('/api/team-leaders', methods=['GET'])
def get_team_leaders():
    """获取所有团队核心领导"""
    try:
        leaders = TeamLeader.query.filter_by(status='active').order_by(TeamLeader.sort_order).all()
        return jsonify([leader.to_dict() for leader in leaders])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders/admin', methods=['GET'])
def get_team_leaders_admin():
    """管理员获取所有团队核心领导（包括非活跃状态）"""
    try:
        leaders = TeamLeader.query.order_by(TeamLeader.sort_order).all()
        return jsonify([leader.to_dict() for leader in leaders])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders', methods=['POST'])
def create_team_leader():
    """创建新的团队核心领导"""
    try:
        data = request.get_json()
        
        # 获取最大排序值
        max_order = db.session.query(db.func.max(TeamLeader.sort_order)).scalar() or 0
        
        leader = TeamLeader(
            name=data['name'],
            position=data['position'],
            description=data.get('description', ''),
            image_url=data.get('image_url', ''),
            email=data.get('email', ''),
            google_scholar=data.get('google_scholar', ''),
            github=data.get('github', ''),
            border_color=data.get('border_color', 'primary'),
            status=data.get('status', 'active'),
            sort_order=max_order + 1
        )
        
        db.session.add(leader)
        db.session.commit()
        
        # 发送Socket.IO通知
        notify_team_update({
            'type': 'team_leader_created',
            'data': leader.to_dict(),
            'message': f'新增团队核心领导：{leader.name}'
        })
        
        return jsonify(leader.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders/<int:leader_id>', methods=['PUT'])
def update_team_leader(leader_id):
    """更新团队核心领导信息"""
    try:
        leader = TeamLeader.query.get_or_404(leader_id)
        data = request.get_json()
        
        leader.name = data['name']
        leader.position = data['position']
        leader.description = data.get('description', '')
        leader.image_url = data.get('image_url', '')
        leader.email = data.get('email', '')
        leader.google_scholar = data.get('google_scholar', '')
        leader.github = data.get('github', '')
        leader.border_color = data.get('border_color', 'primary')
        leader.status = data.get('status', 'active')
        
        db.session.commit()
        
        # 发送Socket.IO通知
        notify_team_update({
            'type': 'team_leader_updated',
            'data': leader.to_dict(),
            'message': f'更新团队核心领导：{leader.name}'
        })
        
        return jsonify(leader.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders/<int:leader_id>', methods=['DELETE'])
def delete_team_leader(leader_id):
    """删除团队核心领导"""
    try:
        leader = TeamLeader.query.get_or_404(leader_id)
        leader_name = leader.name  # 保存名称用于通知
        db.session.delete(leader)
        db.session.commit()
        
        # 发送Socket.IO通知
        notify_team_update({
            'type': 'team_leader_deleted',
            'data': {'id': leader_id, 'name': leader_name},
            'message': f'删除团队核心领导：{leader_name}'
        })
        
        return jsonify({'message': '删除成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders/reorder', methods=['POST'])
def reorder_team_leaders():
    """重新排序团队核心领导"""
    try:
        data = request.get_json()
        leader_ids = data.get('leader_ids', [])
        
        for index, leader_id in enumerate(leader_ids):
            leader = TeamLeader.query.get(leader_id)
            if leader:
                leader.sort_order = index + 1
        
        db.session.commit()
        
        # 发送Socket.IO通知
        notify_team_update({
            'type': 'team_leader_reordered',
            'data': {'leader_ids': leader_ids},
            'message': '团队核心领导排序已更新'
        })
        
        return jsonify({'message': '排序更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@team_leader_bp.route('/api/team-leaders/upload', methods=['POST'])
def upload_leader_image():
    """上传团队核心领导头像"""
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
            relative_path = f"/static/uploads/team_leaders/{filename}"
            return jsonify({'image_url': relative_path})
        
        return jsonify({'error': '不支持的文件类型'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500 