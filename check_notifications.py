#!/usr/bin/env python3
import sqlite3

def check_notifications():
    conn = sqlite3.connect('acm_lab.db')
    cursor = conn.execute('''
        SELECT id, title, order_index, publish_date 
        FROM notifications 
        WHERE status = "published" 
        ORDER BY order_index ASC, publish_date DESC
    ''')
    rows = cursor.fetchall()
    
    print('通知排序 (按order_index ASC, publish_date DESC):')
    for i, row in enumerate(rows):
        print(f'{i+1}. ID: {row[0]}, Title: {row[1][:30]}..., order_index: {row[2]}, publish_date: {row[3]}')
    
    conn.close()
    return [row[0] for row in rows]

if __name__ == '__main__':
    notification_ids = check_notifications()
    print(f'\n通知ID顺序: {notification_ids}')
