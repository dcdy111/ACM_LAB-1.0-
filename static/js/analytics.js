/**
 * ACM实验室网站访客统计追踪系统
 * 实现规则：同一用户1小时内重复访问同一页面不重复计数
 * 独立访客基于IP地址判断
 */

(function() {
    'use strict';
    
    // 配置选项
    const config = {
        apiEndpoint: '/api/analytics/record_visit',
        cooldownPeriod: 60 * 60 * 1000, // 1小时冷却期
        enableDebug: false // 关闭调试模式
    };
    
    // 调试日志
    function debugLog(message, data = null) {
        if (config.enableDebug) {
            console.log('[Analytics]', message, data || '');
        }
    }
    
    // 获取页面信息
    function getPageInfo() {
        return {
            page_url: window.location.pathname,
            page_title: document.title,
            full_url: window.location.href,
            user_agent: navigator.userAgent,
            referrer: document.referrer,
            screen_resolution: `${screen.width}x${screen.height}`,
            viewport_size: `${window.innerWidth}x${window.innerHeight}`,
            language: navigator.language,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            visit_time: new Date().toISOString(),
            session_id: getOrCreateSessionId()
        };
    }
    
    // 获取或创建会话ID
    function getOrCreateSessionId() {
        let sessionId = sessionStorage.getItem('analytics_session_id');
        if (!sessionId) {
            sessionId = generateSessionId();
            sessionStorage.setItem('analytics_session_id', sessionId);
        }
        return sessionId;
    }
    
    // 生成会话ID
    function generateSessionId() {
        return 'sess_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    // 检查是否在冷却期内
    function isInCooldownPeriod(pageUrl) {
        const lastVisitKey = `analytics_last_visit_${pageUrl}`;
        const lastVisitTime = localStorage.getItem(lastVisitKey);
        
        if (!lastVisitTime) return false;
        
        const currentTime = Date.now();
        const timeDiff = currentTime - parseInt(lastVisitTime);
        
        return timeDiff < config.cooldownPeriod;
    }
    
    // 记录访问时间
    function recordVisitTime(pageUrl) {
        const lastVisitKey = `analytics_last_visit_${pageUrl}`;
        localStorage.setItem(lastVisitKey, Date.now().toString());
    }
    
    // 发送访问数据到服务器
    async function sendVisitData(pageInfo) {
        try {
            const response = await fetch(config.apiEndpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest' // 恢复X-Requested-With头
                },
                body: JSON.stringify(pageInfo)
            });
            
            if (response.ok) {
                const result = await response.json();
                if (result.success) {
                    debugLog('访问记录成功', pageInfo.page_url);
                    recordVisitTime(pageInfo.page_url);
                    return true;
                } else {
                    debugLog('访问记录失败', result.message);
                    return false;
                }
            } else {
                debugLog('服务器响应错误', `${response.status} ${response.statusText}`);
                return false;
            }
        } catch (error) {
            debugLog('网络请求失败', error.message);
            return false;
        }
    }
    
    // 主要的访问记录函数
    async function recordPageVisit() {
        try {
            const pageInfo = getPageInfo();
            
            // 跳过管理页面
            if (pageInfo.page_url.startsWith('/admin/')) {
                debugLog('跳过管理页面', pageInfo.page_url);
                return;
            }
            
            // 检查冷却期
            if (isInCooldownPeriod(pageInfo.page_url)) {
                debugLog('在冷却期内，跳过记录', pageInfo.page_url);
                return;
            }
            
            debugLog('开始记录访问', pageInfo.page_url);
            
            // 发送访问数据
            const success = await sendVisitData(pageInfo);
            
            if (success) {
                debugLog('访问统计完成', pageInfo.page_url);
            } else {
                debugLog('访问统计失败', pageInfo.page_url);
            }
            
        } catch (error) {
            debugLog('记录访问时发生错误', error.message);
        }
    }
    
    // 页面可见性变化处理
    function handleVisibilityChange() {
        if (document.visibilityState === 'visible') {
            debugLog('页面变为可见，检查是否需要记录访问');
            // 页面变为可见时可能需要重新记录访问
        }
    }
    
    // 初始化统计系统
    function initAnalytics() {
        debugLog('初始化访客统计系统');
        
        // 监听页面可见性变化
        document.addEventListener('visibilitychange', handleVisibilityChange);
        
        // 页面加载完成后记录访问
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', recordPageVisit);
        } else {
            // DOM已经加载完成
            recordPageVisit();
        }
        
        // 暴露全局方法供其他脚本调用
        window.recordPageVisit = recordPageVisit;
        window.analyticsDebug = function(enable) {
            config.enableDebug = enable;
            debugLog('调试模式', enable ? '已启用' : '已禁用');
        };
    }
    
    // 自动初始化
    initAnalytics();
    
})(); 