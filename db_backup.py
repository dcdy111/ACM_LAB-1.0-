#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库备份和恢复工具
用于备份和恢复ACM实验室系统的数据
"""

import sqlite3
import json
import os
import shutil
from datetime import datetime
import argparse

DATABASE = 'acm_lab.db'
BACKUP_DIR = 'backups'

def ensure_backup_dir():
    """确保备份目录存在"""
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)

def backup_database():
    """备份数据库到JSON文件"""
    ensure_backup_dir()
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = os.path.join(BACKUP_DIR, f'acm_lab_backup_{timestamp}.json')
    
    try:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        
        backup_data = {}
        
        # 备份各个表的数据
        tables = [
            'users', 'team_members', 'research_projects', 
            'papers', 'algorithms', 'innovation_projects', 'activities'
        ]
        
        # 备份访问统计相关表
        analytics_tables = [
            'visit_records', 'site_statistics', 'program_run_records', 'global_statistics'
        ]
        
        # 备份所有表（包含业务表和统计表）
        all_tables = tables + analytics_tables
        
        for table in all_tables:
            try:
                rows = conn.execute(f'SELECT * FROM {table}').fetchall()
                backup_data[table] = []
                for row in rows:
                    row_dict = dict(row)
                    # 解析JSON字段
                    if table == 'research_projects' and 'members' in row_dict:
                        if row_dict['members']:
                            try:
                                row_dict['members'] = json.loads(row_dict['members'])
                            except:
                                pass
                    elif table == 'papers' and 'authors' in row_dict:
                        if row_dict['authors']:
                            try:
                                row_dict['authors'] = json.loads(row_dict['authors'])
                            except:
                                pass
                    elif table == 'innovation_projects' and 'team_members' in row_dict:
                        if row_dict['team_members']:
                            try:
                                row_dict['team_members'] = json.loads(row_dict['team_members'])
                            except:
                                pass
                    elif table == 'activities' and 'tags' in row_dict:
                        if row_dict['tags']:
                            try:
                                row_dict['tags'] = json.loads(row_dict['tags'])
                            except:
                                pass
                    elif table == 'program_run_records' and 'host_info' in row_dict:
                        # 处理程序运行记录的host_info JSON字段
                        if row_dict['host_info']:
                            try:
                                row_dict['host_info'] = json.loads(row_dict['host_info'])
                            except:
                                pass
                    elif table == 'global_statistics' and 'value' in row_dict:
                        # 处理全局统计的value JSON字段
                        if row_dict['value']:
                            try:
                                row_dict['value'] = json.loads(row_dict['value'])
                            except:
                                pass
                    
                    backup_data[table].append(row_dict)
                    
                table_type = "统计表" if table in analytics_tables else "业务表"
                print(f"✅ 已备份{table_type} {table}: {len(backup_data[table])} 条记录")
            except sqlite3.OperationalError as e:
                print(f"⚠️ 表 {table} 可能不存在，跳过: {e}")
                backup_data[table] = []
        
        # 添加备份元信息
        backup_data['_metadata'] = {
            'backup_time': datetime.now().isoformat(),
            'database_file': DATABASE,
            'version': '1.0'
        }
        
        # 写入JSON文件
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
        
        # 复制数据库文件
        db_backup_file = os.path.join(BACKUP_DIR, f'acm_lab_db_{timestamp}.sqlite')
        if os.path.exists(DATABASE):
            shutil.copy2(DATABASE, db_backup_file)
            print(f"✅ 数据库文件已备份到: {db_backup_file}")
        
        print(f"🎉 数据备份完成！")
        print(f"📄 JSON备份文件: {backup_file}")
        print(f"📊 总共备份了 {sum(len(data) for data in backup_data.values() if isinstance(data, list))} 条记录")
        
        return backup_file
        
    except Exception as e:
        print(f"❌ 备份失败: {e}")
        return None
    finally:
        conn.close()

def restore_database(backup_file):
    """从JSON备份文件恢复数据库"""
    if not os.path.exists(backup_file):
        print(f"❌ 备份文件不存在: {backup_file}")
        return False
    
    # 备份当前数据库
    if os.path.exists(DATABASE):
        backup_current = f"{DATABASE}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(DATABASE, backup_current)
        print(f"🔄 当前数据库已备份到: {backup_current}")
    
    try:
        # 读取备份数据
        with open(backup_file, 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        # 验证备份文件
        if '_metadata' not in backup_data:
            print("⚠️ 备份文件格式可能不正确，但将尝试恢复...")
        else:
            metadata = backup_data['_metadata']
            print(f"📋 备份信息:")
            print(f"   备份时间: {metadata.get('backup_time', '未知')}")
            print(f"   原数据库: {metadata.get('database_file', '未知')}")
            print(f"   版本: {metadata.get('version', '未知')}")
        
        conn = sqlite3.connect(DATABASE)
        
        # 清空现有数据（保留表结构）
        tables = [
            'users', 'team_members', 'research_projects', 
            'papers', 'algorithms', 'innovation_projects', 'activities'
        ]
        
        # 包含访问统计相关表
        analytics_tables = [
            'visit_records', 'site_statistics', 'program_run_records', 'global_statistics'
        ]
        
        # 恢复所有表
        all_tables = tables + analytics_tables
        
        for table in all_tables:
            try:
                conn.execute(f'DELETE FROM {table}')
                table_type = "统计表" if table in analytics_tables else "业务表"  
                print(f"🧹 已清空{table_type} {table}")
            except sqlite3.OperationalError:
                print(f"⚠️ 表 {table} 可能不存在，跳过清空")
        
        # 恢复数据
        for table, records in backup_data.items():
            if table.startswith('_') or not isinstance(records, list):
                continue
                
            if not records:
                print(f"⏭️ 表 {table} 无数据，跳过")
                continue
            
            try:
                for record in records:
                    # 处理JSON字段
                    if table == 'research_projects' and 'members' in record:
                        if isinstance(record['members'], list):
                            record['members'] = json.dumps(record['members'], ensure_ascii=False)
                    elif table == 'papers' and 'authors' in record:
                        if isinstance(record['authors'], list):
                            record['authors'] = json.dumps(record['authors'], ensure_ascii=False)
                    elif table == 'innovation_projects' and 'team_members' in record:
                        if isinstance(record['team_members'], list):
                            record['team_members'] = json.dumps(record['team_members'], ensure_ascii=False)
                    elif table == 'activities' and 'tags' in record:
                        if isinstance(record['tags'], list):
                            record['tags'] = json.dumps(record['tags'], ensure_ascii=False)
                    
                    # 构建插入语句
                    columns = list(record.keys())
                    values = [record[col] for col in columns]
                    placeholders = ', '.join(['?' for _ in columns])
                    columns_str = ', '.join(columns)
                    
                    query = f'INSERT INTO {table} ({columns_str}) VALUES ({placeholders})'
                    conn.execute(query, values)
                
                print(f"✅ 已恢复表 {table}: {len(records)} 条记录")
                
            except Exception as e:
                print(f"❌ 恢复表 {table} 时出错: {e}")
        
        conn.commit()
        print("🎉 数据库恢复完成！")
        return True
        
    except Exception as e:
        print(f"❌ 恢复失败: {e}")
        return False
    finally:
        conn.close()

def list_backups():
    """列出所有备份文件"""
    ensure_backup_dir()
    
    json_backups = []
    db_backups = []
    
    for file in os.listdir(BACKUP_DIR):
        if file.startswith('acm_lab_backup_') and file.endswith('.json'):
            json_backups.append(file)
        elif file.startswith('acm_lab_db_') and file.endswith('.sqlite'):
            db_backups.append(file)
    
    json_backups.sort(reverse=True)
    db_backups.sort(reverse=True)
    
    print("📋 可用的备份文件:")
    print("\n🗂️ JSON格式备份:")
    for i, backup in enumerate(json_backups[:10], 1):  # 显示最近10个
        file_path = os.path.join(BACKUP_DIR, backup)
        file_size = os.path.getsize(file_path) / 1024  # KB
        print(f"   {i}. {backup} ({file_size:.1f} KB)")
    
    print("\n💾 数据库文件备份:")
    for i, backup in enumerate(db_backups[:5], 1):  # 显示最近5个
        file_path = os.path.join(BACKUP_DIR, backup)
        file_size = os.path.getsize(file_path) / 1024  # KB
        print(f"   {i}. {backup} ({file_size:.1f} KB)")
    
    return json_backups

def main():
    parser = argparse.ArgumentParser(description='ACM实验室数据库备份和恢复工具')
    parser.add_argument('action', choices=['backup', 'restore', 'list'], 
                       help='执行的操作: backup(备份), restore(恢复), list(列出备份)')
    parser.add_argument('--file', '-f', help='恢复时指定的备份文件路径')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        print("🚀 开始备份数据库...")
        backup_database()
        
    elif args.action == 'restore':
        if not args.file:
            print("❌ 请使用 --file 参数指定要恢复的备份文件")
            backups = list_backups()
            if backups:
                print(f"\n💡 示例: python {__file__} restore --file {BACKUP_DIR}/{backups[0]}")
            return
        
        print(f"🔄 开始从备份文件恢复数据库: {args.file}")
        confirm = input("⚠️ 这将覆盖当前数据库，确认继续吗? (y/N): ")
        if confirm.lower() == 'y':
            restore_database(args.file)
        else:
            print("❌ 恢复操作已取消")
            
    elif args.action == 'list':
        list_backups()

if __name__ == '__main__':
    main() 