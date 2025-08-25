#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analytics数据备份和恢复专用工具
专门用于备份和恢复网站访问统计数据
"""

import sqlite3
import json
import os
import shutil
from datetime import datetime
import argparse

DATABASE = 'acm_lab.db'
ANALYTICS_BACKUP_DIR = 'analytics_backups'

def ensure_backup_dir():
    """确保Analytics备份目录存在"""
    if not os.path.exists(ANALYTICS_BACKUP_DIR):
        os.makedirs(ANALYTICS_BACKUP_DIR)

def backup_analytics_data():
    """备份Analytics数据到JSON文件"""
    ensure_backup_dir()
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = os.path.join(ANALYTICS_BACKUP_DIR, f'analytics_backup_{timestamp}.json')
    
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        
        backup_data = {}
        
        # Analytics相关表
        analytics_tables = [
            'visit_records',        # 访问记录表
            'site_statistics',      # 每日统计表
            'program_run_records',  # 程序运行记录表
            'global_statistics'     # 全局统计表
        ]
        
        print(f"🔄 开始备份Analytics数据...")
        
        for table in analytics_tables:
            try:
                rows = conn.execute(f'SELECT * FROM {table}').fetchall()
                backup_data[table] = []
                
                for row in rows:
                    row_dict = dict(row)
                    
                    # 处理特殊JSON字段
                    if table == 'program_run_records' and 'host_info' in row_dict:
                        if row_dict['host_info']:
                            try:
                                row_dict['host_info'] = json.loads(row_dict['host_info'])
                            except json.JSONDecodeError:
                                pass
                    elif table == 'global_statistics' and 'value' in row_dict:
                        if row_dict['value']:
                            try:
                                row_dict['value'] = json.loads(row_dict['value'])
                            except json.JSONDecodeError:
                                pass
                    
                    backup_data[table].append(row_dict)
                
                record_count = len(backup_data[table])
                print(f"✅ 已备份 {table}: {record_count} 条记录")
                
            except sqlite3.OperationalError as e:
                print(f"⚠️  表 {table} 备份失败: {e}")
                backup_data[table] = []
        
        # 计算统计汇总信息
        total_visits = len(backup_data.get('visit_records', []))
        total_sessions = len(backup_data.get('program_run_records', []))
        total_daily_stats = len(backup_data.get('site_statistics', []))
        total_global_stats = len(backup_data.get('global_statistics', []))
        
        # 添加备份元信息
        backup_data['_analytics_metadata'] = {
            'backup_time': datetime.now().isoformat(),
            'database_file': DATABASE,
            'backup_type': 'analytics_only',
            'version': '2.0',
            'summary': {
                'total_visit_records': total_visits,
                'total_program_sessions': total_sessions,
                'total_daily_stats': total_daily_stats,
                'total_global_stats': total_global_stats
            },
            'tables_included': analytics_tables
        }
        
        # 写入JSON文件
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
        
        # 获取文件大小
        file_size = os.path.getsize(backup_file) / 1024  # KB
        
        print(f"\n📊 备份完成统计:")
        print(f"   📁 备份文件: {backup_file}")
        print(f"   📦 文件大小: {file_size:.1f} KB")
        print(f"   📈 访问记录: {total_visits} 条")
        print(f"   🖥️  运行会话: {total_sessions} 个")
        print(f"   📅 日统计: {total_daily_stats} 天")
        print(f"   🌐 全局统计: {total_global_stats} 项")
        
        return backup_file
        
    except Exception as e:
        print(f"❌ 备份失败: {e}")
        return None
    finally:
        conn.close()

def restore_analytics_data(backup_file):
    """从JSON备份文件恢复Analytics数据"""
    if not os.path.exists(backup_file):
        print(f"❌ 备份文件不存在: {backup_file}")
        return False
    
    # 备份当前数据库
    if os.path.exists(DATABASE):
        backup_current = f"{DATABASE}.before_analytics_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(DATABASE, backup_current)
        print(f"🔄 当前数据库已备份到: {backup_current}")
    
    try:
        # 读取备份数据
        with open(backup_file, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        # 验证备份文件
        if '_analytics_metadata' not in backup_data:
            print("⚠️  不是标准的Analytics备份文件，但将尝试恢复...")
        else:
            metadata = backup_data['_analytics_metadata']
            print(f"📋 Analytics备份信息:")
            print(f"   备份时间: {metadata.get('backup_time', '未知')}")
            print(f"   备份类型: {metadata.get('backup_type', '未知')}")
            print(f"   版本: {metadata.get('version', '未知')}")
            
            if 'summary' in metadata:
                summary = metadata['summary']
                print(f"   包含数据: 访问记录{summary.get('total_visit_records', 0)}条")
                print(f"           运行会话{summary.get('total_program_sessions', 0)}个")
        
        conn = sqlite3.connect(DATABASE)
        
        # Analytics相关表
        analytics_tables = [
            'visit_records', 'site_statistics', 'program_run_records', 'global_statistics'
        ]
        
        print(f"\n🧹 清空现有Analytics数据...")
        
        # 清空Analytics表（保留表结构）
        for table in analytics_tables:
            try:
                conn.execute(f'DELETE FROM {table}')
                print(f"✅ 已清空表 {table}")
            except sqlite3.OperationalError:
                print(f"⚠️  表 {table} 可能不存在，跳过清空")
        
        print(f"\n📥 恢复Analytics数据...")
        
        # 恢复数据
        restored_count = 0
        for table, records in backup_data.items():
            if table.startswith('_') or table not in analytics_tables:
                continue
                
            if not records:
                print(f"⚪ {table}: 无数据")
                continue
            
            # 获取表结构
            cursor = conn.execute(f"PRAGMA table_info({table})")
            columns = [row[1] for row in cursor.fetchall()]
            
            success_count = 0
            for record in records:
                try:
                    # 过滤有效字段
                    valid_data = {k: v for k, v in record.items() if k in columns}
                    
                    # 处理JSON字段
                    if table == 'program_run_records' and 'host_info' in valid_data:
                        if isinstance(valid_data['host_info'], (dict, list)):
                            valid_data['host_info'] = json.dumps(valid_data['host_info'], ensure_ascii=False)
                    elif table == 'global_statistics' and 'value' in valid_data:
                        if isinstance(valid_data['value'], (dict, list)):
                            valid_data['value'] = json.dumps(valid_data['value'], ensure_ascii=False)
                    
                    # 插入数据
                    placeholders = ', '.join(['?' for _ in valid_data])
                    column_names = ', '.join(valid_data.keys())
                    values = list(valid_data.values())
                    
                    conn.execute(
                        f"INSERT INTO {table} ({column_names}) VALUES ({placeholders})",
                        values
                    )
                    success_count += 1
                    
                except Exception as e:
                    print(f"⚠️  {table} 记录恢复失败: {e}")
                    continue
            
            print(f"✅ {table}: 成功恢复 {success_count} 条记录")
            restored_count += success_count
        
        conn.commit()
        
        print(f"\n🎉 Analytics数据恢复完成!")
        print(f"   总计恢复: {restored_count} 条记录")
        
        return True
        
    except Exception as e:
        print(f"❌ 恢复失败: {e}")
        return False
    finally:
        conn.close()

def list_analytics_backups():
    """列出所有Analytics备份文件"""
    ensure_backup_dir()
    
    backup_files = []
    if os.path.exists(ANALYTICS_BACKUP_DIR):
        for filename in os.listdir(ANALYTICS_BACKUP_DIR):
            if filename.startswith('analytics_backup_') and filename.endswith('.json'):
                filepath = os.path.join(ANALYTICS_BACKUP_DIR, filename)
                file_size = os.path.getsize(filepath) / 1024  # KB
                mod_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                backup_files.append({
                    'filename': filename,
                    'filepath': filepath,
                    'size_kb': file_size,
                    'modified_time': mod_time
                })
    
    if backup_files:
        print(f"📁 Analytics备份文件列表 ({ANALYTICS_BACKUP_DIR}):")
        print(f"{'文件名':<35} {'大小':<10} {'修改时间':<20}")
        print("-" * 70)
        
        # 按修改时间倒序排列
        backup_files.sort(key=lambda x: x['modified_time'], reverse=True)
        
        for backup in backup_files:
            print(f"{backup['filename']:<35} {backup['size_kb']:>6.1f}KB  {backup['modified_time'].strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"📭 {ANALYTICS_BACKUP_DIR} 目录中暂无备份文件")

def analytics_backup_info(backup_file):
    """显示备份文件详细信息"""
    if not os.path.exists(backup_file):
        print(f"❌ 备份文件不存在: {backup_file}")
        return
    
    try:
        with open(backup_file, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        print(f"📋 Analytics备份文件信息: {os.path.basename(backup_file)}")
        print("-" * 50)
        
        # 文件基本信息
        file_size = os.path.getsize(backup_file) / 1024
        mod_time = datetime.fromtimestamp(os.path.getmtime(backup_file))
        print(f"文件大小: {file_size:.1f} KB")
        print(f"修改时间: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 备份元信息
        if '_analytics_metadata' in backup_data:
            metadata = backup_data['_analytics_metadata']
            print(f"\n备份信息:")
            print(f"  备份时间: {metadata.get('backup_time', '未知')}")
            print(f"  备份类型: {metadata.get('backup_type', '未知')}")
            print(f"  版本: {metadata.get('version', '未知')}")
            
            if 'summary' in metadata:
                summary = metadata['summary']
                print(f"\n数据统计:")
                print(f"  访问记录: {summary.get('total_visit_records', 0)} 条")
                print(f"  运行会话: {summary.get('total_program_sessions', 0)} 个")
                print(f"  日统计: {summary.get('total_daily_stats', 0)} 天")
                print(f"  全局统计: {summary.get('total_global_stats', 0)} 项")
        
        # 表数据统计
        print(f"\n包含的表:")
        for table, records in backup_data.items():
            if table.startswith('_'):
                continue
            record_count = len(records) if isinstance(records, list) else 0
            print(f"  {table}: {record_count} 条记录")
            
    except Exception as e:
        print(f"❌ 读取备份信息失败: {e}")

def main():
    parser = argparse.ArgumentParser(description='Analytics数据备份和恢复工具')
    parser.add_argument('action', choices=['backup', 'restore', 'list', 'info'], 
                       help='操作类型: backup(备份), restore(恢复), list(列表), info(信息)')
    parser.add_argument('--file', help='备份文件路径(用于restore和info操作)')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        print("🚀 开始备份Analytics数据...")
        backup_file = backup_analytics_data()
        if backup_file:
            print(f"\n✨ 备份成功完成!")
            print(f"💡 恢复命令: python {__file__} restore --file {backup_file}")
        else:
            print("\n❌ 备份失败!")
            exit(1)
    
    elif args.action == 'restore':
        if not args.file:
            print("❌ 请指定备份文件: --file 备份文件路径")
            exit(1)
        
        print("🚀 开始恢复Analytics数据...")
        confirm = input("⚠️  此操作将覆盖现有Analytics数据，是否继续? (y/N): ")
        
        if confirm.lower() in ['y', 'yes']:
            success = restore_analytics_data(args.file)
            if success:
                print("\n✨ 恢复成功完成!")
            else:
                print("\n❌ 恢复失败!")
                exit(1)
        else:
            print("❌ 操作已取消")
    
    elif args.action == 'list':
        list_analytics_backups()
    
    elif args.action == 'info':
        if not args.file:
            print("❌ 请指定备份文件: --file 备份文件路径")
            exit(1)
        analytics_backup_info(args.file)

if __name__ == '__main__':
    main() 