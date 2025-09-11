#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
静态网站转换器测试脚本
用于验证修复后的转换器是否正确处理所有资源路径
"""

import os
import sys
from pathlib import Path
import subprocess
import time

def test_static_converter():
    """测试静态网站转换器"""
    print("🧪 开始测试静态网站转换器...")
    print("=" * 60)
    
    # 1. 运行转换器
    print("1️⃣ 运行静态网站转换器...")
    try:
        result = subprocess.run([sys.executable, "flask_to_static_converter.py"], 
                              capture_output=True, text=True, encoding='utf-8')
        if result.returncode == 0:
            print("✅ 转换器运行成功")
        else:
            print("❌ 转换器运行失败:")
            print(result.stderr)
            return False
    except Exception as e:
        print(f"❌ 运行转换器时出错: {e}")
        return False
    
    # 2. 检查输出目录
    print("\n2️⃣ 检查输出目录结构...")
    static_site = Path("static_site")
    if not static_site.exists():
        print("❌ static_site 目录不存在")
        return False
    
    required_files = [
        "index.html",
        "site_index.html", 
        "algorithm.html",
        "team.html",
        "paper.html",
        "innovation.html",
        "dynamic.html",
        ".nojekyll",
        "DEPLOY_GUIDE.md",
        "README.md"
    ]
    
    for file_name in required_files:
        if (static_site / file_name).exists():
            print(f"  ✅ {file_name}")
        else:
            print(f"  ❌ {file_name} - 缺失")
    
    required_dirs = [
        "css",
        "js",
        "images",
        "uploads",
        "data",
        "notification"
    ]
    
    for dir_name in required_dirs:
        if (static_site / dir_name).exists():
            print(f"  ✅ {dir_name}/")
        else:
            print(f"  ❌ {dir_name}/ - 缺失")
    
    # 3. 检查资源路径修复
    print("\n3️⃣ 检查资源路径修复...")
    
    # 检查主页面的资源路径
    index_file = static_site / "index.html"
    if index_file.exists():
        with open(index_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查CSS路径
        if './css/' in content:
            print("  ✅ CSS路径已修复为相对路径")
        elif '/static/css/' in content:
            print("  ❌ CSS路径仍为绝对路径")
        
        # 检查JS路径
        if './js/' in content:
            print("  ✅ JS路径已修复为相对路径")
        elif '/static/js/' in content:
            print("  ❌ JS路径仍为绝对路径")
        
        # 检查图片路径
        if './uploads/' in content:
            print("  ✅ 图片路径已修复为相对路径")
        elif '/static/uploads/' in content:
            print("  ❌ 图片路径仍为绝对路径")
        
        # 检查FontAwesome CDN
        if 'font-awesome' in content or 'fontawesome' in content:
            print("  ✅ FontAwesome CDN链接已添加")
        else:
            print("  ❓ 未检测到FontAwesome链接（如果页面无图标则正常）")
    
    # 4. 检查通知详情页面的路径
    print("\n4️⃣ 检查通知详情页面路径...")
    notification_dir = static_site / "notification"
    if notification_dir.exists():
        notification_files = list(notification_dir.glob("*.html"))
        if notification_files:
            sample_file = notification_files[0]
            with open(sample_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if '../css/' in content:
                print("  ✅ 通知详情页面CSS路径已修复")
            else:
                print("  ❌ 通知详情页面CSS路径未修复")
            
            if '../uploads/' in content:
                print("  ✅ 通知详情页面图片路径已修复")
            else:
                print("  ❓ 通知详情页面可能无图片引用")
    
    # 5. 检查数据文件
    print("\n5️⃣ 检查数据文件...")
    data_dir = static_site / "data"
    if data_dir.exists():
        json_files = list(data_dir.glob("*.json"))
        print(f"  ✅ 找到 {len(json_files)} 个数据文件")
        for json_file in json_files[:5]:  # 只显示前5个
            print(f"    - {json_file.name}")
        if len(json_files) > 5:
            print(f"    ... 和其他 {len(json_files) - 5} 个文件")
    
    # 6. 启动本地服务器进行测试
    print("\n6️⃣ 启动本地测试服务器...")
    print("🌐 在浏览器中访问 http://localhost:8000 来验证网站")
    print("📋 请检查以下项目:")
    print("   - 页面样式是否正常显示")
    print("   - 图片是否正确加载")
    print("   - 页面导航是否正常工作")
    print("   - 图标是否正常显示")
    print("   - 通知详情页面是否正常")
    
    try:
        os.chdir(static_site)
        print("\n🚀 启动HTTP服务器...")
        print("按 Ctrl+C 停止服务器")
        subprocess.run([sys.executable, "-m", "http.server", "8000"])
    except KeyboardInterrupt:
        print("\n✅ 服务器已停止")
    except Exception as e:
        print(f"\n❌ 启动服务器失败: {e}")
    
    return True

def main():
    """主函数"""
    print("🏛️ ACM实验室静态网站转换器测试")
    print("=" * 60)
    
    # 确保在正确的目录
    if not Path("flask_to_static_converter.py").exists():
        print("❌ 请在包含 flask_to_static_converter.py 的目录下运行此脚本")
        return
    
    success = test_static_converter()
    
    if success:
        print("\n" + "=" * 60)
        print("🎉 测试完成！")
        print("=" * 60)
        print("📋 部署到GitHub Pages的步骤：")
        print("1. 将 static_site 目录下的所有文件上传到GitHub仓库")
        print("2. 在仓库设置中启用GitHub Pages")
        print("3. 选择主分支作为发布源")
        print("4. 等待几分钟后访问您的网站")
        print("📖 详细步骤请查看 static_site/DEPLOY_GUIDE.md")

if __name__ == "__main__":
    main()
