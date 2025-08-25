#!/usr/bin/env python3
"""
访问统计API
"""

from flask import Blueprint, request, jsonify, session
from models import db
from models.analytics import VisitRecord, SiteStatistics, ProgramRunRecord, GlobalStatistics
from datetime import datetime, date, timedelta
from sqlalchemy import func, desc, and_
import json
import logging
import os
import platform
import psutil
import requests
import time
from functools import wraps

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

analytics_bp = Blueprint('analytics', __name__)

# 简单的内存缓存
_cache = {}
_cache_timeout = {}

def cache_result(timeout=300):  # 默认5分钟缓存
    """简单的内存缓存装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = f"{func.__name__}:{str(args)}:{str(sorted(kwargs.items()))}"
            current_time = time.time()
            
            # 检查缓存是否存在且未过期
            if (cache_key in _cache and 
                cache_key in _cache_timeout and 
                current_time < _cache_timeout[cache_key]):
                return _cache[cache_key]
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            _cache[cache_key] = result
            _cache_timeout[cache_key] = current_time + timeout
            
            # 清理过期缓存
            expired_keys = [k for k, v in _cache_timeout.items() if current_time >= v]
            for k in expired_keys:
                _cache.pop(k, None)
                _cache_timeout.pop(k, None)
            
            return result
        return wrapper
    return decorator

# 新增：WebSocket实时推送
def emit_analytics_update(event_type, data):
    """向前端推送analytics更新事件"""
    try:
        from socket_utils import notify_page_refresh
        notify_page_refresh('dashboard', {
            'type': 'analytics_update',
            'event': event_type,
            'data': data,
            'timestamp': datetime.now().isoformat()
        })
        logger.info(f"已推送analytics更新: {event_type}")
    except Exception as e:
        logger.warning(f"WebSocket推送失败: {e}")

def get_network_time():
    """获取网络时间"""
    try:
        # 尝试多个时间API
        time_apis = [
            'https://worldtimeapi.org/api/timezone/Asia/Shanghai',
            'https://timeapi.io/api/Time/current/zone?timeZone=Asia/Shanghai',
            'http://worldclockapi.com/api/json/utc/now'
        ]
        
        for api_url in time_apis:
            try:
                response = requests.get(api_url, timeout=3)
                if response.status_code == 200:
                    data = response.json()
                    
                    # 根据不同API解析时间
                    if 'datetime' in data:
                        # worldtimeapi.org
                        return datetime.fromisoformat(data['datetime'].replace('Z', '+00:00'))
                    elif 'dateTime' in data:
                        # timeapi.io
                        return datetime.fromisoformat(data['dateTime'].replace('Z', '+00:00'))
                    elif 'currentDateTime' in data:
                        # worldclockapi.com
                        return datetime.fromisoformat(data['currentDateTime'])
                        
            except Exception as e:
                logger.warning(f"时间API {api_url} 请求失败: {e}")
                continue
                
        return None
        
    except Exception as e:
        logger.error(f"获取网络时间失败: {e}")
        return None

def get_client_ip():
    """获取客户端真实IP地址"""
    if request.environ.get('HTTP_X_FORWARDED_FOR') is None:
        return request.environ['REMOTE_ADDR']
    else:
        return request.environ['HTTP_X_FORWARDED_FOR'] # 如果使用代理

def get_user_agent():
    """获取用户代理字符串"""
    return request.headers.get('User-Agent', '')

def is_bot(user_agent):
    """判断是否为爬虫/机器人"""
    bot_keywords = ['bot', 'crawler', 'spider', 'scraper', 'curl', 'wget']
    user_agent_lower = user_agent.lower()
    return any(keyword in user_agent_lower for keyword in bot_keywords)

def record_visit(page_url):
    """记录访问 - 1小时内同IP重复访问只计1次，只统计frontend页面"""
    try:
        ip_address = get_client_ip()
        user_agent = get_user_agent()
        
        # 过滤机器人访问
        if is_bot(user_agent):
            return False
            
        current_time = get_online_time()
        referer = request.headers.get('Referer', '')
        session_id = session.get('session_id', None)
        
        # 检查1小时内是否有相同IP访问相同页面的记录
        one_hour_ago = current_time - timedelta(hours=1)
        recent_visit = VisitRecord.query.filter(
            VisitRecord.ip_address == ip_address,
            VisitRecord.page_url == page_url,  # 添加页面URL检查
            VisitRecord.visit_time >= one_hour_ago
        ).first()
        
        # 如果1小时内有访问相同页面的记录，不计入新的访问统计，但仍记录日志
        should_count_visit = recent_visit is None
        
        # 检查今日是否为首次访问（同一IP）
        today = date.today()
        existing_today = VisitRecord.query.filter(
            VisitRecord.ip_address == ip_address,
            func.date(VisitRecord.visit_time) == today
        ).first()
        
        is_unique_visitor = existing_today is None
        
        # 总是记录访问日志（用于显示访问记录表格）
        visit_record = VisitRecord(
            ip_address=ip_address,
            user_agent=user_agent,
            page_url=page_url,
            referer=referer,
            session_id=session_id,
            is_unique_visitor=is_unique_visitor,
            visit_time=current_time
        )
        
        db.session.add(visit_record)
        
        # 修复：对于前端页面，总是更新独立访客统计，不管是否重复访问
        # 因为独立访客数是基于不同IP统计的，不是基于访问次数
        is_frontend_page = page_url in ['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment']
        
        if is_frontend_page:
            # 前端页面总是更新统计
            update_daily_stats(today)
            update_global_stats()
        elif should_count_visit:
            # 非前端页面，按原有逻辑处理
            update_daily_stats(today)
            update_global_stats()
        
        db.session.commit()
        
        # 新增：实时推送访问更新
        if should_count_visit or is_frontend_page:
            try:
                # 获取最新的统计数据
                total_visits = get_global_stat('total_visits', 0)
                unique_visitors = get_global_stat('unique_visitors', 0)
                today_visits = get_global_stat('today_visits', 0)
                
                # 推送实时更新
                emit_analytics_update('new_visit', {
                    'total_visits': total_visits,
                    'unique_visitors': unique_visitors,
                    'today_visits': today_visits,
                    'is_unique_visitor': is_unique_visitor,
                    'page_url': page_url,
                    'visitor_ip': ip_address[:8] + '***'  # 部分隐藏IP保护隐私
                })
            except Exception as e:
                logger.warning(f"推送访问更新失败: {e}")
        
        # 记录访问日志，标注是否为frontend页面
        logger.info(f"访问记录: IP={ip_address}, 页面={page_url}, 计数={should_count_visit}, frontend页面={is_frontend_page}, 独立访客={is_unique_visitor}")
        return True
        
    except Exception as e:
        logger.error(f"记录访问失败: {e}")
        db.session.rollback()
        return False

def update_daily_stats(target_date):
    """更新指定日期的统计数据（只统计frontend页面）"""
    try:
        # 获取或创建当日统计记录
        daily_stat = SiteStatistics.query.filter_by(date=target_date).first()
        if not daily_stat:
            daily_stat = SiteStatistics(date=target_date)
            db.session.add(daily_stat)
        
        # 统计当日数据（统计所有前端页面，排除admin页面）
        daily_visits = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) == target_date,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        daily_unique = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) == target_date,
            VisitRecord.is_unique_visitor == True,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        # 更新统计
        daily_stat.total_visits = daily_visits
        daily_stat.unique_visitors = daily_unique
        daily_stat.page_views = daily_visits  # 简化处理，每个访问算一个页面浏览
        
        logger.debug(f"更新日统计成功: {target_date}, frontend页面访问: {daily_visits}, 独立访客: {daily_unique}")
        
    except Exception as e:
        logger.error(f"更新日统计失败: {e}")
        raise  # 重新抛出异常，让调用方知道失败了

def update_global_stats():
    """更新全局统计数据（基于当前会话）"""
    try:
        # 获取当前会话的起始时间
        current_run = ProgramRunRecord.query.filter_by(
            status='running',
            pid=os.getpid()
        ).first()
        
        if current_run and current_run.start_time:
            session_start = current_run.start_time
            
            # 本次启动后独立访客：基于不同IP统计（从session_start开始）
            # 统计所有前端页面（包括根路径和主要页面，排除admin页面）
            session_unique = db.session.query(func.count(func.distinct(VisitRecord.ip_address))).filter(
                VisitRecord.visit_time >= session_start,
                ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
            ).scalar() or 0
            
            set_global_stat('unique_visitors', session_unique, '本次启动后独立访客数(frontend页面)')
            
            logger.info(f"全局统计已更新: unique={session_unique}")
            
        else:
            logger.warning("未找到当前运行会话，无法更新全局统计")
            
    except Exception as e:
        logger.error(f"更新全局统计失败: {e}")
        raise  # 重新抛出异常，让调用方知道失败了

def calculate_growth_rates():
    """计算增长率（基于frontend页面访问）"""
    try:
        today = date.today()
        yesterday = today - timedelta(days=1)
        week_ago = today - timedelta(days=7)
        
        # 今日vs昨日（统计所有前端页面，排除admin页面）
        today_visits = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) == today,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        yesterday_visits = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) == yesterday,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        if yesterday_visits > 0:
            daily_growth = ((today_visits - yesterday_visits) / yesterday_visits) * 100
        else:
            daily_growth = 100 if today_visits > 0 else 0
            
        set_global_stat('daily_growth_rate', round(daily_growth, 1), '日增长率(%)(frontend页面)')
        
        # 本周vs上周（统计所有前端页面，排除admin页面）
        week_visits = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) >= week_ago,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        two_weeks_ago = week_ago - timedelta(days=7)
        last_week_visits = VisitRecord.query.filter(
            and_(
                func.date(VisitRecord.visit_time) >= two_weeks_ago,
                func.date(VisitRecord.visit_time) < week_ago,
                ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
            )
        ).count()
        
        if last_week_visits > 0:
            weekly_growth = ((week_visits - last_week_visits) / last_week_visits) * 100
        else:
            weekly_growth = 100 if week_visits > 0 else 0
            
        set_global_stat('weekly_growth_rate', round(weekly_growth, 1), '周增长率(%)(frontend页面)')
        
    except Exception as e:
        logger.error(f"计算增长率失败: {e}")

def set_global_stat(key, value, description=None):
    """设置全局统计值"""
    try:
        stat = GlobalStatistics.query.filter_by(key=key).first()
        if not stat:
            stat = GlobalStatistics(key=key, description=description)
            db.session.add(stat)
        
        if isinstance(value, (dict, list)):
            stat.value = json.dumps(value, ensure_ascii=False)
        else:
            stat.value = str(value)
            
        if description:
            stat.description = description
            
    except Exception as e:
        logger.error(f"设置全局统计失败: {e}")

def get_global_stat(key, default=None):
    """获取全局统计值"""
    try:
        stat = GlobalStatistics.query.filter_by(key=key).first()
        if not stat:
            return default
            
        try:
            # 尝试解析JSON
            return json.loads(stat.value)
        except (json.JSONDecodeError, TypeError):
            # 如果不是JSON，直接返回字符串值
            try:
                return int(stat.value)
            except ValueError:
                try:
                    return float(stat.value)
                except ValueError:
                    return stat.value
    except Exception as e:
        logger.error(f"获取全局统计失败: {e}")
        return default

def get_online_time():
    """获取网络时间"""
    try:
        # 尝试从多个时间API获取当前时间
        apis = [
            'http://worldtimeapi.org/api/timezone/Asia/Shanghai',
            'https://api.uomg.com/api/get.time?t=1',
        ]
        
        for api in apis:
            try:
                response = requests.get(api, timeout=3)
                if response.status_code == 200:
                    data = response.json()
                    if 'datetime' in data:
                        return datetime.fromisoformat(data['datetime'].replace('Z', '+00:00'))
                    elif 'timestamp' in data:
                        return datetime.fromtimestamp(data['timestamp'])
            except:
                continue
                
        # 如果网络时间获取失败，使用本地时间
        return datetime.now()
        
    except Exception as e:
        logger.error(f"获取在线时间失败: {e}")
        return datetime.now()

def get_program_running_days():
    """获取当前会话的运行天数（基于本次启动时间）"""
    try:
        # 获取当前运行会话的记录
        current_run = ProgramRunRecord.query.filter_by(
            status='running',
            pid=os.getpid()
        ).first()
        
        if current_run and current_run.start_time:
            # 计算从本次启动到现在的天数
            start_date = current_run.start_time.date()
            current_date = get_online_time().date()
            running_days = (current_date - start_date).days
            return max(running_days, 0)  # 确保不是负数
        else:
            # 如果没有当前运行记录，查找最新的运行记录
            latest_run = ProgramRunRecord.query.order_by(desc(ProgramRunRecord.start_time)).first()
            if latest_run and latest_run.start_time:
                start_date = latest_run.start_time.date()
                current_date = get_online_time().date()
                running_days = (current_date - start_date).days
                return max(running_days, 0)
            return 0
            
    except Exception as e:
        logger.error(f"计算程序运行天数失败: {e}")
        # 出错时返回一个合理的默认值
        return 0

@analytics_bp.route('/record_visit', methods=['POST'])
def api_record_visit():
    """API: 记录访问"""
    try:
        data = request.get_json() or {}
        page_url = data.get('page_url', request.path)
        
        success = record_visit(page_url)
        
        return jsonify({
            'success': success,
            'message': '访问记录成功' if success else '访问记录失败'
        })
        
    except Exception as e:
        logger.error(f"API记录访问失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/stats', methods=['GET'])
@cache_result(timeout=180)  # 3分钟缓存
def api_get_stats():
    """API: 获取统计数据（只统计frontend页面）"""
    try:
        # 获取基础统计
        unique_visitors = get_global_stat('unique_visitors', 0)
        weekly_growth = get_global_stat('weekly_growth_rate', 0)
        
        # 确保unique_visitors数据正常
        if unique_visitors < 0:
            logger.warning(f"检测到数据逻辑异常: unique_visitors({unique_visitors}) < 0")
            # 重新计算统计数据
            update_global_stats()
            unique_visitors = get_global_stat('unique_visitors', 0)
            logger.info(f"已重新计算独立访客数据: unique={unique_visitors}")
        
        # 计算运行天数 - 基于程序实际启动时间
        running_days = get_program_running_days()
        
        # 获取最近访问记录（优先显示前端页面，如果没有则显示其他页面）
        frontend_visits = VisitRecord.query.filter(
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).order_by(desc(VisitRecord.visit_time)).limit(10).all()
        
        # 如果前端页面访问记录不足10条，补充其他页面的访问记录
        if len(frontend_visits) < 10:
            remaining_limit = 10 - len(frontend_visits)
            # 获取其他页面的访问记录，排除admin页面
            other_visits = VisitRecord.query.filter(
                ~VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment']),
                ~VisitRecord.page_url.like('/admin%')
            ).order_by(desc(VisitRecord.visit_time)).limit(remaining_limit).all()
            recent_visits = frontend_visits + other_visits
        else:
            recent_visits = frontend_visits
        
        return jsonify({
            'success': True,
            'data': {
                'running_days': running_days,
                'unique_visitors': unique_visitors,
                'weekly_growth_rate': weekly_growth,
                'recent_visits': [visit.to_dict() for visit in recent_visits],
                'current_time': get_online_time().strftime('%Y-%m-%d %H:%M:%S')
            }
        })
        
    except Exception as e:
        logger.error(f"获取统计数据失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/program_runs', methods=['GET'])
def api_get_program_runs():
    """API: 获取程序运行记录"""
    try:
        runs = ProgramRunRecord.query.order_by(desc(ProgramRunRecord.start_time)).limit(10).all()
        
        return jsonify({
            'success': True,
            'data': [run.to_dict() for run in runs]
        })
        
    except Exception as e:
        logger.error(f"获取程序运行记录失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

def record_program_start():
    """记录程序启动"""
    try:
        # 获取系统信息
        host_info = {
            'hostname': platform.node(),
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'cpu_count': psutil.cpu_count(),
            'memory_total': psutil.virtual_memory().total,
            'pid': os.getpid()
        }
        
        # 结束之前的运行记录（只结束其他进程的运行记录，保留当前进程的）
        previous_runs = ProgramRunRecord.query.filter_by(status='running').all()
        cleaned_count = 0
        for previous_run in previous_runs:
            if previous_run.pid != os.getpid():  # 只结束其他进程的记录
                previous_run.status = 'stopped'
                previous_run.end_time = get_online_time()
                if previous_run.start_time:
                    duration_seconds = (previous_run.end_time - previous_run.start_time).total_seconds()
                    previous_run.duration = max(duration_seconds, 0)  # 确保不是负数
                    cleaned_count += 1
                else:
                    # 如果没有启动时间，估算为1小时运行时长
                    previous_run.duration = 3600
                    cleaned_count += 1
        
        if cleaned_count > 0:
            logger.info(f"清理了 {cleaned_count} 个之前的运行记录")
        
        # 创建新的运行记录
        new_run = ProgramRunRecord(
            start_time=get_online_time(),
            status='running',
            pid=os.getpid(),
            host_info=json.dumps(host_info, ensure_ascii=False),
            version='1.0.0'
        )
        
        db.session.add(new_run)
        db.session.commit()
        
        logger.info(f"程序启动记录已创建: PID={os.getpid()}")
        return new_run.id
        
    except Exception as e:
        logger.error(f"记录程序启动失败: {e}")
        return None

def record_program_stop():
    """记录程序停止"""
    try:
        current_run = ProgramRunRecord.query.filter_by(
            status='running',
            pid=os.getpid()
        ).first()
        
        if current_run:
            current_run.status = 'stopped'
            current_run.end_time = get_online_time()
            if current_run.start_time:
                duration_seconds = (current_run.end_time - current_run.start_time).total_seconds()
                current_run.duration = max(duration_seconds, 0)  # 确保不是负数
                
                # 格式化时长用于日志显示
                hours = int(duration_seconds // 3600)
                minutes = int((duration_seconds % 3600) // 60)
                seconds = int(duration_seconds % 60)
                duration_str = f"{hours}时{minutes}分{seconds}秒" if hours > 0 else f"{minutes}分{seconds}秒"
                
                logger.info(f"程序停止记录已更新: 运行时长={duration_str} ({current_run.duration}秒)")
            else:
                current_run.duration = 0
                logger.warning("程序停止时没有启动时间记录，设置运行时长为0")
            
            db.session.commit()
        else:
            logger.warning(f"未找到当前进程(PID={os.getpid()})的运行记录")
            
    except Exception as e:
        logger.error(f"记录程序停止失败: {e}")

def reset_session_statistics():
    """重置当前会话的统计数据 - 每次程序重启时调用"""
    try:
        # 获取当前运行会话的起始时间
        current_run = ProgramRunRecord.query.filter_by(
            status='running',
            pid=os.getpid()
        ).first()
        
        if current_run and current_run.start_time:
            session_start = current_run.start_time
            
            # 删除本次会话启动后的访问记录
            session_visits = VisitRecord.query.filter(
                VisitRecord.visit_time >= session_start
            ).all()
            
            for visit in session_visits:
                db.session.delete(visit)
            
            # 重置全局统计数据（从0开始计算当前会话）
            # 修复后的统计逻辑：
            # - total_visits: 当前会话启动后的今日frontend页面访问累加（初始为0）
            # - today_visits: 今日frontend页面访问总数（初始为0，因为删除了所有记录）
            # - unique_visitors: 当前会话独立访客数（frontend页面，初始为0）
            # - today_unique_visitors: 今日独立访客数（frontend页面，初始为0）
            
            # 重要：确保重置后逻辑关系正确
            set_global_stat('total_visits', 0, '当前会话总访问量(启动后今日frontend页面累加)')
            set_global_stat('today_visits', 0, '今日访问量(frontend页面)')
            set_global_stat('unique_visitors', 0, '当前会话独立访客数(frontend页面)')
            set_global_stat('today_unique_visitors', 0, '今日独立访客数(frontend页面)')
            set_global_stat('daily_growth_rate', 0, '日增长率')
            set_global_stat('weekly_growth_rate', 0, '周增长率')
            
            db.session.commit()
            logger.info(f"会话统计数据已重置: 当前会话访问量=0, 当前会话独立访客=0, 今日访问量=0")
            
            # 验证重置后的逻辑关系
            total_visits = get_global_stat('total_visits', 0)
            today_visits = get_global_stat('today_visits', 0)
            if total_visits < today_visits:
                logger.warning(f"重置后逻辑异常: total_visits({total_visits}) < today_visits({today_visits})")
            else:
                logger.info(f"重置后逻辑验证通过: total_visits({total_visits}) >= today_visits({today_visits})")
            
    except Exception as e:
        logger.error(f"重置会话统计失败: {e}")

def save_session_history():
    """保存当前会话的历史数据到持久化存储"""
    try:
        current_run = ProgramRunRecord.query.filter_by(
            status='running',
            pid=os.getpid()
        ).first()
        
        if current_run and current_run.start_time:
            session_start = current_run.start_time
            current_time = get_online_time()
            
            # 计算会话期间的统计数据
            session_visits = VisitRecord.query.filter(
                VisitRecord.visit_time >= session_start,
                VisitRecord.visit_time <= current_time
            ).count()
            
            session_unique = db.session.query(
                func.count(func.distinct(VisitRecord.ip_address))
            ).filter(
                VisitRecord.visit_time >= session_start,
                VisitRecord.visit_time <= current_time
            ).scalar() or 0
            
            # 将会话数据添加到历史记录（已在ProgramRunRecord中保存）
            logger.info(f"会话历史已保存: 访问量={session_visits}, 独立访客={session_unique}")
            
    except Exception as e:
        logger.error(f"保存会话历史失败: {e}")

@analytics_bp.route('/current_time', methods=['GET'])
def get_current_time():
    """获取当前时间API"""
    try:
        # 尝试获取网络时间
        network_time = get_network_time()
        
        if network_time:
            current_time = network_time
            time_source = 'network'
            logger.info(f"使用网络时间: {current_time}")
        else:
            # 使用服务器本地时间
            current_time = datetime.now()
            time_source = 'local'
            logger.info(f"使用本地时间: {current_time}")
        
        return jsonify({
            'success': True,
            'data': {
                'current_time': current_time.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp': int(current_time.timestamp()),
                'timezone': 'Asia/Shanghai',
                'source': time_source,
                'iso_format': current_time.isoformat()
            }
        })
        
    except Exception as e:
        logger.error(f"获取当前时间失败: {e}")
        # 出错时返回本地时间
        local_time = datetime.now()
        return jsonify({
            'success': True,
            'data': {
                'current_time': local_time.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp': int(local_time.timestamp()),
                'timezone': 'Asia/Shanghai',
                'source': 'local_fallback',
                'iso_format': local_time.isoformat(),
                'error': str(e)
            }
        })

@analytics_bp.route('/recent_visits', methods=['GET'])
@cache_result(timeout=60)  # 1分钟缓存
def get_recent_visits():
    """获取最新访问记录 - 用于实时更新（只显示frontend页面）"""
    try:
        # 获取查询参数
        limit = request.args.get('limit', 10, type=int)
        limit = min(limit, 50)  # 限制最大50条记录
        
        # 查询最新访问记录（优先显示前端页面，如果没有则显示其他页面）
        frontend_visits = VisitRecord.query.filter(
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).order_by(desc(VisitRecord.visit_time)).limit(limit).all()
        
        # 如果前端页面访问记录不足指定数量，补充其他页面的访问记录
        if len(frontend_visits) < limit:
            remaining_limit = limit - len(frontend_visits)
            # 获取其他页面的访问记录，排除admin页面
            other_visits = VisitRecord.query.filter(
                ~VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment']),
                ~VisitRecord.page_url.like('/admin%')
            ).order_by(desc(VisitRecord.visit_time)).limit(remaining_limit).all()
            recent_visits = frontend_visits + other_visits
        else:
            recent_visits = frontend_visits
            
        # 按时间重新排序
        recent_visits.sort(key=lambda x: x.visit_time, reverse=True)
        
        return jsonify({
            'success': True,
            'data': {
                'visits': [visit.to_dict() for visit in recent_visits],
                'count': len(recent_visits),
                'timestamp': get_online_time().strftime('%Y-%m-%d %H:%M:%S')
            }
        })
        
    except Exception as e:
        logger.error(f"获取最新访问记录失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/history_sessions', methods=['GET'])
def get_history_sessions():
    """获取历史程序运行会话统计（只统计frontend页面）"""
    try:
        # 获取查询参数
        limit = request.args.get('limit', 20, type=int)
        limit = min(limit, 100)  # 限制最大100条记录
        
        # 获取程序运行记录
        sessions = ProgramRunRecord.query.order_by(desc(ProgramRunRecord.start_time)).limit(limit).all()
        
        session_stats = []
        current_time = get_online_time()
        
        for session in sessions:
            if session.start_time:
                # 计算本次运行期间的统计数据
                start_date = session.start_time.date()
                end_date = session.end_time.date() if session.end_time else date.today()
                
                        # 计算期间独立访客统计（统计所有前端页面，排除admin页面）
                period_unique = db.session.query(func.count(func.distinct(VisitRecord.ip_address))).filter(
                    func.date(VisitRecord.visit_time) >= start_date,
                    func.date(VisitRecord.visit_time) <= end_date,
                    ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                    VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
                ).scalar()
                
                session_data = session.to_dict()
                
                # 计算运行时长
                if session.status == 'running':
                    # 对于运行中的会话，计算实时运行时长
                    if session.pid == os.getpid():
                        # 当前进程的会话
                        real_time_duration = (current_time - session.start_time).total_seconds()
                        session_data['duration'] = real_time_duration
                        session_data['is_current_session'] = True
                    else:
                        # 其他进程的会话（可能是僵尸记录，需要修正）
                        # 尝试修正状态：如果启动时间超过1天且没有结束时间，标记为已停止
                        if (current_time - session.start_time).days >= 1:
                            try:
                                session.status = 'stopped'
                                session.end_time = session.start_time + timedelta(hours=1)  # 估算1小时运行时长
                                session.duration = 3600  # 1小时
                                db.session.commit()
                                logger.info(f"修正僵尸会话记录: session_id={session.id}")
                                session_data = session.to_dict()  # 重新获取更新后的数据
                                session_data['is_current_session'] = False
                            except Exception as e:
                                logger.error(f"修正僵尸会话失败: {e}")
                                # 如果修正失败，使用估算值
                                session_data['duration'] = 3600
                                session_data['is_current_session'] = False
                        else:
                            # 最近启动的其他进程会话，计算估算运行时长
                            estimated_duration = (current_time - session.start_time).total_seconds()
                            session_data['duration'] = estimated_duration
                            session_data['is_current_session'] = False
                else:
                    # 对于已停止的会话
                    if session.duration is None or session.duration <= 0:
                        # 如果没有记录运行时长，重新计算
                        if session.end_time and session.start_time:
                            calculated_duration = (session.end_time - session.start_time).total_seconds()
                            try:
                                # 更新数据库中的运行时长
                                session.duration = calculated_duration
                                db.session.commit()
                                session_data['duration'] = calculated_duration
                                logger.info(f"重新计算会话运行时长: session_id={session.id}, duration={calculated_duration}秒")
                            except Exception as e:
                                logger.error(f"更新会话运行时长失败: {e}")
                                session_data['duration'] = calculated_duration
                        else:
                            # 如果没有结束时间，估算为1小时
                            session_data['duration'] = 3600
                    session_data['is_current_session'] = False
                
                # 获取访客统计数据
                if session.status == 'running' and session.pid == os.getpid():
                    # 获取当前实时统计数据
                    current_unique_visitors = get_global_stat('unique_visitors', 0)
                    
                    # 运行中的会话使用实时数据，确保和网站运行统计保持一致
                    session_data.update({
                        'period_unique_visitors': current_unique_visitors,
                        'period_days': (end_date - start_date).days + 1
                    })
                else:
                    # 历史会话使用数据库统计
                    session_data.update({
                        'period_unique_visitors': period_unique or 0,
                        'period_days': (end_date - start_date).days + 1
                    })
                
                session_stats.append(session_data)
        
        return jsonify({
            'success': True,
            'data': {
                'sessions': session_stats,
                'count': len(session_stats)
            }
        })
        
    except Exception as e:
        logger.error(f"获取历史会话统计失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/fix_session_durations', methods=['POST'])
def api_fix_session_durations():
    """API: 修复历史运行会话的运行时长数据"""
    try:
        # 查找所有有问题的会话记录
        problem_sessions = ProgramRunRecord.query.filter(
            ProgramRunRecord.duration.is_(None) | (ProgramRunRecord.duration <= 0)
        ).all()
        
        fixed_count = 0
        current_time = get_online_time()
        
        for session in problem_sessions:
            if session.status == 'stopped' and session.start_time and session.end_time:
                # 重新计算已停止会话的运行时长
                duration_seconds = (session.end_time - session.start_time).total_seconds()
                session.duration = max(duration_seconds, 0)
                fixed_count += 1
                logger.info(f"修复停止会话时长: session_id={session.id}, duration={session.duration}秒")
                
            elif session.status == 'running':
                if session.pid != os.getpid():
                    # 其他进程的僵尸运行记录，标记为已停止
                    session.status = 'stopped'
                    # 如果启动时间超过1天，估算为24小时运行时长
                    if (current_time - session.start_time).days >= 1:
                        session.end_time = session.start_time + timedelta(hours=24)
                        session.duration = 86400  # 24小时
                    else:
                        # 否则估算为1小时
                        session.end_time = session.start_time + timedelta(hours=1)
                        session.duration = 3600  # 1小时
                    fixed_count += 1
                    logger.info(f"修复僵尸会话: session_id={session.id}, duration={session.duration}秒")
                
            elif session.status == 'stopped' and session.start_time and not session.end_time:
                # 有启动时间但没有结束时间的停止会话，估算运行时长
                session.end_time = session.start_time + timedelta(hours=1)
                session.duration = 3600  # 估算1小时
                fixed_count += 1
                logger.info(f"修复无结束时间会话: session_id={session.id}, duration={session.duration}秒")
        
        # 批量提交修改
        if fixed_count > 0:
            db.session.commit()
            
        return jsonify({
            'success': True,
            'data': {
                'fixed_count': fixed_count,
                'total_checked': len(problem_sessions)
            },
            'message': f'成功修复 {fixed_count} 个会话的运行时长数据'
        })
        
    except Exception as e:
        logger.error(f"修复会话运行时长失败: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/reset_session', methods=['POST'])
def api_reset_session():
    """API: 重置当前会话数据"""
    try:
        # 调用重置函数
        reset_session_statistics()
        
        return jsonify({
            'success': True,
            'message': '会话数据重置成功'
        })
        
    except Exception as e:
        logger.error(f"API重置会话数据失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/daily_stats', methods=['GET'])
def get_daily_stats():
    """获取按日期分组的访问统计（只统计frontend页面）"""
    try:
        # 获取查询参数
        days = request.args.get('days', 30, type=int)
        days = min(days, 365)  # 限制最大365天
        
        # 计算日期范围
        end_date = date.today()
        start_date = end_date - timedelta(days=days-1)
        
        # 获取每日统计数据
        daily_stats = []
        current_date = start_date
        
        while current_date <= end_date:
            # 查询当日独立访客数据（统计所有前端页面，排除admin页面）
            daily_unique = VisitRecord.query.filter(
                func.date(VisitRecord.visit_time) == current_date,
                VisitRecord.is_unique_visitor == True,
                ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
            ).count()
            
            # 获取数据库中保存的统计记录
            db_stat = SiteStatistics.query.filter_by(date=current_date).first()
            
            daily_stats.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'unique_visitors': daily_unique,
                'db_record_exists': db_stat is not None,
                'db_unique': db_stat.unique_visitors if db_stat else 0
            })
            
            current_date += timedelta(days=1)
        
        return jsonify({
            'success': True,
            'data': {
                'daily_stats': daily_stats,
                'period_summary': {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d'),
                    'total_days': days,
                    'total_unique': sum(stat['unique_visitors'] for stat in daily_stats)
                }
            }
        })
        
    except Exception as e:
        logger.error(f"获取日统计失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/batch_delete_sessions', methods=['POST', 'HEAD', 'OPTIONS'])
def batch_delete_sessions():
    """批量删除运行会话"""
    # 处理HEAD和OPTIONS请求
    if request.method in ['HEAD', 'OPTIONS']:
        return '', 200
    
    try:
        data = request.get_json()
        if not data or 'session_ids' not in data:
            return jsonify({'success': False, 'message': '缺少session_ids参数'}), 400
        
        session_ids = data['session_ids']
        if not isinstance(session_ids, list):
            return jsonify({'success': False, 'message': 'session_ids必须是数组'}), 400
        
        if len(session_ids) == 0:
            return jsonify({'success': False, 'message': '请选择要删除的会话'}), 400
        
        # 检查要删除的会话是否包含当前运行中的会话
        current_pid = os.getpid()
        running_sessions = ProgramRunRecord.query.filter(
            ProgramRunRecord.id.in_(session_ids),
            ProgramRunRecord.status == 'running',
            ProgramRunRecord.pid == current_pid
        ).all()
        
        if running_sessions:
            return jsonify({
                'success': False, 
                'message': '无法删除当前运行中的会话，请先停止程序'
            }), 400
        
        # 执行删除操作
        deleted_count = ProgramRunRecord.query.filter(
            ProgramRunRecord.id.in_(session_ids)
        ).delete(synchronize_session=False)
        
        db.session.commit()
        
        logger.info(f"批量删除运行会话成功: 删除了{deleted_count}个会话")
        
        return jsonify({
            'success': True,
            'data': {'deleted_count': deleted_count},
            'message': f'成功删除{deleted_count}个运行会话'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"批量删除运行会话失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/batch_delete_daily', methods=['POST', 'HEAD', 'OPTIONS'])
def batch_delete_daily():
    """批量删除日统计数据"""
    # 处理HEAD和OPTIONS请求
    if request.method in ['HEAD', 'OPTIONS']:
        return '', 200
    
    try:
        data = request.get_json()
        if not data or 'dates' not in data:
            return jsonify({'success': False, 'message': '缺少dates参数'}), 400
        
        dates = data['dates']
        if not isinstance(dates, list):
            return jsonify({'success': False, 'message': 'dates必须是数组'}), 400
        
        if len(dates) == 0:
            return jsonify({'success': False, 'message': '请选择要删除的日期'}), 400
        
        # 检查是否包含今日数据
        today = date.today().strftime('%Y-%m-%d')
        if today in dates:
            return jsonify({
                'success': False, 
                'message': '不能删除今日数据，请取消选择今日记录'
            }), 400
        
        # 转换日期格式并执行删除
        date_objects = []
        for date_str in dates:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                date_objects.append(date_obj)
            except ValueError:
                return jsonify({
                    'success': False, 
                    'message': f'日期格式错误: {date_str}'
                }), 400
        
        # 删除SiteStatistics表中的记录
        deleted_count = SiteStatistics.query.filter(
            SiteStatistics.date.in_(date_objects)
        ).delete(synchronize_session=False)
        
        db.session.commit()
        
        logger.info(f"批量删除日统计成功: 删除了{deleted_count}个记录")
        
        return jsonify({
            'success': True,
            'data': {'deleted_count': deleted_count},
            'message': f'成功删除{deleted_count}个日统计记录'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"批量删除日统计失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/sync_historical_daily_stats', methods=['POST'])
def sync_historical_daily_stats():
    """同步历史日统计数据到数据库"""
    try:
        data = request.get_json()
        days = data.get('days', 30) if data else 30
        
        # 计算日期范围
        end_date = date.today()
        start_date = end_date - timedelta(days=days-1)
        
        current_date = start_date
        synced_count = 0
        
        while current_date <= end_date:
            # 检查数据库中是否已存在该日期的记录
            existing_stat = SiteStatistics.query.filter_by(date=current_date).first()
            
            if not existing_stat:
                # 计算该日期的统计数据（统计所有前端页面，排除admin页面）
                daily_visits = VisitRecord.query.filter(
                    func.date(VisitRecord.visit_time) == current_date,
                    ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                    VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
                ).count()
                
                daily_unique = db.session.query(func.count(func.distinct(VisitRecord.ip_address))).filter(
                    func.date(VisitRecord.visit_time) == current_date,
                    ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                    VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
                ).scalar() or 0
                
                # 如果有数据才创建记录
                if daily_visits > 0 or daily_unique > 0:
                    new_stat = SiteStatistics(
                        date=current_date,
                        total_visits=daily_visits,
                        unique_visitors=daily_unique,
                        page_views=daily_visits,  # 暂时设为相同值
                        avg_session_duration=0  # 暂不计算
                    )
                    
                    db.session.add(new_stat)
                    synced_count += 1
            
            current_date += timedelta(days=1)
        
        db.session.commit()
        
        logger.info(f"历史数据同步完成: 同步了{synced_count}个记录")
        
        return jsonify({
            'success': True,
            'data': {
                'synced_count': synced_count,
                'date_range': {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d')
                }
            },
            'message': f'成功同步{synced_count}个历史统计记录到数据库'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"同步历史数据失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/export_data', methods=['GET'])
def export_analytics_data():
    """导出analytics数据"""
    try:
        # 获取导出类型参数
        export_type = request.args.get('type', 'all')  # all, visits, stats, sessions
        format_type = request.args.get('format', 'json')  # json, csv
        days = request.args.get('days', 30, type=int)
        
        export_data = {}
        
        if export_type in ['all', 'visits']:
            # 导出访问记录（只包含frontend页面）
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            visits = VisitRecord.query.filter(
                func.date(VisitRecord.visit_time) >= start_date,
                ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
                VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
            ).order_by(desc(VisitRecord.visit_time)).limit(1000).all()
            
            export_data['visits'] = [visit.to_dict() for visit in visits]
        
        if export_type in ['all', 'sessions']:
            # 导出程序运行会话
            sessions = ProgramRunRecord.query.order_by(desc(ProgramRunRecord.start_time)).limit(50).all()
            export_data['sessions'] = [session.to_dict() for session in sessions]
        
        if export_type in ['all', 'stats']:
            # 导出全局统计
            global_stats = GlobalStatistics.query.all()
            export_data['global_stats'] = [stat.to_dict() for stat in global_stats]
            
            # 导出日统计
            daily_stats = SiteStatistics.query.order_by(desc(SiteStatistics.date)).limit(90).all()
            export_data['daily_stats'] = [stat.to_dict() for stat in daily_stats]
        
        # 添加导出元信息
        export_data['_export_info'] = {
            'export_time': get_online_time().strftime('%Y-%m-%d %H:%M:%S'),
            'export_type': export_type,
            'days_range': days,
            'format': format_type
        }
        
        return jsonify({
            'success': True,
            'data': export_data,
            'message': f'成功导出 {export_type} 类型的数据'
        })
        
    except Exception as e:
        logger.error(f"导出数据失败: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@analytics_bp.route('/sync_to_database', methods=['POST'])
def sync_to_database():
    """同步统计数据到数据库"""
    try:
        # 获取当前会话信息
        current_pid = os.getpid()
        current_session = ProgramRunRecord.query.filter_by(
            pid=current_pid, 
            status='running'
        ).first()
        
        if not current_session:
            return jsonify({
                'success': False,
                'message': '未找到当前运行中的会话记录'
            }), 404
        
        # 同步统计数据到数据库
        session_start = current_session.start_time
        
        # 计算运行天数
        running_days = (date.today() - session_start.date()).days
        
        # 重新计算独立访客数
        unique_visitors = VisitRecord.query.filter(
            VisitRecord.visit_time >= session_start,
            VisitRecord.is_unique_visitor == True,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        # 更新全局统计记录
        global_stat = GlobalStatistics.query.first()
        if not global_stat:
            global_stat = GlobalStatistics()
            db.session.add(global_stat)
        
        global_stat.session_start_time = session_start
        global_stat.unique_visitors = unique_visitors
        global_stat.last_updated = datetime.now()
                
        # 更新当前会话记录（注意：ProgramRunRecord模型中需要添加这些字段）
        # current_session.period_unique_visitors = unique_visitors
        # current_session.period_days = running_days
        
        db.session.commit()
        
        logger.info(f"数据同步完成: 独立访客={unique_visitors}")
        
        return jsonify({
            'success': True,
            'data': {
                'unique_visitors': unique_visitors,
                'running_days': running_days,
                'session_start': session_start.strftime('%Y-%m-%d %H:%M:%S')
            },
            'message': '统计数据同步成功'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"同步数据失败: {e}")
        return jsonify({
            'success': False,
            'message': f'同步失败: {str(e)}'
        }), 500

@analytics_bp.route('/fix_data', methods=['POST'])
def fix_data_logic():
    """修复统计数据逻辑"""
    try:
        # 获取当前会话信息
        current_pid = os.getpid()
        current_session = ProgramRunRecord.query.filter_by(
            pid=current_pid, 
            status='running'
        ).first()
        
        if not current_session:
            return jsonify({
                'success': False,
                'message': '未找到当前运行中的会话记录'
            }), 404
        
        # 重新计算统计数据
        session_start = current_session.start_time
        
        # 计算运行天数
        running_days = (date.today() - session_start.date()).days
        
        # 重新计算总访问次数（统计所有前端页面，排除admin页面）
        total_visits = VisitRecord.query.filter(
            VisitRecord.visit_time >= session_start,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        # 重新计算独立访客数
        unique_visitors = VisitRecord.query.filter(
            VisitRecord.visit_time >= session_start,
            VisitRecord.is_unique_visitor == True,
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        # 重新计算今日访问次数
        today_visits = VisitRecord.query.filter(
            func.date(VisitRecord.visit_time) == date.today(),
            ~VisitRecord.page_url.like('/admin%'),  # 排除admin页面
            VisitRecord.page_url.in_(['/', '/introduction', '/charter', '/team', '/paper', '/algorithm', '/innovation', '/dynamic', '/algorithm-recruitment', '/project-recruitment'])
        ).count()
        
        # 更新全局统计记录
        global_stat = GlobalStatistics.query.first()
        if not global_stat:
            global_stat = GlobalStatistics()
            db.session.add(global_stat)
        
        global_stat.session_start_time = session_start
        global_stat.total_visits = total_visits
        global_stat.unique_visitors = unique_visitors
        global_stat.today_visits = today_visits
        global_stat.last_updated = datetime.now()
                
        # 更新当前会话记录
        current_session.period_visits = total_visits
        current_session.period_unique_visitors = unique_visitors
        current_session.period_days = running_days
        
        db.session.commit()
        
        logger.info(f"数据修复完成: 总访问={total_visits}, 独立访客={unique_visitors}, 今日访问={today_visits}")
        
        return jsonify({
            'success': True,
            'data': {
                'total_visits': total_visits,
                'unique_visitors': unique_visitors,
                'today_visits': today_visits,
                'running_days': running_days,
                'session_start': session_start.strftime('%Y-%m-%d %H:%M:%S')
            },
            'message': '统计数据修复成功'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"修复数据失败: {e}")
        return jsonify({
            'success': False,
            'message': f'修复失败: {str(e)}'
        }), 500 



 

 