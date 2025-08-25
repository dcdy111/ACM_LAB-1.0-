#!/usr/bin/env python3
"""
团队成员管理API - 重写版本
参考研究领域管理的成功实现
"""

from flask import Blueprint, request, jsonify, session
from db_utils import get_db
from socket_utils import notify_page_refresh
import logging
import json

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

team_bp = Blueprint('team', __name__)

@team_bp.route('/api/team', methods=['GET'])
def get_team_members():
    """获取所有团队成员"""
    try:
        with get_db() as conn:
            rows = conn.execute('SELECT * FROM team_members ORDER BY order_index ASC, created_at DESC').fetchall()
            team_data = []
            for member in rows:
                team_data.append({
                    'id': member['id'],
                    'name': member['name'],
                    'position': member['position'] or '',
                    'role': member['position'] or '',
                    'desc': member['description'],
                    'description': member['description'],
                    'img': member['image_url'] or '',
                    'image_url': member['image_url'] or '',
                    'qq': member['qq'],
                    'wechat': member['wechat'],
                    'email': member['email'],
                    'group': member['group_name'] if member['group_name'] else '算法组',
                    'group_name': member['group_name'] if member['group_name'] else '算法组',
                    'status': member['status'] if member['status'] else '在职',
                    'order_index': member['order_index'] if member['order_index'] is not None else 0,
                    'created_at': member['created_at'],
                    'updated_at': member['updated_at']
                })
            logger.info(f"获取团队成员成功，共{len(team_data)}位成员")
            return jsonify(team_data), 200
    except Exception as e:
        logger.error(f"获取团队成员失败: {e}")
        return jsonify({'error': '获取团队成员失败'}), 500

@team_bp.route('/api/team', methods=['POST'])
def create_team_member():
    """创建新团队成员"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        name = str(data.get('name', '')).strip()
        position = str(data.get('position', '')).strip()
        description = str(data.get('description', '')).strip()
        image_url = str(data.get('image_url', '')).strip()
        qq = str(data.get('qq', '')).strip()
        wechat = str(data.get('wechat', '')).strip()
        email = str(data.get('email', '')).strip()
        group_name = str(data.get('group', '算法组')).strip()
        status = str(data.get('status', '在职')).strip()
        
        # 如果没有position但有role，使用role作为position
        if not position and data.get('role'):
            position = str(data.get('role', '')).strip()
        
        # 如果没有image_url但有img，使用img作为image_url
        if not image_url and data.get('img'):
            image_url = str(data.get('img', '')).strip()
        
        if not name:
            return jsonify({"error": "姓名不能为空"}), 400
        
        if not position:
            return jsonify({"error": "职位不能为空"}), 400
        
        with get_db() as conn:
            # 获取当前最大排序索引
            max_order = conn.execute('SELECT COALESCE(MAX(order_index), 0) FROM team_members').fetchone()[0]
            new_order = max_order + 1
            
            cursor = conn.execute('''
                INSERT INTO team_members (name, position, description, image_url, qq, wechat, email, group_name, status, order_index)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, position, description, image_url, qq, wechat, email, group_name, status, new_order))
            
            member_id = cursor.lastrowid
            conn.commit()
            
            # 返回新创建的成员信息
            member_data = {
                'id': member_id,
                'name': name,
                'position': position,
                'role': position,
                'desc': description,
                'description': description,
                'img': image_url,
                'image_url': image_url,
                'qq': qq,
                'wechat': wechat,
                'email': email,
                'group': group_name,
                'group_name': group_name,
                'status': status,
                'order_index': new_order
            }
            
            logger.info(f"创建团队成员成功: {name}")
            return jsonify(member_data), 201
        
    except Exception as e:
        logger.error(f"创建团队成员失败: {e}")
        return jsonify({'error': '创建团队成员失败'}), 500

@team_bp.route('/api/team/<int:member_id>', methods=['PUT'])
def update_team_member(member_id):
    """更新团队成员信息"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        with get_db() as conn:
            # 检查成员是否存在
            member = conn.execute('SELECT * FROM team_members WHERE id = ?', (member_id,)).fetchone()
            if not member:
                return jsonify({"error": "成员不存在"}), 404
            
            # 构建更新字段
            fields = []
            values = []
            
            # 处理各个字段
            if 'name' in data:
                fields.append('name = ?')
                values.append(str(data['name']).strip())
            
            if 'position' in data or 'role' in data:
                position = data.get('position') or data.get('role', '')
                fields.append('position = ?')
                values.append(str(position).strip())
            
            if 'description' in data or 'desc' in data:
                description = data.get('description') or data.get('desc', '')
                fields.append('description = ?')
                values.append(str(description).strip())
            
            if 'image_url' in data or 'img' in data:
                image_url = data.get('image_url') or data.get('img', '')
                fields.append('image_url = ?')
                values.append(str(image_url).strip())
            
            if 'qq' in data:
                fields.append('qq = ?')
                values.append(str(data['qq']).strip())
            
            if 'wechat' in data:
                fields.append('wechat = ?')
                values.append(str(data['wechat']).strip())
            
            if 'email' in data:
                fields.append('email = ?')
                values.append(str(data['email']).strip())
            
            if 'group' in data or 'group_name' in data:
                group_name = data.get('group') or data.get('group_name', '算法组')
                fields.append('group_name = ?')
                values.append(str(group_name).strip())
            
            if 'status' in data:
                fields.append('status = ?')
                values.append(str(data['status']).strip())
            
            if fields:
                fields.append('updated_at = CURRENT_TIMESTAMP')
                values.append(member_id)
                query = f'UPDATE team_members SET {", ".join(fields)} WHERE id = ?'
                conn.execute(query, values)
                conn.commit()
            
            # 返回更新后的成员信息
            updated_member = conn.execute('SELECT * FROM team_members WHERE id = ?', (member_id,)).fetchone()
            
            # 转换为前端期望的格式
            member_data = {
                'id': updated_member['id'],
                'name': updated_member['name'],
                'position': updated_member['position'],
                'role': updated_member['position'],
                'desc': updated_member['description'],
                'description': updated_member['description'],
                'img': updated_member['image_url'],
                'image_url': updated_member['image_url'],
                'qq': updated_member['qq'],
                'wechat': updated_member['wechat'],
                'email': updated_member['email'],
                'group': updated_member['group_name'] if updated_member['group_name'] else '算法组',
                'group_name': updated_member['group_name'] if updated_member['group_name'] else '算法组',
                'status': updated_member['status'] if updated_member['status'] else '在职',
                'order_index': updated_member['order_index'] if updated_member['order_index'] is not None else 0,
                'created_at': updated_member['created_at'],
                'updated_at': updated_member['updated_at']
            }
            
            logger.info(f"更新团队成员成功: {updated_member['name']}")
            return jsonify(member_data), 200
        
    except Exception as e:
        logger.error(f"更新团队成员失败: {e}")
        return jsonify({'error': '更新团队成员失败'}), 500

@team_bp.route('/api/team/<int:member_id>', methods=['DELETE'])
def delete_team_member(member_id):
    """删除团队成员"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        with get_db() as conn:
            # 检查成员是否存在
            member = conn.execute('SELECT * FROM team_members WHERE id = ?', (member_id,)).fetchone()
            if not member:
                return jsonify({"error": "成员不存在"}), 404
            
            member_name = member['name']
            conn.execute('DELETE FROM team_members WHERE id = ?', (member_id,))
            conn.commit()
            
            logger.info(f"删除团队成员成功: {member_name}")
            return jsonify({'message': '删除成功'}), 200
        
    except Exception as e:
        logger.error(f"删除团队成员失败: {e}")
        return jsonify({'error': '删除团队成员失败'}), 500

@team_bp.route('/api/team/reorder', methods=['POST'])
def reorder_team_members():
    """重新排序团队成员"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        member_ids = data.get('member_ids', [])
        
        if not isinstance(member_ids, list):
            return jsonify({"error": "参数错误"}), 400
        
        with get_db() as conn:
            for index, member_id in enumerate(member_ids):
                conn.execute(
                    'UPDATE team_members SET order_index = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                    (index + 1, member_id)
                )
            conn.commit()
            
            logger.info(f"重新排序团队成员成功")
            return jsonify({'message': '排序成功'}), 200
        
    except Exception as e:
        logger.error(f"重新排序团队成员失败: {e}")
        return jsonify({'error': '重新排序失败'}), 500

# 研究项目相关API
@team_bp.route('/api/research', methods=['GET'])
def get_research_projects():
    """获取所有研究项目"""
    try:
        with get_db() as conn:
            rows = conn.execute('SELECT * FROM research_projects ORDER BY order_index ASC, created_at DESC').fetchall()
            research_data = []
            for project in rows:
                # 解析JSON格式的成员列表
                members = []
                if project['members']:
                    try:
                        members = json.loads(project['members'])
                    except:
                        members = []
                
                research_data.append({
                    'id': project['id'],
                    'title': project['title'],
                    'category': project['category'],
                    'desc': project['description'],
                    'description': project['description'],
                    'members': members,
                    'order_index': project['order_index'] if project['order_index'] is not None else 0,
                    'created_at': project['created_at'] if project['created_at'] is not None else None,
                    'updated_at': project['updated_at'] if project['updated_at'] is not None else None
                })
            logger.info(f"获取研究项目成功，共{len(research_data)}个项目")
            return jsonify(research_data), 200
    except Exception as e:
        logger.error(f"获取研究项目失败: {e}")
        return jsonify({'error': '获取研究项目失败'}), 500

@team_bp.route('/api/research', methods=['POST'])
def create_research_project():
    """创建新研究项目"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        title = str(data.get('title', '')).strip()
        category = str(data.get('category', '')).strip()
        description = str(data.get('description', '')).strip()
        members = data.get('members', [])
        
        if not title:
            return jsonify({"error": "项目标题不能为空"}), 400
        
        if not category:
            return jsonify({"error": "项目类别不能为空"}), 400
        
        # 处理成员列表
        if isinstance(members, list):
            members = [str(x).strip() for x in members if str(x).strip()]
        else:
            members = []
        
        with get_db() as conn:
            # 获取当前最大排序索引
            max_order = conn.execute('SELECT COALESCE(MAX(order_index), 0) FROM research_projects').fetchone()[0]
            new_order = max_order + 1
            
            cursor = conn.execute('''
                INSERT INTO research_projects (title, category, description, members, order_index)
                VALUES (?, ?, ?, ?, ?)
            ''', (title, category, description, json.dumps(members), new_order))
            
            project_id = cursor.lastrowid
            conn.commit()
            
            # 返回新创建的项目信息
            project_data = {
                'id': project_id,
                'title': title,
                'category': category,
                'desc': description,
                'description': description,
                'members': members,
                'order_index': new_order
            }
            
            logger.info(f"创建研究项目成功: {title}")
            return jsonify(project_data), 201
        
    except Exception as e:
        logger.error(f"创建研究项目失败: {e}")
        return jsonify({'error': '创建研究项目失败'}), 500

@team_bp.route('/api/research/<int:project_id>', methods=['PUT'])
def update_research_project(project_id):
    """更新研究项目"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        with get_db() as conn:
            # 检查项目是否存在
            project = conn.execute('SELECT * FROM research_projects WHERE id = ?', (project_id,)).fetchone()
            if not project:
                return jsonify({"error": "研究项目不存在"}), 404
            
            # 构建更新字段
            fields = []
            values = []
            
            if 'title' in data:
                fields.append('title = ?')
                values.append(str(data['title']).strip())
            
            if 'category' in data:
                fields.append('category = ?')
                values.append(str(data['category']).strip())
            
            if 'description' in data or 'desc' in data:
                description = data.get('description') or data.get('desc', '')
                fields.append('description = ?')
                values.append(str(description).strip())
            
            # 处理成员列表
            if 'members' in data:
                members = data.get('members', [])
                if isinstance(members, list):
                    members = [str(x).strip() for x in members if str(x).strip()]
                else:
                    members = []
                fields.append('members = ?')
                values.append(json.dumps(members))
            
            if fields:
                fields.append('updated_at = CURRENT_TIMESTAMP')
                values.append(project_id)
                query = f'UPDATE research_projects SET {", ".join(fields)} WHERE id = ?'
                conn.execute(query, values)
                conn.commit()
            
            # 返回更新后的项目信息
            updated_project = conn.execute('SELECT * FROM research_projects WHERE id = ?', (project_id,)).fetchone()
            
            # 解析JSON格式的成员列表
            members = []
            if updated_project['members']:
                try:
                    members = json.loads(updated_project['members'])
                except:
                    members = []
            
            project_data = {
                'id': updated_project['id'],
                'title': updated_project['title'],
                'category': updated_project['category'],
                'desc': updated_project['description'],
                'description': updated_project['description'],
                'members': members,
                'order_index': updated_project['order_index'] if updated_project['order_index'] is not None else 0
            }
            
            logger.info(f"更新研究项目成功: {updated_project['title']}")
            return jsonify(project_data), 200
        
    except Exception as e:
        logger.error(f"更新研究项目失败: {e}")
        return jsonify({'error': '更新研究项目失败'}), 500

@team_bp.route('/api/research/<int:project_id>', methods=['DELETE'])
def delete_research_project(project_id):
    """删除研究项目"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        with get_db() as conn:
            # 检查项目是否存在
            project = conn.execute('SELECT * FROM research_projects WHERE id = ?', (project_id,)).fetchone()
            if not project:
                return jsonify({"error": "研究项目不存在"}), 404
            
            project_title = project['title']
            conn.execute('DELETE FROM research_projects WHERE id = ?', (project_id,))
            conn.commit()
            
            logger.info(f"删除研究项目成功: {project_title}")
            return jsonify({'message': '删除成功'}), 200
        
    except Exception as e:
        logger.error(f"删除研究项目失败: {e}")
        return jsonify({'error': '删除研究项目失败'}), 500

@team_bp.route('/api/research/reorder', methods=['POST'])
def reorder_research_projects():
    """重新排序研究项目"""
    if 'username' not in session or session.get('role') != 'admin':
        return jsonify({"error": "未授权"}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        project_ids = data.get('project_ids', [])
        
        if not isinstance(project_ids, list):
            return jsonify({"error": "参数错误"}), 400
        
        with get_db() as conn:
            for index, project_id in enumerate(project_ids):
                conn.execute(
                    'UPDATE research_projects SET order_index = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
                    (index + 1, project_id)
                )
            conn.commit()
            
            logger.info(f"重新排序研究项目成功")
            return jsonify({'message': '排序成功'}), 200
        
    except Exception as e:
        logger.error(f"重新排序研究项目失败: {e}")
        return jsonify({'error': '重新排序失败'}), 500 