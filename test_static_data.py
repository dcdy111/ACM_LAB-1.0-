#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
静态网站数据加载测试脚本
验证生成的静态网站是否能正确加载和显示数据
"""

import requests
import time
from pathlib import Path

def test_static_data_loading():
    """测试静态网站数据加载功能"""
    print("🧪 开始测试静态网站数据加载...")
    
    base_url = "http://localhost:8001"
    
    # 等待服务器启动
    print("⏳ 等待服务器启动...")
    time.sleep(2)
    
    # 测试页面和数据加载
    test_cases = [
        {
            "name": "首页",
            "url": f"{base_url}/",
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer",
                "team_members",
                "papers",
                "activities"
            ]
        },
        {
            "name": "团队页面",
            "url": f"{base_url}/team.html",
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer",
                "team_members",
                "advisors"
            ]
        },
        {
            "name": "论文页面", 
            "url": f"{base_url}/paper.html",
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer",
                "papers",
                "frontend_papers"
            ]
        },
        {
            "name": "科创页面",
            "url": f"{base_url}/innovation.html", 
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer",
                "innovation_projects"
            ]
        },
        {
            "name": "动态页面",
            "url": f"{base_url}/dynamic.html",
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer", 
                "activities"
            ]
        },
        {
            "name": "算法页面",
            "url": f"{base_url}/algorithm.html",
            "checks": [
                "window.STATIC_DATA",
                "window.StaticRenderer",
                "algorithms",
                "algorithm_awards"
            ]
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        print(f"\n📄 测试 {test_case['name']}...")
        try:
            response = requests.get(test_case['url'], timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                # 检查各项内容
                checks_passed = 0
                total_checks = len(test_case['checks'])
                
                for check in test_case['checks']:
                    if check in content:
                        checks_passed += 1
                        print(f"  ✅ {check}: 找到")
                    else:
                        print(f"  ❌ {check}: 未找到")
                
                success_rate = (checks_passed / total_checks) * 100
                results.append({
                    "name": test_case['name'],
                    "status": "成功" if response.status_code == 200 else "失败",
                    "success_rate": success_rate,
                    "checks_passed": checks_passed,
                    "total_checks": total_checks
                })
                
                print(f"  📊 检查通过率: {success_rate:.1f}% ({checks_passed}/{total_checks})")
                
            else:
                print(f"  ❌ HTTP错误: {response.status_code}")
                results.append({
                    "name": test_case['name'],
                    "status": f"HTTP {response.status_code}",
                    "success_rate": 0,
                    "checks_passed": 0,
                    "total_checks": len(test_case['checks'])
                })
                
        except Exception as e:
            print(f"  ❌ 请求异常: {e}")
            results.append({
                "name": test_case['name'],
                "status": f"异常: {e}",
                "success_rate": 0,
                "checks_passed": 0,
                "total_checks": len(test_case['checks'])
            })
    
    # 输出测试总结
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)
    
    for result in results:
        status_icon = "✅" if result['success_rate'] >= 80 else "⚠️" if result['success_rate'] >= 50 else "❌"
        print(f"{status_icon} {result['name']}: {result['success_rate']:.1f}% ({result['checks_passed']}/{result['total_checks']}) - {result['status']}")
    
    # 计算总体成功率
    total_checks = sum(r['total_checks'] for r in results)
    total_passed = sum(r['checks_passed'] for r in results)
    overall_success = (total_passed / total_checks) * 100 if total_checks > 0 else 0
    
    print(f"\n🎯 总体成功率: {overall_success:.1f}% ({total_passed}/{total_checks})")
    
    if overall_success >= 80:
        print("🎉 静态网站数据加载测试通过！")
    elif overall_success >= 50:
        print("⚠️ 静态网站数据加载部分正常，建议检查未通过的项目")
    else:
        print("❌ 静态网站数据加载存在问题，需要修复")
    
    return overall_success >= 80

if __name__ == "__main__":
    success = test_static_data_loading()
    exit(0 if success else 1)
