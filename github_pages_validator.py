#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Pages 兼容性验证器
检查静态网站是否已正确配置以在GitHub Pages上正常工作
"""

import os
import re
from pathlib import Path
import json

class GitHubPagesValidator:
    """GitHub Pages兼容性验证器"""
    
    def __init__(self, static_site_dir="static_site"):
        self.static_site = Path(static_site_dir)
        self.issues = []
        self.warnings = []
        self.successes = []
    
    def validate_all(self):
        """执行所有验证检查"""
        print("🔍 GitHub Pages兼容性检查")
        print("=" * 50)
        
        self.check_directory_structure()
        self.check_file_paths()
        self.check_resource_links()
        self.check_image_paths()
        self.check_github_pages_config()
        self.check_file_sizes()
        
        self.print_results()
    
    def check_directory_structure(self):
        """检查目录结构"""
        print("📁 检查目录结构...")
        
        if not self.static_site.exists():
            self.issues.append("static_site 目录不存在")
            return
        
        required_files = [
            "index.html",
            ".nojekyll",
            "css",
            "js",
            "uploads"
        ]
        
        for item in required_files:
            path = self.static_site / item
            if path.exists():
                self.successes.append(f"✅ {item} 存在")
            else:
                self.issues.append(f"❌ {item} 缺失")
    
    def check_file_paths(self):
        """检查HTML文件中的路径引用"""
        print("🔗 检查文件路径...")
        
        html_files = list(self.static_site.glob("*.html"))
        html_files.extend(self.static_site.glob("**/*.html"))
        
        for html_file in html_files:
            self._check_html_file_paths(html_file)
    
    def _check_html_file_paths(self, html_file):
        """检查单个HTML文件的路径"""
        try:
            with open(html_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            relative_path = html_file.relative_to(self.static_site)
            
            # 检查绝对路径（应该避免）
            absolute_paths = re.findall(r'(?:src|href)="/static/([^"]*)"', content)
            if absolute_paths:
                self.issues.append(f"❌ {relative_path}: 发现绝对路径 /static/")
            
            # 检查相对路径是否正确
            css_refs = re.findall(r'href="([^"]*\.css)"', content)
            for css_ref in css_refs:
                if not css_ref.startswith('http') and not css_ref.startswith('//'):
                    css_path = self._resolve_path(html_file, css_ref)
                    if not css_path.exists():
                        self.issues.append(f"❌ {relative_path}: CSS文件不存在 {css_ref}")
            
            # 检查JS文件路径
            js_refs = re.findall(r'src="([^"]*\.js)"', content)
            for js_ref in js_refs:
                if not js_ref.startswith('http') and not js_ref.startswith('//'):
                    js_path = self._resolve_path(html_file, js_ref)
                    if not js_path.exists():
                        self.issues.append(f"❌ {relative_path}: JS文件不存在 {js_ref}")
                        
        except Exception as e:
            self.issues.append(f"❌ 读取文件失败 {html_file}: {e}")
    
    def _resolve_path(self, html_file, relative_ref):
        """解析相对路径"""
        if relative_ref.startswith('./'):
            return html_file.parent / relative_ref[2:]
        elif relative_ref.startswith('../'):
            return html_file.parent / relative_ref
        else:
            return html_file.parent / relative_ref
    
    def check_resource_links(self):
        """检查资源链接"""
        print("🎨 检查资源链接...")
        
        # 检查CSS文件是否存在
        css_dir = self.static_site / "css"
        if css_dir.exists():
            css_files = list(css_dir.glob("*.css"))
            self.successes.append(f"✅ 找到 {len(css_files)} 个CSS文件")
            
            # 检查CSS文件中的字体引用
            for css_file in css_files:
                self._check_css_font_references(css_file)
        else:
            self.issues.append("❌ css 目录不存在")
        
        # 检查JS文件是否存在
        js_dir = self.static_site / "js"
        if js_dir.exists():
            js_files = list(js_dir.glob("*.js"))
            self.successes.append(f"✅ 找到 {len(js_files)} 个JS文件")
        else:
            self.issues.append("❌ js 目录不存在")
    
    def _check_css_font_references(self, css_file):
        """检查CSS文件中的字体引用"""
        try:
            with open(css_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 检查字体文件引用
            font_refs = re.findall(r'url\([\'"]?([^\'")]*\.(woff2?|ttf|eot|svg))[\'"]?\)', content)
            for font_ref, ext in font_refs:
                if not font_ref.startswith('http') and not font_ref.startswith('//'):
                    font_path = self._resolve_path(css_file, font_ref)
                    if not font_path.exists():
                        self.warnings.append(f"⚠️ 字体文件可能不存在: {font_ref}")
                        
        except Exception as e:
            self.warnings.append(f"⚠️ 检查CSS文件失败 {css_file}: {e}")
    
    def check_image_paths(self):
        """检查图片路径"""
        print("🖼️ 检查图片路径...")
        
        uploads_dir = self.static_site / "uploads"
        if uploads_dir.exists():
            image_files = []
            for ext in ['*.jpg', '*.jpeg', '*.png', '*.gif', '*.svg', '*.webp']:
                image_files.extend(uploads_dir.rglob(ext))
            
            self.successes.append(f"✅ 找到 {len(image_files)} 个图片文件")
            
            # 检查是否有大文件
            large_files = []
            for img_file in image_files:
                size_mb = img_file.stat().st_size / (1024 * 1024)
                if size_mb > 10:  # 超过10MB的图片
                    large_files.append(f"{img_file.name} ({size_mb:.1f}MB)")
            
            if large_files:
                self.warnings.append(f"⚠️ 发现大图片文件，可能影响加载速度: {', '.join(large_files[:3])}")
        else:
            self.warnings.append("⚠️ uploads 目录不存在，没有图片资源")
    
    def check_github_pages_config(self):
        """检查GitHub Pages配置"""
        print("⚙️ 检查GitHub Pages配置...")
        
        # 检查.nojekyll文件
        nojekyll = self.static_site / ".nojekyll"
        if nojekyll.exists():
            self.successes.append("✅ .nojekyll 文件存在（确保所有文件被发布）")
        else:
            self.issues.append("❌ .nojekyll 文件缺失（可能导致某些文件不被发布）")
        
        # 检查CNAME文件
        cname = self.static_site / "CNAME"
        if cname.exists():
            self.successes.append("✅ CNAME 文件存在（自定义域名配置）")
        else:
            self.warnings.append("⚠️ 无CNAME文件（如果不使用自定义域名则正常）")
        
        # 检查部署指南
        deploy_guide = self.static_site / "DEPLOY_GUIDE.md"
        if deploy_guide.exists():
            self.successes.append("✅ 部署指南存在")
        else:
            self.warnings.append("⚠️ 部署指南缺失")
    
    def check_file_sizes(self):
        """检查文件大小限制"""
        print("📏 检查文件大小...")
        
        large_files = []
        all_files = list(self.static_site.rglob("*"))
        
        for file_path in all_files:
            if file_path.is_file():
                size_mb = file_path.stat().st_size / (1024 * 1024)
                if size_mb > 100:  # GitHub Pages 100MB 限制
                    large_files.append(f"{file_path.name} ({size_mb:.1f}MB)")
                elif size_mb > 50:  # 警告阈值
                    self.warnings.append(f"⚠️ 大文件: {file_path.name} ({size_mb:.1f}MB)")
        
        if large_files:
            for large_file in large_files:
                self.issues.append(f"❌ 文件超过100MB限制: {large_file}")
        else:
            self.successes.append("✅ 所有文件都在大小限制范围内")
    
    def print_results(self):
        """打印验证结果"""
        print("\n" + "=" * 50)
        print("🔍 验证结果")
        print("=" * 50)
        
        if self.successes:
            print("\n✅ 成功项目:")
            for success in self.successes:
                print(f"   {success}")
        
        if self.warnings:
            print("\n⚠️ 警告项目:")
            for warning in self.warnings:
                print(f"   {warning}")
        
        if self.issues:
            print("\n❌ 需要修复的问题:")
            for issue in self.issues:
                print(f"   {issue}")
        else:
            print("\n🎉 恭喜！网站已准备好部署到GitHub Pages!")
        
        print("\n📊 总结:")
        print(f"   ✅ 成功: {len(self.successes)}")
        print(f"   ⚠️ 警告: {len(self.warnings)}")
        print(f"   ❌ 错误: {len(self.issues)}")
        
        if len(self.issues) == 0:
            print("\n🚀 部署建议:")
            print("   1. 将 static_site 目录下的所有文件上传到GitHub仓库")
            print("   2. 在仓库设置中启用GitHub Pages")
            print("   3. 等待几分钟后访问您的网站")

def main():
    """主函数"""
    print("🏛️ ACM实验室 GitHub Pages兼容性验证器")
    print("=" * 50)
    
    validator = GitHubPagesValidator()
    validator.validate_all()

if __name__ == "__main__":
    main()
