# ACM实验室静态网站部署指南

## 🎯 问题解决方案

这个优化版本的 `flask_to_static_converter.py` 专门解决了GitHub Pages部署时的常见问题：

### ✅ 已修复的问题

1. **CSS样式丢失** - 修复了所有CSS文件路径，确保相对路径正确
2. **图标消失** - 自动添加FontAwesome CDN链接，确保图标正常显示
3. **图片无法加载** - 全面修复uploads目录下的图片路径
4. **字体文件缺失** - 自动复制和修复字体文件路径
5. **页面导航错误** - 修复所有页面间跳转链接

### 🔧 新增功能

1. **智能路径修复** - 自动处理各种路径格式
2. **GitHub Pages优化** - 生成.nojekyll等配置文件
3. **部署指南** - 自动生成详细的部署说明
4. **兼容性检查** - 提供验证工具确保部署成功

## 🚀 使用步骤

### 第一步：运行转换器

```bash
python flask_to_static_converter.py
```

转换器将会：
- 导出数据库数据为JSON
- 渲染所有页面为静态HTML
- 修复所有资源路径
- 复制静态资源文件
- 生成GitHub Pages配置

### 第二步：验证转换结果

```bash
python test_static_converter.py
```

这会启动本地服务器并进行基本验证。

### 第三步：检查GitHub Pages兼容性

```bash
python github_pages_validator.py
```

这会检查：
- 文件路径是否正确
- 资源链接是否有效
- 文件大小是否符合限制
- GitHub Pages配置是否完整

### 第四步：部署到GitHub Pages

1. **创建GitHub仓库**
   - 在GitHub上创建新仓库（如：`acm-lab-website`）

2. **上传文件**
   - 将 `static_site` 目录下的**所有文件**上传到仓库根目录
   - ⚠️ 注意：是目录**内**的文件，不是目录本身

3. **启用GitHub Pages**
   - 进入仓库设置（Settings）
   - 滚动到 "Pages" 部分
   - 选择 "Deploy from a branch"
   - 选择 "main" 分支和 "/ (root)" 文件夹
   - 点击 "Save"

4. **等待部署**
   - 等待几分钟（通常1-10分钟）
   - 访问 `https://username.github.io/repository-name`

## 📁 输出文件结构

```
static_site/
├── index.html              # 实验室首页
├── site_index.html         # 网站导航首页  
├── algorithm.html          # 算法页面
├── team.html               # 团队页面
├── paper.html              # 论文页面
├── innovation.html         # 科创页面
├── dynamic.html            # 动态页面
├── .nojekyll              # GitHub Pages配置
├── DEPLOY_GUIDE.md        # 部署指南
├── README.md              # 说明文档
├── notification/          # 通知详情页面
├── data/                  # 静态数据文件
├── css/                   # 样式文件
├── js/                    # JavaScript文件
├── images/                # 图片资源
└── uploads/               # 上传文件
```

## 🔧 关键修复内容

### 1. 路径修复

**修复前：**
```html
<link href="/static/css/style.css" rel="stylesheet">
<img src="/static/uploads/avatar.jpg">
```

**修复后：**
```html
<link href="./css/style.css" rel="stylesheet">
<img src="./uploads/avatar.jpg">
```

### 2. 字体图标修复

自动添加FontAwesome CDN：
```html
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
```

### 3. 通知详情页面路径

**子目录页面使用相对路径：**
```html
<!-- notification/1.html -->
<link href="../css/style.css" rel="stylesheet">
<img src="../uploads/image.jpg">
```

### 4. CSS内部路径修复

**CSS文件中的字体路径：**
```css
/* 修复前 */
@font-face {
    src: url('/static/fonts/font.woff2');
}

/* 修复后 */  
@font-face {
    src: url('../fonts/font.woff2');
}
```

## 🆘 常见问题解决

### 问题1：样式仍然丢失

**解决方案：**
1. 检查浏览器开发者工具的Network选项卡
2. 确认CSS文件是否正确加载
3. 检查文件路径大小写是否正确

### 问题2：图片无法显示

**解决方案：**
1. 确认图片文件已上传到GitHub
2. 检查图片文件名是否包含特殊字符
3. 验证图片路径大小写

### 问题3：图标不显示

**解决方案：**
1. 检查网络连接（图标使用CDN）
2. 确认FontAwesome CDN链接有效
3. 检查浏览器控制台是否有错误

### 问题4：页面导航错误

**解决方案：**
1. 确认所有HTML文件都在正确位置
2. 检查链接路径是否正确
3. 验证文件名是否匹配

## 📊 验证部署成功

部署成功后，您的网站应该：

- ✅ 页面样式正常显示
- ✅ 所有图片正确加载  
- ✅ 页面导航正常工作
- ✅ 图标正常显示
- ✅ 响应式布局工作正常
- ✅ 通知详情页面正常访问

## 🔄 更新网站

如果需要更新内容：

1. 在原Flask应用中更新数据
2. 重新运行 `flask_to_static_converter.py`
3. 将更新的文件重新上传到GitHub
4. GitHub Pages会自动重新部署

## 💡 优化建议

1. **图片优化** - 压缩大图片以提高加载速度
2. **缓存策略** - GitHub Pages有缓存，更新可能需要几分钟
3. **自定义域名** - 可以使用CNAME文件配置自定义域名
4. **SEO优化** - 静态HTML有利于搜索引擎收录

---

如果在部署过程中遇到任何问题，请检查：
1. `static_site/DEPLOY_GUIDE.md` - 详细部署说明
2. 运行验证脚本确认文件完整性
3. 检查GitHub Pages设置是否正确

祝您部署成功！🎉
