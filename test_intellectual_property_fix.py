#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识产权管理模块图片URL保存问题测试脚本
用于验证修复后的功能是否正常工作
"""

import requests
import json
import sys

def test_intellectual_property_api():
    """测试知识产权API的图片URL保存功能"""
    
    base_url = "http://localhost:5000"  # 假设Flask应用运行在5000端口
    
    print("🧪 开始测试知识产权管理模块图片URL保存功能...")
    
    # 测试数据
    test_data = {
        "title": "测试专利",
        "description": "这是一个测试专利",
        "type": "patent",
        "category": "软件",
        "application_date": "2024-01-01",
        "grant_date": "2024-06-01",
        "patent_number": "CN202410000001",
        "inventors": "测试发明人",
        "image_url": "https://example.com/test-image.jpg",  # 测试图片URL
        "status": "active"
    }
    
    try:
        # 1. 创建新的知识产权记录
        print("📝 步骤1: 创建新的知识产权记录...")
        create_response = requests.post(
            f"{base_url}/api/innovation/intellectual-properties",
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if create_response.status_code == 201:
            created_item = create_response.json()
            item_id = created_item['id']
            print(f"✅ 创建成功，ID: {item_id}")
            print(f"🖼️ 原始图片URL: {created_item.get('image_url')}")
        else:
            print(f"❌ 创建失败: {create_response.status_code}")
            print(create_response.text)
            return False
        
        # 2. 更新图片URL
        print("\n📝 步骤2: 更新图片URL...")
        updated_image_url = "https://example.com/updated-image.jpg"
        update_data = {
            "image_url": updated_image_url
        }
        
        update_response = requests.put(
            f"{base_url}/api/innovation/intellectual-properties/{item_id}",
            json=update_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if update_response.status_code == 200:
            updated_item = update_response.json()
            print(f"✅ 更新成功")
            print(f"🖼️ 更新后图片URL: {updated_item.get('image_url')}")
            
            # 验证图片URL是否正确更新
            if updated_item.get('image_url') == updated_image_url:
                print("✅ 图片URL更新验证成功！")
                return True
            else:
                print("❌ 图片URL更新验证失败！")
                return False
        else:
            print(f"❌ 更新失败: {update_response.status_code}")
            print(update_response.text)
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务器，请确保Flask应用正在运行")
        return False
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {str(e)}")
        return False

def test_empty_image_url():
    """测试空图片URL的处理"""
    
    base_url = "http://localhost:5000"
    
    print("\n🧪 测试空图片URL处理...")
    
    try:
        # 创建记录
        test_data = {
            "title": "测试专利2",
            "description": "测试空图片URL",
            "type": "patent",
            "image_url": "",  # 空字符串
            "status": "active"
        }
        
        create_response = requests.post(
            f"{base_url}/api/innovation/intellectual-properties",
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        if create_response.status_code == 201:
            created_item = create_response.json()
            item_id = created_item['id']
            print(f"✅ 创建成功，ID: {item_id}")
            print(f"🖼️ 空图片URL: '{created_item.get('image_url')}'")
            
            # 更新为空字符串
            update_data = {"image_url": ""}
            update_response = requests.put(
                f"{base_url}/api/innovation/intellectual-properties/{item_id}",
                json=update_data,
                headers={'Content-Type': 'application/json'}
            )
            
            if update_response.status_code == 200:
                updated_item = update_response.json()
                print(f"✅ 更新为空字符串成功")
                print(f"🖼️ 更新后图片URL: '{updated_item.get('image_url')}'")
                return True
            else:
                print(f"❌ 更新失败: {update_response.status_code}")
                return False
        else:
            print(f"❌ 创建失败: {create_response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 知识产权管理模块图片URL保存问题测试")
    print("=" * 50)
    
    # 运行测试
    test1_result = test_intellectual_property_api()
    test2_result = test_empty_image_url()
    
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    print(f"✅ 图片URL更新测试: {'通过' if test1_result else '失败'}")
    print(f"✅ 空图片URL处理测试: {'通过' if test2_result else '失败'}")
    
    if test1_result and test2_result:
        print("🎉 所有测试通过！修复成功！")
        sys.exit(0)
    else:
        print("❌ 部分测试失败，需要进一步检查")
        sys.exit(1)


