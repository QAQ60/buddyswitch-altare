/* Buddy Switch 移动端适配 —— 统一设计系统，由 bs.py 代理注入 */
(function () {
  if (window.__BS_MOBILE_PATCH__) return;
  window.__BS_MOBILE_PATCH__ = true;

  var M = 760;
  var FALLBACK = {
    overview: '概览', accounts: '账号', usage: '用量',
    sessions: '会话', gateway: '网关', settings: '设置'
  };

  var css = document.createElement('style');
  css.id = 'bs-mobile-patch';
  css.textContent = [
    '@media (max-width:' + M + 'px){',
    /* ===== 1. 导航：隐藏主侧栏，底部标签栏 ===== */
    '  aside[aria-label]{display:none!important;}',
    '  body>div>div.flex-1{width:100%!important;max-width:100%!important;}',
    '  main{max-width:100%!important;}',
    '  .bs-tabbar{position:fixed;left:0;right:0;bottom:0;z-index:60;display:flex;',
    '    height:56px;padding-bottom:env(safe-area-inset-bottom,0px);',
    '    background:var(--card,#fff);border-top:1px solid var(--border,#e5e7eb);',
    '    box-shadow:0 -2px 12px rgba(0,0,0,.06);}',
    '  .bs-tabbar a{flex:1;min-width:0;display:flex;align-items:center;justify-content:center;',
    '    position:relative;text-decoration:none;color:var(--muted-foreground,#8b95a8);',
    '    font-size:11.5px;-webkit-tap-highlight-color:transparent;}',
    '  .bs-tabbar a.active{color:var(--primary,#5b9cf8);font-weight:600;}',
    '  .bs-tabbar a.active::after{content:"";position:absolute;bottom:0;left:50%;transform:translateX(-50%);',
    '    width:20px;height:2.5px;border-radius:2px;background:var(--primary,#5b9cf8);}',
    '  main{padding-bottom:96px!important;}',

    /* ===== 2. 顶栏 / 标题区 ===== */
    '  header.h-14{height:52px!important;gap:6px!important;padding-left:8px!important;padding-right:8px!important;}',
    '  header.h-14>span{display:none!important;}',
    '  header.h-14>button:first-child{min-width:0!important;max-width:60vw!important;flex-shrink:1!important;}',
    /* 胶囊内文字完整显示，不省略 */
    '  header.h-14>button:first-child>div{min-width:0!important;}',
    '  header.h-14>button:first-child .truncate{overflow:visible!important;text-overflow:clip!important;white-space:nowrap!important;}',
    '  header.h-14>button.w-\\[250px\\]{width:34px!important;min-width:34px!important;max-width:34px!important;justify-content:center!important;padding:0!important;}',
    '  header.h-14>button.w-\\[250px\\] span,header.h-14>button.w-\\[250px\\] kbd{display:none!important;}',
    '  header.h-14 .flex-1{display:none!important;}',
    '  main header.mb-5{height:auto!important;min-height:0!important;flex-direction:column!important;align-items:stretch!important;gap:0!important;}',
    '  main header.mb-5>div.grow{display:none!important;}',
    '  main header.mb-5>div.min-w-0{width:100%!important;min-width:0!important;flex:0 0 auto!important;}',
    '  main header.mb-5>span{display:none!important;}',
    '  main h1{font-size:22px!important;}',
    '  main nav.gap-0\\.5{margin-top:10px!important;width:100%!important;flex-wrap:nowrap!important;',
    '    overflow-x:auto!important;-webkit-overflow-scrolling:touch!important;gap:4px!important;padding-bottom:2px!important;}',
    '  main nav.gap-0\\.5>button,main nav.gap-0\\.5>a{flex:0 0 auto!important;white-space:nowrap!important;}',

    /* ===== 3. 通用：防竖排 / 换行 ===== */
    '  *{word-break:normal;overflow-wrap:break-word;}',
    '  main div,main section,main p,main span{min-width:0;}',
    '/* 不再全局覆盖 whitespace-nowrap：胶囊/徽章/按钮需要单行 */',
    /* 只让「容器型」inline-flex 可换行，不动胶囊/徽章/图标 */
    '  main .inline-flex.flex-wrap{flex-wrap:wrap!important;}',
    /* 「无客户端」提示条：badge 固定，正文占满剩余 */
    '  main div.flex.items-start.gap-2>span.shrink-0{flex:0 0 auto!important;}',
    '  main div.flex.items-start.gap-2>span.min-w-0{flex:1 1 0%!important;min-width:0!important;}',

    /* ===== 4. 统一卡片风格（全局） ===== */
    '  main > div,main > section{padding-left:12px!important;padding-right:12px!important;}',
    '  .mx-auto.max-w-\\[1240px\\]{max-width:100%!important;padding-left:12px!important;padding-right:12px!important;}',
    '  .rounded-lg,.rounded-xl{border-radius:12px!important;}',
    '  .p-5{padding:14px!important;}',
    '  .p-6{padding:16px!important;}',
    '  .px-7{padding-left:12px!important;padding-right:12px!important;}',
    '  .gap-5{gap:12px!important;}',
    '  .gap-4{gap:10px!important;}',
    '  .space-y-5>*+*{margin-top:14px!important;}',
    '  .space-y-4>*+*{margin-top:12px!important;}',

    /* ===== 5. 所有表格 → 统一卡片列表 ===== */
    '  table{display:block!important;width:100%!important;table-layout:auto!important;}',
    '  table thead{display:none!important;}',
    '  table tbody{display:block!important;}',
    '  table tbody tr{display:block!important;border:1px solid var(--border,#e5e7eb)!important;',
    '    border-radius:12px!important;margin-bottom:10px!important;padding:12px 14px!important;',
    '    background:var(--card,#fff)!important;box-shadow:0 1px 3px rgba(0,0,0,.04)!important;}',
    '  table tbody td{display:flex!important;align-items:flex-start!important;gap:10px!important;',
    '    padding:5px 0!important;border:0!important;width:auto!important;text-align:left!important;',
    '    vertical-align:top!important;font-size:12.5px!important;line-height:1.45!important;}',
    '  table tbody td::before{content:attr(data-label);flex:0 0 82px!important;font-size:11.5px!important;',
    '    color:var(--muted-foreground,#8b95a8)!important;line-height:1.45!important;}',
    '  table tbody td:first-child{display:block!important;font-size:14px!important;font-weight:600!important;',
    '    padding:0 0 8px 0!important;margin-bottom:6px!important;border-bottom:1px solid var(--border,#e5e7eb)!important;}',
    '  table tbody td:first-child::before{display:none!important;}',
    '  table tbody td:last-child{padding-bottom:0!important;}',
    '  .overflow-y-auto,.overflow-x-auto{-webkit-overflow-scrolling:touch;}',

    /* ===== 6. 网格降单列 ===== */
    '  [data-grid-cols]{grid-template-columns:minmax(0,1fr)!important;}',
    /* 只把「数据卡片网格」降为单列，不碰图标/胶囊行 */
    '  main .grid.gap-3,[data-grid-cols]{grid-template-columns:minmax(0,1fr)!important;}',

    /* ===== 7. 辅助栏（其他作用域/能力）统一卡片 ===== */
    '  aside:not([aria-label]){display:block!important;width:100%!important;max-width:100%!important;',
    '    flex:none!important;padding:0!important;margin:16px 0 0!important;}',
    '  aside:not([aria-label])>div{border:1px solid var(--border,#e5e7eb)!important;border-radius:12px!important;',
    '    margin-bottom:12px!important;background:var(--card,#fff)!important;}',
    '  aside:not([aria-label])>div>div:first-child{padding:12px 14px!important;}',
    '  aside:not([aria-label]) button{width:100%!important;text-align:left!important;padding:9px 14px!important;}',

    /* ===== 8. 隐藏桌面客户端专用功能（手机用不到） ===== */
    /* 8a. 「其他作用域」卡片已在 JS 中隐藏 */
    /* 8b. 程序位切换胶囊（WB/IDE/CLI/VSC/JB）—— 需改客户端配置 */
    '  main [class*="program"][class*="slot"]{display:none!important;}',
    '  main div.flex.w-full.flex-wrap.items-center.gap-1>button{display:none!important;}',
    /* 8c. 「从本机导入」「重新检测」按钮 —— 需读客户端目录 */
    '  main button[data-act*="import-local"],main button[data-act*="recheck"]{display:none!important;}',
    /* 8d. 「打开目录」「安装助手」类按钮 */
    '  main button[data-act*="open-dir"],main button[data-act*="install-helper"]{display:none!important;}',

    /* ===== 8e. 弹窗：层级 + 高度 + 底部动作条 =====
       ★ 根因：底部标签栏 z-index:60，而 Tailwind 弹窗只有 z-50 ⇒ 标签栏压在弹窗上，
         它那 56px 正好盖住弹窗底部动作条，按钮「看不见」其实是被遮住了。
         修法：① 弹窗 portal 提到 80；② 弹窗打开时直接隐藏标签栏。 */
    '  [data-slot="dialog-portal"]{z-index:80!important;}',
    '  [data-slot="dialog-overlay"]{z-index:70!important;}',
    '  body.bs-dialog-open .bs-tabbar{display:none!important;}',
    '  body:has([role=dialog]) .bs-tabbar{display:none!important;}',
    '  [role=dialog]{top:2vh!important;max-height:96svh!important;overflow:hidden!important;',
    '    display:flex!important;flex-direction:column!important;z-index:80!important;}',
    '  [data-slot="dialog-header"]{flex:0 0 auto!important;}',
    '  [data-slot="dialog-footer"]{flex:0 0 auto!important;',
    '    padding-bottom:calc(env(safe-area-inset-bottom,0px) + 12px)!important;',
    '    background:var(--popover,var(--card,#fff))!important;}',
    /* 中间正文区：可压缩、可滚动（否则 overflow:hidden 会把内容也砍掉） */
    '  [role=dialog]>:not([data-slot="dialog-header"]):not([data-slot="dialog-footer"]):not([data-slot="dialog-close"]){',
    '    flex:1 1 auto!important;min-height:0!important;overflow-y:auto!important;',
    '    -webkit-overflow-scrolling:touch!important;}',

    /* ===== 9. 杂项 ===== */
    '  div.fixed.inset-x-0.bottom-5{display:none!important;}',
    '  [role=dialog]{max-width:100vw!important;}',
    '  button,a{-webkit-tap-highlight-color:transparent;touch-action:manipulation;}',
    '}',
    '@media (max-width:380px){',
    '  .bs-tabbar a{font-size:10.5px!important;}',
    '  table tbody td::before{flex-basis:70px!important;}',
    '}'
  ].join('\n');

  // CSS 现在由 bs.py 在 <head> 用 <link> 同步加载（消除 FOUC），
  // 这里不再注入 —— 保留上面的数组仅作为 extract_css.js 的生成源。
  // inject();
  // if (document.head) new MutationObserver(inject).observe(document.head, { childList: true });
  // else document.addEventListener('DOMContentLoaded', inject);

  /* ---------- 底部标签栏 ---------- */
  function scopeFromPath() {
    var m = location.pathname.match(/^\/s\/([^/]+)/);
    return m ? m[1] : 'wb-cn';
  }
  function pageFromPath() {
    var m = location.pathname.match(/^\/s\/[^/]+\/([^/?]+)/);
    return m ? m[1] : 'overview';
  }
  function navigate(href) {
    history.pushState({}, '', href);
    window.dispatchEvent(new PopStateEvent('popstate'));
    window.dispatchEvent(new Event('bs-tab-change'));
  }
  function collectLinks() {
    var s = scopeFromPath();
    return ['overview', 'accounts', 'usage', 'sessions', 'gateway', 'settings'].map(function (p) {
      return { href: '/s/' + s + '/' + p, text: FALLBACK[p] };
    });
  }
  function buildTabbar() {
    if (window.innerWidth > M) return;
    var links = collectLinks();
    if (!links.length) return;
    var bar = document.getElementById('bs-tabbar');
    if (bar && bar.getAttribute('data-scope') !== scopeFromPath()) { bar.remove(); bar = null; }
    if (bar) { updateActive(); return; }
    bar = document.createElement('nav');
    bar.id = 'bs-tabbar';
    bar.className = 'bs-tabbar';
    bar.setAttribute('data-scope', scopeFromPath());
    links.forEach(function (item) {
      var a = document.createElement('a');
      a.href = item.href;
      a.textContent = item.text;
      a.setAttribute('data-page', (item.href.match(/\/([^/]+)$/) || [])[1] || '');
      a.addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); navigate(item.href); });
      bar.appendChild(a);
    });
    (document.body || document.documentElement).appendChild(bar);
    updateActive();
  }
  function updateActive() {
    var bar = document.getElementById('bs-tabbar');
    if (!bar) return;
    var cur = pageFromPath();
    Array.from(bar.children).forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('data-page') === cur);
    });
  }
  try {
    if (window.innerWidth <= M && localStorage.getItem('buddy-switch.sidebarCollapsed') === '1'
        && !sessionStorage.getItem('bs_tab_reloaded')) {
      sessionStorage.setItem('bs_tab_reloaded', '1');
      localStorage.removeItem('buddy-switch.sidebarCollapsed');
      location.reload();
    }
  } catch (e) {}
  buildTabbar();
  window.addEventListener('popstate', updateActive);
  window.addEventListener('bs-tab-change', updateActive);
  window.addEventListener('resize', buildTabbar);
  if (document.body) new MutationObserver(function () { buildTabbar(); updateActive(); }).observe(document.body, { childList: true });

  /* ---------- 隐藏桌面专用入口（按文字精确匹配） ---------- */
  var DESKTOP_ONLY = ['客户端', 'CodeBuddy CLI'];
  /* ---------- 手机上隐藏「只有桌面端才有意义」的区块 ---------- */
  /* 判定原则：手机端没有本机 CLI / 本机客户端 / 本机文件系统，
     这些卡片要么永远显示「未接入」，要么是给桌面端改配置用的，留着只是噪音。 */
  var DESKTOP_CARD_TITLES = [
    'CodeBuddy CLI 自动轮换',   // 6 个 CLI 账号轮换参数，手机无 CLI，纯噪音
    '会话监听',                  // 给本机客户端装 hook，改客户端 settings.json
    '客户端检测'                 // 检测本机安装路径，手机永远「未检测到」
  ];
  // 注意：「自动旅行」不隐藏 —— 它能在服务端跑，能赚积分，对手机用户有用。
  // ★ 账号页「CodeBuddy CLI 接入」细条卡片：不能只按文案前缀匹配
  //   （那张卡片文字长、子元素多，t.length<260 && children<8 的条件匹配不上）。
  //   可靠做法：按内部按钮文字（接入 CLI / 更新授权 / 升级 helper）找 closest 卡片整块隐藏，
  //   再按文案叶子节点兜底。见 hideDesktopEntries()。

  function hideDesktopCards() {
    if (window.innerWidth > M) return;
    var main = document.querySelector('main');
    if (!main) return;
    // 按卡片标题精确匹配（标题是卡片内的 h2/h3 叶子文字）
    DESKTOP_CARD_TITLES.forEach(function (title) {
      main.querySelectorAll('h2, h3, div, span').forEach(function (e) {
        if (e.children.length !== 0) return;
        if ((e.textContent || '').trim() !== title) return;
        // 向上找最近的真实卡片容器（带 bg-card 的那层）
        var cur = e, depth = 0;
        while (cur && cur !== main && depth < 9) {
          if ((cur.className || '').toString().indexOf('bg-card') >= 0) {
            cur.style.display = 'none';
            return;
          }
          cur = cur.parentElement; depth++;
        }
        // 兜底：找不到 bg-card 就隐藏标题的祖父块
        if (e.parentElement && e.parentElement.parentElement) {
          e.parentElement.parentElement.style.display = 'none';
        }
      });
    });
  }

  function hideDesktopEntries() {
    if (window.innerWidth > M) return;
    // 设置页子导航
    document.querySelectorAll('main nav button, main nav a').forEach(function (b) {
      var t = (b.textContent || '').trim();
      if (DESKTOP_ONLY.indexOf(t) >= 0) b.style.display = 'none';
    });
    // 底部标签栏里的「会话」（需客户端会话文件）
    var bar = document.getElementById('bs-tabbar');
    if (bar) {
      Array.from(bar.children).forEach(function (a) {
        if ((a.textContent || '').trim() === '会话') a.style.display = 'none';
      });
    }
    // 「CodeBuddy CLI 接入」细条卡片（需本机装 CLI）—— 按内部按钮/文字定位整块隐藏
    document.querySelectorAll('main button').forEach(function (btn) {
      var bt = (btn.textContent || '').trim();
      if (bt.indexOf('接入 CLI') >= 0 || bt.indexOf('更新授权') >= 0 ||
          bt.indexOf('升级 helper') >= 0 || bt.indexOf('安装助手') >= 0) {
        var card = btn.closest('div.bg-card-2, div[class*="rounded-[9px]"], div[class*="rounded"]');
        if (card) card.style.display = 'none';
      }
    });
    // 兜底：直接按文案找包含「CodeBuddy CLI 接入 ·」的叶子节点，隐藏其卡片父级
    document.querySelectorAll('main span, main div').forEach(function (e) {
      if (e.children.length !== 0) return;
      var t = (e.textContent || '').trim();
      if (t.indexOf('CodeBuddy CLI 接入') >= 0) {
        var card = e.closest('div.bg-card-2, div[class*="rounded"]');
        if (card) card.style.display = 'none';
      }
    });
  }
  hideDesktopCards();
  hideDesktopEntries();
  // ★ 不用 setTimeout 防抖：用 requestAnimationFrame 在「绘制前」执行隐藏。
  //   rAF 回调发生在浏览器 painting 之前 → 用户根本看不到桌面卡片那一帧，零闪现。
  //   scheduled 标记把同一帧内的多次 DOM 变动合并成一次，避免反复全遍历造成卡顿
  //   （这才是之前卡死的真因：内联观察器对每个节点做 querySelectorAll 全遍历，不是 rAF）。
  var hideScheduled = false;
  function scheduleHide() {
    if (hideScheduled) return;
    hideScheduled = true;
    requestAnimationFrame(function () {
      hideScheduled = false;
      updateActive();          // 高亮跟随页面（React 切页可能不改 URL）
      hideDesktopCards();      // 新 DOM 重新隐藏桌面卡片（CLI 接入等）
      hideDesktopEntries();
    });
  }
  if (document.body) new MutationObserver(scheduleHide).observe(document.body, { childList: true, subtree: true });

  /* ---------- 弹窗底部按钮兜底：不可见就强制重排 ---------- */
  function fixDialogFooter() {
    if (window.innerWidth > M) return;
    var dlgs = document.querySelectorAll('[role=dialog]');
    // 有弹窗时隐藏底部标签栏（z-index 之外的第二重保险）
    if (document.body) document.body.classList.toggle('bs-dialog-open', dlgs.length > 0);
    dlgs.forEach(function (dlg) {
      var footer = dlg.querySelector('[data-slot="dialog-footer"]');
      var box = dlg.getBoundingClientRect();
      var vh = window.innerHeight;
      // 弹窗本身超出屏幕，或 footer 被挤到可视区外（含被标签栏遮挡）
      var bad = box.bottom > vh + 2 || box.top < -2 ||
                (footer && footer.getBoundingClientRect().bottom > vh + 2);
      if (bad) {
        dlg.dataset.bsFixed = '1';
        dlg.style.setProperty('top', '2vh', 'important');
        dlg.style.setProperty('max-height', '96svh', 'important');
      }
      // 结构修复：无论第一次是否判定为 bad，都保证「头/尾固定 + 中间可滚」
      if (dlg.dataset.bsFixed === '1') {
        dlg.style.setProperty('z-index', '80', 'important');
        dlg.style.setProperty('display', 'flex', 'important');
        dlg.style.setProperty('flex-direction', 'column', 'important');
        dlg.style.setProperty('overflow', 'hidden', 'important');
        Array.from(dlg.children).forEach(function (c) {
          var slot = c.getAttribute('data-slot') || '';
          if (slot === 'dialog-footer') {
            c.style.setProperty('flex', '0 0 auto', 'important');
            c.style.setProperty('padding-bottom', 'calc(env(safe-area-inset-bottom,0px) + 12px)', 'important');
            c.style.setProperty('background', 'var(--popover,var(--card,#fff))', 'important');
          } else if (slot === 'dialog-header') {
            c.style.setProperty('flex', '0 0 auto', 'important');
          } else if (slot === 'dialog-close') {
            /* X 按钮是绝对定位，不参与 flex 布局 */
          } else {
            c.style.setProperty('flex', '1 1 auto', 'important');
            c.style.setProperty('min-height', '0', 'important');
            c.style.setProperty('overflow-y', 'auto', 'important');
          }
        });
      }
    });
  }
  fixDialogFooter();
  var t5 = null;
  if (document.body) new MutationObserver(function () { clearTimeout(t5); t5 = setTimeout(fixDialogFooter, 250); }).observe(document.body, { childList: true, subtree: true });

  /* ---------- 辅助栏移到主内容末尾 ---------- */
  function moveAuxAside() {
    var aux = document.querySelector('aside:not([aria-label])');
    var main = document.querySelector('main');
    if (!aux || !main) return;
    if (window.innerWidth > M) {
      // 宽屏：还原被隐藏的卡片
      Array.from(aux.children).forEach(function (card) { card.style.display = ''; });
      return;
    }
    // 手机上隐藏「其他作用域」卡片（第一张），只保留「能力」
    // 「其他作用域」隐藏，「能力」保持原位（不再搬进 main，避免打乱页面布局）
    Array.from(aux.children).forEach(function (card) {
      var t = (card.textContent || '').trim();
      if (t.indexOf('其他作用域') >= 0) card.style.display = 'none';
    });
  }
  moveAuxAside();
  var t3 = null;
  if (document.body) new MutationObserver(function () { clearTimeout(t3); t3 = setTimeout(moveAuxAside, 300); }).observe(document.body, { childList: true, subtree: true });

  /* ---------- 签到推送设置面板（注入到「签到与积分」分区） ---------- */
  var NOTIFY_KEYS = [
    { k: 'BARK_URL', label: 'Bark 推送地址',
      hint: 'iPhone 装 Bark App，复制形如 https://api.day.app/你的KEY 的地址' },
    { k: 'SERVERCHAN_KEY', label: 'Server酱 Key',
      hint: '关注「Server酱」公众号获取，形如 SCTxxxxxx' },
    { k: 'NTFY_TOPIC', label: 'ntfy 主题', hint: '装 ntfy App 订阅同一主题即可收到' },
    { k: 'WEBHOOK_URL', label: '自定义 Webhook', hint: 'POST JSON：{title, text, source}' }
  ];

  function notifyPanel() {
    var existing = document.getElementById('bs-notify-card');
    // 只在设置页的「签到与积分」分区显示；离开时移除手动插入的节点，
    // 否则 React 重渲染不会清理它，会残留到「用量」「概览」等所有页面。
    var isCheckin = /\/settings/.test(location.pathname) &&
                    /section=checkin/.test(location.search);
    if (window.innerWidth > M || !isCheckin) {
      if (existing) existing.remove();
      return;
    }
    if (existing) {
      // 若旧版本把它插在「自动签到」section 内（父容器不是 space-y-4 列表），
      // 先移除，让下面的逻辑重新插到末尾。
      var par = existing.parentElement;
      var inCheckinSection = par && /(^|\s)min-w-0(\s|$)/.test((par.className || '').toString()) &&
                             !/(^|\s)space-y-4(\s|$)/.test((par.className || '').toString());
      if (inCheckinSection) { existing.remove(); }
      else return;
    }
    var main = document.querySelector('main');
    if (!main) return;

    var card = document.createElement('div');
    card.id = 'bs-notify-card';
    // 面板在 main 中间，main 的 padding-bottom 帮不到它 → 自己留底部空间，
    // 否则最后一行按钮会被固定的 56px 标签栏盖住（和弹窗同一类遮挡）
    card.style.cssText = 'margin:14px 0;padding:14px;margin-bottom:80px;border-radius:12px;' +
      'background:var(--card,#fff);border:1px solid var(--border,#e5e7eb);';
    var html = '<div style="font-size:13.5px;font-weight:600;margin-bottom:4px;">签到推送</div>' +
      '<div style="font-size:12px;color:var(--muted-foreground,#8b95a8);line-height:1.6;margin-bottom:10px;">' +
      '签到成功后推送到手机。填任意一项即启用，留空即关闭。改完自动生效。</div>';
    NOTIFY_KEYS.forEach(function (item) {
      html += '<label style="display:block;margin-bottom:9px;">' +
        '<span style="font-size:12.5px;display:block;margin-bottom:3px;">' + item.label + '</span>' +
        '<input data-nk="' + item.k + '" type="text" inputmode="url" autocomplete="off" ' +
        'placeholder="' + item.hint + '" ' +
        'style="width:100%;box-sizing:border-box;padding:9px 10px;border-radius:8px;' +
        'border:1px solid var(--border,#e5e7eb);background:var(--background,#fff);' +
        'color:inherit;font-size:13px;">' +
        '<span style="font-size:11px;color:var(--muted-foreground,#8b95a8);">' + item.hint + '</span>' +
        '</label>';
    });
    html += '<div style="display:flex;gap:8px;margin-top:10px;">' +
      '<button id="bs-notify-save" style="flex:1;padding:11px;border-radius:9px;border:0;' +
      'background:var(--primary,#5b9cf8);color:#fff;font-size:14px;font-weight:600;">保存</button>' +
      '<button id="bs-notify-test" style="flex:1;padding:11px;border-radius:9px;' +
      'border:1px solid var(--border,#e5e7eb);background:transparent;color:inherit;font-size:14px;">测试推送</button>' +
      '</div>' +
      '<div id="bs-notify-msg" style="font-size:12px;margin-top:8px;min-height:16px;"></div>';
    card.innerHTML = html;
    // ★ 放到签到分区所有卡片的最后（自动旅行、CLI 轮换之后），
    //   不再插在「自动签到」下面把它后面的卡片挤到页面最底部。
    //   容器是包裹所有卡片的 DIV.space-y-4。
    var anchor = null;
    main.querySelectorAll('h2,h3').forEach(function (h) {
      if ((h.textContent || '').trim() === '自动签到' && !anchor) {
        anchor = h.closest('div[class*="bg-card"]') || h.parentElement.parentElement;
      }
    });
    var container = null;
    if (anchor) {
      // 向上找到带 space-y-4 的卡片列表容器
      var node = anchor;
      while (node && node !== main) {
        if (/(^|\s)space-y-4(\s|$)/.test((node.className || '').toString())) { container = node; break; }
        node = node.parentElement;
      }
    }
    if (container) {
      container.appendChild(card);
    } else if (anchor && anchor.parentElement) {
      anchor.parentElement.appendChild(card);
    } else {
      main.appendChild(card);
    }

    // 回填已有配置
    fetch('/__notify', { credentials: 'same-origin' })
      .then(function (r) { return r.json(); })
      .then(function (cfg) {
        NOTIFY_KEYS.forEach(function (item) {
          var el = card.querySelector('[data-nk="' + item.k + '"]');
          if (el && cfg[item.k]) el.value = cfg[item.k];
        });
      }).catch(function () {});

    function collect() {
      var o = {};
      NOTIFY_KEYS.forEach(function (item) {
        var el = card.querySelector('[data-nk="' + item.k + '"]');
        o[item.k] = el ? el.value.trim() : '';
      });
      return o;
    }
    function msg(t, ok) {
      var el = document.getElementById('bs-notify-msg');
      if (el) { el.textContent = t; el.style.color = ok ? '#22c55e' : '#f87171'; }
    }
    card.querySelector('#bs-notify-save').addEventListener('click', function () {
      msg('保存中…', true);
      fetch('/__notify', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(collect())
      }).then(function (r) { return r.json(); }).then(function (d) {
        msg(d.ok ? '已保存，下一轮签到生效' : '保存失败', !!d.ok);
      }).catch(function () { msg('保存失败', false); });
    });
    card.querySelector('#bs-notify-test').addEventListener('click', function () {
      msg('发送中…', true);
      fetch('/__notify-test', { credentials: 'same-origin' })
        .then(function (r) { return r.json(); }).then(function (d) {
          if (d.ok) msg('已发送 ' + d.sent + ' 个渠道，看手机通知', true);
          else msg(d.error === 'not configured' ? '请先填写并保存配置' : '发送失败', false);
        }).catch(function () { msg('发送失败', false); });
    });
  }

  notifyPanel();
  // ★ 路由一变立即同步移除卡片（不等防抖），否则切 tab 后残留 1~2 秒
  function onRouteChange() {
    var existing = document.getElementById('bs-notify-card');
    var isCheckin = /\/settings/.test(location.pathname) && /section=checkin/.test(location.search);
    if (existing && !isCheckin) existing.remove();   // 离开：同步移除
    updateActive();                                  // ★ 高亮立即跟随新 URL
    hideDesktopCards(); hideDesktopEntries();        // ★ 立即隐藏桌面卡片
    setTimeout(function(){ notifyPanel(); updateActive(); hideDesktopCards(); }, 80); // 进入：等 React 渲染
  }
  var t6 = null;
  if (document.body) new MutationObserver(function () {
    var existing = document.getElementById('bs-notify-card');
    if (existing && !/\/settings/.test(location.pathname)) existing.remove();
    clearTimeout(t6); t6 = setTimeout(notifyPanel, 500);
  }).observe(document.body, { childList: true, subtree: true });
  window.addEventListener('popstate', onRouteChange);
  // 原生 pushState/replaceState 不派发事件，包一层确保路由变化立即触发
  var _push = history.pushState, _replace = history.replaceState;
  history.pushState = function () { _push.apply(history, arguments); onRouteChange(); };
  history.replaceState = function () { _replace.apply(history, arguments); onRouteChange(); };
  // ★ React Router 可能持有 hook 前的 pushState 引用（页面内「去账号管理」这类跳转），
  //   用 document 点击捕获兜底：点击后延迟重跑适配（等 React 渲染完新页面）。
  //   注意：绝不用 setInterval —— 之前它叠加 MutationObserver 把浏览器卡死了。
  document.addEventListener('click', function () {
    setTimeout(function () { updateActive(); hideDesktopCards(); hideDesktopEntries(); }, 350);
  }, true);
  window.addEventListener('resize', function () {
    notifyPanel();
    var c = document.getElementById('bs-notify-card');
    if (c && window.innerWidth > M) c.style.display = 'none';
  });

  /* ---------- 所有表格加 data-label（卡片化依赖） ---------- */
  function labelTables() {
    if (window.innerWidth > M) return;
    document.querySelectorAll('table').forEach(function (t) {
      var ths = Array.from(t.querySelectorAll('th')).map(function (x) { return (x.textContent || '').trim(); });
      if (!ths.length) {
        // 无表头：用第一行的单元格数，标成空
        return;
      }
      Array.from(t.querySelectorAll('tbody tr')).forEach(function (tr) {
        Array.from(tr.querySelectorAll('td')).forEach(function (td, i) {
          if (!td.hasAttribute('data-label') && ths[i]) td.setAttribute('data-label', ths[i]);
        });
      });
    });
  }
  labelTables();
  var t2 = null;
  if (document.body) new MutationObserver(function () { clearTimeout(t2); t2 = setTimeout(labelTables, 250); }).observe(document.body, { childList: true, subtree: true });

  /* ---------- 网关地址改成公网 ---------- */
  /* 网关接入地址改写：软件按 bind_addr 显示 127.0.0.1 本机地址，
     但云端部署后这些地址指向用户手机自己，不可用。改成公网反代地址。
     · WB   127.0.0.1:57891/v1        → https://bs.baozi6.cc.cd/v1
     · Trae 127.0.0.1:57894/v1        → https://bs.baozi6.cc.cd/trae/v1
     · Qoder 127.0.0.1:57895/v1       → https://bs.baozi6.cc.cd/qoder/v1  */
  var GW_RULES = [
    [/http:\/\/127\.0\.0\.1:57894\/v1/g, 'https://bs.baozi6.cc.cd/trae/v1'],
    [/http:\/\/127\.0\.0\.1:57895\/v1/g, 'https://bs.baozi6.cc.cd/qoder/v1'],
    [/http:\/\/127\.0\.0\.1:57891\/v1/g, 'https://bs.baozi6.cc.cd/v1'],
    [/http:\/\/127\.0\.0\.1:57894/g, 'https://bs.baozi6.cc.cd/trae'],
    [/http:\/\/127\.0\.0\.1:57895/g, 'https://bs.baozi6.cc.cd/qoder'],
    [/http:\/\/127\.0\.0\.1:57891/g, 'https://bs.baozi6.cc.cd']
  ];
  function gwRewriteStr(s) {
    if (!s || s.indexOf('127.0.0.1:5789') < 0) return s;
    for (var i = 0; i < GW_RULES.length; i++) s = s.replace(GW_RULES[i][0], GW_RULES[i][1]);
    return s;
  }
  function rewrite() {
    if (!document.body) return;
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    var n;
    while ((n = w.nextNode())) {
      if (n.nodeValue && n.nodeValue.indexOf('127.0.0.1:5789') >= 0) n.nodeValue = gwRewriteStr(n.nodeValue);
    }
    document.querySelectorAll('code,pre,kbd').forEach(function (e) {
      if (e.textContent.indexOf('127.0.0.1:5789') >= 0) e.textContent = gwRewriteStr(e.textContent);
    });
    if (!window.__bsCopyPatched) {
      window.__bsCopyPatched = true;
      document.addEventListener('copy', function (ev) {
        try {
          var txt = (window.getSelection() || '').toString();
          var fixed = gwRewriteStr(txt);
          if (fixed !== txt) { ev.clipboardData.setData('text/plain', fixed); ev.preventDefault(); }
        } catch (e) {}
      }, true);
    }
  }
  rewrite();
  // hook 复制 API：软件里的「复制」按钮走 navigator.clipboard.writeText。
  // ★ Safari 里 clipboard.writeText 是 getter 属性，直接赋值会静默失败，
  //   必须用 Object.defineProperty 覆盖才能生效（实测直接赋值无效，复制出来仍是 127.0.0.1）。
  if (!window.__bsClipboardPatched && navigator.clipboard && navigator.clipboard.writeText) {
    window.__bsClipboardPatched = true;
    var _origWrite = navigator.clipboard.writeText.bind(navigator.clipboard);
    var _patched = function (txt) {
      return _origWrite(gwRewriteStr(String(txt)));
    };
    try {
      Object.defineProperty(navigator.clipboard, 'writeText', {
        configurable: true, writable: true, value: _patched
      });
    } catch (e) {
      try { navigator.clipboard.writeText = _patched; } catch (e2) {}
    }
  }
  var t1 = null;
  if (document.body) new MutationObserver(function () { clearTimeout(t1); t1 = setTimeout(rewrite, 250); }).observe(document.body, { childList: true, subtree: true, characterData: true });

  /* ---------- 账号卡片上显示备注 ----------
     上游卡片组件不渲染 remark（只在详情抽屉/表格列里有）。
     这里按当前作用域拉账号列表，建 uid→remark 映射，插到卡片 UID 行后面。
     ★ 安全：只在数据"加载完成后"paint 一次；paint 插入的标签带 data-bs-remark 属性，
       MutationObserver 回调里先看有没有这个属性，有就不再触发加载，杜绝自激循环。 */
  var remarkMap = null;       // {uid: remark}
  var remarkScope = null;
  var remarkLoading = false;

  var AGG_ROUTES = /\/accounts|\/aggregate/;
  function currentScope() {
    var m = location.pathname.match(/^\/s\/([^/]+)/);
    return m ? m[1] : 'wb-cn';
  }
  function isAggregate() { return /\/aggregate/.test(location.pathname); }
  function remarkEndpoint(scope) {
    if (/^qoder/.test(scope)) return '/api/qoder/accounts?scope=' + scope;
    if (/^trae/.test(scope)) return '/api/trae/accounts?scope=' + scope;
    return '/api/accounts?scope=' + scope;
  }
  function paintRemarks() {
    if (window.innerWidth > M || !remarkMap) return;
    if (!AGG_ROUTES.test(location.pathname)) return;
    var ps = document.querySelectorAll('main p');
    for (var i = 0; i < ps.length; i++) {
      var p = ps[i];
      var txt = (p.getAttribute('title') || p.textContent || '').trim();
      var mm = txt.match(/UID\s*·\s*([0-9a-fA-F-]{8,})/);
      if (!mm) continue;
      var rk = remarkMap[mm[1]];
      if (!rk) continue;
      var uidStr = mm[1];
      var host = p.parentElement;             // div.min-w-0.flex-1
      if (!host) continue;
      // 只改文字节点：第一行 h3 = 备注名，第二行 p = "备注名 · UID · xxxx"
      // ★★ 绝不碰头像/图标/序号节点 —— 之前这里自作主张改 header.firstElementChild，
      //    结果把卡片左上角的序号方块整个替换成备注首字，是严重渲染 bug。
      var h3 = host.querySelector('h3');
      if (h3 && (h3.textContent || '').trim() !== rk) {
        h3.textContent = rk;
        h3.setAttribute('title', rk);
      }
      var identity = rk + ' · UID · ' + uidStr;
      // 幂等：内容相同就不写，避免 subtree observer 自激循环
      if ((p.textContent || '').trim() !== identity) {
        p.textContent = identity;
        p.setAttribute('title', identity);
      }
      p.setAttribute('data-bs-remark-done', '1');
    }
  }
  function fetchRemarkMap(scope) {
    return fetch(remarkEndpoint(scope), { credentials: 'same-origin' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var m = {};
        var arr = (d && (d.accounts || d.data)) || (Array.isArray(d) ? d : []);
        if (!Array.isArray(arr)) arr = [];
        arr.forEach(function (a) {
          var uid = a.uid || a.id || a.UserID;
          var rk = (a.remark || '').trim();
          if (uid && rk) m[String(uid)] = rk;
        });
        return m;
      }).catch(function () { return {}; });
  }
  function loadRemarks(scope) {
    if (remarkLoading) return;
    var cacheKey = isAggregate() ? '@aggregate' : scope;
    if (remarkMap && remarkScope === cacheKey) { paintRemarks(); return; }
    remarkLoading = true;
    if (isAggregate()) {
      // 聚合页：并拉三平台，合并 uid→remark（含 trae 的 UserID 数字 uid）
      Promise.all([
        fetchRemarkMap('wb-cn'),
        fetchRemarkMap('trae-cn'),
        fetchRemarkMap('qoder-cn'),
      ]).then(function (maps) {
        var merged = {};
        maps.forEach(function (m) { for (var k in m) merged[k] = m[k]; });
        remarkMap = merged;
        remarkScope = '@aggregate';
        remarkLoading = false;
        requestAnimationFrame(paintRemarks);
      }).catch(function () { remarkLoading = false; });
    } else {
      fetchRemarkMap(scope).then(function (m) {
        remarkMap = m;
        remarkScope = scope;
        remarkLoading = false;
        requestAnimationFrame(paintRemarks);
      }).catch(function () { remarkLoading = false; });
    }
  }
  // ★ 关键：账号卡片是 React 异步渲染的，经常晚于 remarkMap 加载完成。
  //   observer 里必须「无条件」重画（用 rAF + flag 合并，避免卡顿），
  //   否则首次渲染时卡片还没出现 → paint 扑空 → 之后 loadRemarks 命中缓存直接 return，
  //   备注就永远不显示，直到用户点开菜单触发 DOM 变化才补上。
  var remarkPaintScheduled = false;
  function scheduleRemarkPaint() {
    if (remarkPaintScheduled) return;
    remarkPaintScheduled = true;
    requestAnimationFrame(function () {
      remarkPaintScheduled = false;
      loadRemarks(currentScope());   // 首次会拉数据，拉完自己会 paint；已加载则内部 paint
      paintRemarks();                // 再无条件画一次，覆盖「数据先到、DOM 后到」的情况
    });
  }
  // ★★ 必须 subtree:true —— 账号卡片是 React 渲染在 main 内部的，
  //   只监听 body 直接子节点（childList 不带 subtree）根本检测不到卡片出现。
  //   之所以之前「点菜单才生效」：点菜单时弹窗插到 body 直接子节点才触发 observer。
  //   用 rAF + flag 合并同一帧的多次触发，不会卡（之前卡死是内联观察器全遍历，不是 observer 本身）。
  if (document.body) new MutationObserver(function () {
    if (AGG_ROUTES.test(location.pathname) && window.innerWidth <= M) {
      scheduleRemarkPaint();
    }
  }).observe(document.body, { childList: true, subtree: true });
  window.addEventListener('popstate', scheduleRemarkPaint);
  scheduleRemarkPaint();

  /* ---------- Qoder 单平台页：给卡片补「今日已签到/未签到」标签 ----------
     前端 qoder-account-card 组件没有渲染签到状态（聚合页才有），这里补一个同款 badge。
     数据来自 /api/qoder/checkin/status-map?scope=&accountIds= （以 uid 为 key）。
     只加标签，绝不碰头像/图标/其他节点；带 data 标记 + 幂等，防 observer 自激。 */
  var qCheckinState = null;      // {uid: {todayCheckedIn, status}}
  var qCheckinScope = null;
  var qCheckinLoading = false;
  var qBadgeScheduled = false;
  function qIsQoderPage() {
    return /^\/s\/qoder-(cn|global)\/accounts/.test(location.pathname);
  }
  function qScope() {
    var m = location.pathname.match(/^\/s\/(qoder-[a-z]+)/);
    return m ? m[1] : 'qoder-cn';
  }
  function paintQCheckinBadges() {
    if (window.innerWidth > M || !qIsQoderPage() || !qCheckinState) return;
    var ps = document.querySelectorAll('main p');
    for (var i = 0; i < ps.length; i++) {
      var p = ps[i];
      var mm = (p.getAttribute('title') || p.textContent || '').match(/UID\s*·\s*([0-9a-fA-F-]{8,})/);
      if (!mm) continue;
      var st = qCheckinState[mm[1]];
      if (!st) continue;
      // 找卡片根（含 badge 行）
      var host = p.parentElement;          // div.min-w-0.flex-1
      var card = host;
      for (var j = 0; j < 6 && card && card.parentElement; j++) {
        if (card.querySelector('[data-slot="badge"]')) break;
        card = card.parentElement;
      }
      if (!card) continue;
      var wrap = card.querySelector('div.flex.flex-wrap');
      if (!wrap) continue;
      // 已存在则跳过（幂等）
      if (wrap.querySelector('[data-bs-checkin-badge]')) continue;
      var checked = !!st.todayCheckedIn;
      var label = checked ? '今日已签到' : '今日未签到';
      var badge = document.createElement('span');
      badge.setAttribute('data-slot', 'badge');
      badge.setAttribute('data-bs-checkin-badge', '1');
      var bg = checked ? 'bg-success/16 text-success border-0' : 'bg-muted/60 text-muted-foreground border-0';
      badge.className = 'inline-flex h-5 max-w-full items-center justify-center gap-1 rounded-[6px] text-[10.5px] w-fit whitespace-nowrap shrink-0 overflow-hidden border-transparent px-[7px] font-medium ' + bg;
      var inner = document.createElement('span');
      inner.className = 'min-w-0 truncate';
      inner.setAttribute('title', label);
      inner.textContent = label;
      badge.appendChild(inner);
      wrap.appendChild(badge);
    }
  }
  function loadQCheckin() {
    var scope = qScope();
    // 先从当前卡片收集 uid
    var uids = [];
    document.querySelectorAll('main p').forEach(function (p) {
      var mm = (p.getAttribute('title') || p.textContent || '').match(/UID\s*·\s*([0-9a-fA-F-]{8,})/);
      if (mm) uids.push(mm[1]);
    });
    if (!uids.length) return;
    // 已有数据覆盖所有 uid → 不用重拉
    if (qCheckinState && qCheckinScope === scope && uids.every(function (u) { return u in qCheckinState; })) {
      paintQCheckinBadges();
      return;
    }
    if (qCheckinLoading) return;
    qCheckinLoading = true;
    fetch('/api/qoder/checkin/status-map?scope=' + encodeURIComponent(scope) + '&accountIds=' + encodeURIComponent(uids.join(',')), { credentials: 'same-origin' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        qCheckinState = Object.assign({}, qCheckinState || {}, (d && typeof d === 'object') ? d : {});
        qCheckinScope = scope;
        qCheckinLoading = false;
        paintQCheckinBadges();
      }).catch(function () {
        qCheckinLoading = false;
      });
  }
  function scheduleQBadge() {
    if (qBadgeScheduled) return;
    qBadgeScheduled = true;
    requestAnimationFrame(function () {
      qBadgeScheduled = false;
      if (!qIsQoderPage()) return;
      loadQCheckin();
      paintQCheckinBadges();
    });
  }
  if (document.body) new MutationObserver(function () {
    if (qIsQoderPage() && window.innerWidth <= M) scheduleQBadge();
  }).observe(document.body, { childList: true, subtree: true });
  window.addEventListener('popstate', scheduleQBadge);
  scheduleQBadge();
  // ★ 兜底：React 可能在本脚本之后才渲染卡片，observer 未必捕获到；
  //   用两次延迟主动拉（非轮询，不会卡死），覆盖「脚本执行时卡片已就绪但无后续 DOM 变化」的情况。
  setTimeout(function () { if (qIsQoderPage()) { loadQCheckin(); paintQCheckinBadges(); } }, 600);
  setTimeout(function () { if (qIsQoderPage()) { loadQCheckin(); paintQCheckinBadges(); } }, 1800);

  /* ---------- Trae 免客户端加号：塞进「+ 添加账号」抽屉的 OAuth 登录卡片 ---------- */
  function traeAddIntoDrawer() {
    // 清掉旧版插在页面上的独立卡片（升级兼容）
    var oldCard = document.getElementById('bs-trae-add');
    if (oldCard) oldCard.remove();
    if (window.innerWidth > M) return;
    if (!/\/s\/trae-(cn|global)\/accounts/.test(location.pathname)) return;
    var oauthBtn = null;
    document.querySelectorAll('[role=dialog] button').forEach(function (b) {
      if (!oauthBtn && (b.textContent || '').trim().indexOf('OAuth 登录') >= 0) oauthBtn = b;
    });
    if (!oauthBtn || oauthBtn.getAttribute('data-bs-trae-hooked') === '1') return;
    oauthBtn.setAttribute('data-bs-trae-hooked', '1');
    oauthBtn.addEventListener('click', function (e) {
      e.preventDefault(); e.stopPropagation();
      // 先关掉底层 React 抽屉，避免两个弹层叠加导致「关不掉」
      var dlg = document.querySelector('[role=dialog]');
      if (dlg) {
        var closeBtn = dlg.querySelector('[data-slot="dialog-close"]');
        if (closeBtn) { try { closeBtn.click(); } catch (err) {} }
      }
      // 等抽屉卸载后再弹我们的面板
      setTimeout(showTraePanel, 150);
    }, true);
  }
  function showTraePanel() {
    var overlay = document.createElement('div');
    overlay.id = 'bs-trae-panel';
    overlay.style.cssText = 'position:fixed;inset:0;z-index:120;background:rgba(0,0,0,.6);' +
      'display:flex;align-items:center;justify-content:center;padding:16px;';
    overlay.innerHTML =
      '<div style="width:100%;max-width:420px;max-height:90dvh;overflow-y:auto;' +
      'background:var(--card,#141821);color:var(--fg,#e8ecf4);border-radius:14px;padding:18px;border:1px solid var(--line,#222938);">' +
      '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">' +
      '<b style="font-size:15px;">免客户端加号</b>' +
      '<button id="bs-trae-close" style="background:none;border:0;color:inherit;font-size:20px;line-height:1;">×</button></div>' +
      '<div style="font-size:12px;color:var(--muted-foreground,#8b95a8);line-height:1.6;margin-bottom:12px;">' +
      '不用装 Trae 客户端。点生成链接 → 手机登录 → 把跳转后"无法连接"页面的地址栏 URL 粘回来 → 自动加号。</div>' +
      '<button id="bs-trae-start" style="width:100%;padding:11px;border-radius:9px;border:0;background:var(--primary,#5b9cf8);' +
      'color:#fff;font-size:14px;font-weight:600;margin-bottom:8px;">① 生成授权链接</button>' +
      '<div id="bs-trae-url" style="font-size:11px;word-break:break-all;color:var(--primary,#5b9cf8);line-height:1.5;margin-bottom:10px;"></div>' +
      '<textarea id="bs-trae-cb" rows="3" placeholder="② 把登录跳转后的完整 URL 粘贴到这里（http://127.0.0.1:17388/authorize?...）" ' +
      'style="width:100%;box-sizing:border-box;padding:9px 10px;border-radius:8px;border:1px solid var(--border,#222938);' +
      'background:var(--background,#0b0d12);color:inherit;font-size:12px;resize:vertical;"></textarea>' +
      '<button id="bs-trae-finish" style="width:100%;padding:11px;margin-top:8px;border-radius:9px;' +
      'border:1px solid var(--primary,#5b9cf8);background:transparent;color:var(--primary,#5b9cf8);font-size:14px;font-weight:600;">③ 加号</button>' +
      '<div id="bs-trae-msg" style="font-size:12px;margin-top:8px;min-height:16px;line-height:1.5;"></div>' +
      '</div>';
    (document.body || document.documentElement).appendChild(overlay);
    function msg(t, ok) {
      var el = overlay.querySelector('#bs-trae-msg');
      if (el) { el.textContent = t; el.style.color = ok === true ? '#22c55e' : (ok === false ? '#f87171' : 'inherit'); }
    }
    overlay.querySelector('#bs-trae-close').addEventListener('click', function () { overlay.remove(); });
    overlay.addEventListener('click', function (e) { if (e.target === overlay) overlay.remove(); });
    overlay.querySelector('#bs-trae-start').addEventListener('click', function () {
      msg('生成中…', null);
      fetch('/__trae/start?name=trae-cn', { credentials: 'same-origin' })
        .then(function (r) { return r.json(); }).then(function (d) {
          if (d.ok) {
            overlay.querySelector('#bs-trae-url').innerHTML =
              '<a href="' + d.url + '" target="_blank" rel="noopener" style="text-decoration:underline;">点这里打开授权登录 →</a>';
            window.open(d.url, '_blank', 'noopener');
            msg('已打开授权页，登录后把跳转URL粘到下面', true);
          } else msg('生成失败：' + d.error, false);
        }).catch(function () { msg('生成失败', false); });
    });
    overlay.querySelector('#bs-trae-finish').addEventListener('click', function () {
      var cb = (overlay.querySelector('#bs-trae-cb') || {}).value || '';
      if (!cb.trim()) { msg('请先粘贴回调 URL', false); return; }
      msg('正在加号（换 token 中，几秒）…', null);
      fetch('/__trae/finish', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ callback: cb.trim() })
      }).then(function (r) { return r.json(); }).then(function (d) {
        if (d.ok) { msg('✅ 已加号：' + d.name + '，刷新页面可见', true);
                    overlay.querySelector('#bs-trae-cb').value = ''; }
        else msg('失败：' + d.error, false);
      }).catch(function () { msg('失败（网络错误）', false); });
    });
  }
  traeAddIntoDrawer();
  var t7 = null;
  if (document.body) new MutationObserver(function () {
    clearTimeout(t7); t7 = setTimeout(traeAddIntoDrawer, 350);
  }).observe(document.body, { childList: true, subtree: true });
})();
