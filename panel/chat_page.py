import html
import re

try:
    from .visual_theme import ICON_SPRITE, SHARED_CSS, CHAT_CSS
    from .internal_language import frontend_validator_source
except ImportError:
    from visual_theme import ICON_SPRITE, SHARED_CSS, CHAT_CSS
    from internal_language import frontend_validator_source


SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def chat_management_page(session_name):
    name = str(session_name or "").strip()
    if not SESSION_RE.fullmatch(name):
        raise ValueError("会话技术名称无效")
    escaped = html.escape(name, quote=True)
    page = r'''<!doctype html>
<html lang="zh-CN" data-theme="daylight">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <title>聊天管理 · WhatsAPP AI管理面板</title>
  <style>
    :root{color-scheme:light;--bg:#f5f5f7;--surface:rgba(255,255,255,.92);--solid:#fff;--soft:#f2f2f7;--soft-2:#e9e9ee;--line:rgba(60,60,67,.16);--ink:#1d1d1f;--muted:#6e6e73;--accent:#0071e3;--accent-soft:#e7f2ff;--good:#16875b;--good-soft:#e8f7f0;--warn:#a85f00;--warn-soft:#fff2dc;--bad:#c9342f;--bad-soft:#fff0ef;--bubble-in:#fff;--bubble-out:#dff3e7;--shadow:0 12px 36px rgba(0,0,0,.07);--focus:0 0 0 4px rgba(0,113,227,.18)}
    html[data-theme="night"]{color-scheme:dark;--bg:#0d0e10;--surface:rgba(28,29,32,.94);--solid:#1c1d20;--soft:#26272b;--soft-2:#34353a;--line:rgba(235,235,245,.16);--ink:#f5f5f7;--muted:#aaaab0;--accent:#64a9ff;--accent-soft:#162d49;--good:#55d69a;--good-soft:#15372b;--warn:#f6c26b;--warn-soft:#3e311d;--bad:#ff8a83;--bad-soft:#472421;--bubble-in:#26272b;--bubble-out:#173b2d;--shadow:0 14px 42px rgba(0,0,0,.35);--focus:0 0 0 4px rgba(100,169,255,.22)}
    *{box-sizing:border-box}[hidden]{display:none!important}html,body{margin:0;min-width:320px;min-height:100%;background:var(--bg);color:var(--ink);font:16px/1.45 -apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",sans-serif}button,input,textarea,select{font:inherit}button,a,input,textarea,select{outline:none}button:focus-visible,a:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{box-shadow:var(--focus);border-color:var(--accent)!important}button{min-height:44px;border:1px solid var(--line);border-radius:12px;padding:0 14px;background:var(--solid);color:var(--ink);font-weight:650;cursor:pointer;transition:background .18s,border-color .18s,opacity .18s,transform .18s}button:hover{background:var(--soft);border-color:color-mix(in srgb,var(--accent) 55%,var(--line))}button:active{transform:translateY(1px)}button:disabled{cursor:not-allowed;opacity:.52;transform:none}.primary{background:var(--accent);border-color:var(--accent);color:#fff}.primary:hover{background:color-mix(in srgb,var(--accent) 88%,#000);border-color:transparent}.danger{color:var(--bad)}.icon-button{width:44px;padding:0;display:inline-grid;place-items:center}.icon{width:19px;height:19px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
    .app{min-height:100dvh;display:grid;grid-template-rows:auto minmax(0,1fr)}.topbar{min-height:68px;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 22px;background:var(--surface);backdrop-filter:saturate(160%) blur(18px);border-bottom:1px solid var(--line);position:relative;z-index:10}.brand,.top-actions,.brand-copy,.conversation-title,.takeover-actions,.status-group{display:flex;align-items:center}.brand{gap:12px;min-width:0}.brand-mark{width:38px;height:38px;display:grid;place-items:center;border-radius:12px;background:linear-gradient(145deg,var(--accent),color-mix(in srgb,var(--accent) 60%,var(--good)));color:#fff}.brand-copy{display:block;min-width:0}.brand-title{font-size:17px;font-weight:760;letter-spacing:-.015em}.brand-subtitle{color:var(--muted);font:12px ui-monospace,SFMono-Regular,Consolas,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.top-actions{gap:8px}.status-group{gap:6px}.top-status{min-height:32px;display:inline-flex;align-items:center;gap:6px;padding:0 9px;border:1px solid var(--line);border-radius:999px;background:var(--soft);color:var(--muted);font-size:12px;font-weight:700;white-space:nowrap}.top-status.good{background:var(--good-soft);color:var(--good)}.top-status.warn{background:var(--warn-soft);color:var(--warn)}.top-status.bad{background:var(--bad-soft);color:var(--bad)}.status-dot{width:7px;height:7px;border-radius:50%;background:currentColor}.nav-link{min-height:44px;display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);border-radius:12px;padding:0 13px;background:var(--solid);color:var(--ink);font-weight:650;text-decoration:none;transition:background .18s,border-color .18s}.nav-link:hover{background:var(--soft);border-color:var(--accent)}.theme-select{min-height:44px;border:1px solid var(--line);border-radius:12px;padding:0 32px 0 11px;background:var(--solid);color:var(--ink);cursor:pointer}
    .workspace{min-height:0;display:grid;grid-template-columns:340px minmax(0,1fr);padding:16px;gap:16px}.pane{min-height:0;background:var(--surface);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);overflow:hidden}.chat-pane{display:grid;grid-template-rows:auto auto auto minmax(0,1fr)}.pane-head{padding:18px 18px 12px}.pane-title-row{display:flex;justify-content:space-between;align-items:center;gap:12px}.pane-title{margin:0;font-size:21px;line-height:1.2;letter-spacing:-.03em}.count{min-width:27px;height:24px;display:grid;place-items:center;padding:0 8px;border-radius:999px;background:var(--soft);color:var(--muted);font-size:12px;font-weight:700}.search{position:relative;margin:0 14px 10px}.search .icon{position:absolute;left:12px;top:12px;color:var(--muted);pointer-events:none}.search input{width:100%;height:44px;border:1px solid transparent;border-radius:12px;padding:0 12px 0 40px;background:var(--soft);color:var(--ink)}.chat-filters{display:flex;gap:6px;padding:0 14px 10px}.filter-button{min-height:36px;padding:0 12px;border-radius:999px;background:transparent;color:var(--muted);font-size:13px}.filter-button.active{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 30%,var(--line));color:var(--accent)}.chat-list{overflow:auto;padding:0 8px 10px}.chat-item{width:100%;min-height:88px;display:grid;grid-template-columns:46px minmax(0,1fr) auto;gap:11px;align-items:center;border:0;border-radius:14px;padding:10px;background:transparent;text-align:left;font-weight:400}.chat-item:hover{background:var(--soft)}.chat-item.active{background:var(--accent-soft)}.avatar{width:46px;height:46px;display:grid;place-items:center;border-radius:50%;background:linear-gradient(145deg,var(--soft-2),var(--solid));border:1px solid var(--line);font-size:16px;font-weight:760;color:var(--accent)}.chat-main{min-width:0}.chat-name-line{display:flex;align-items:center;gap:7px}.chat-name{font-weight:720;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.chat-id,.chat-preview{color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.chat-id{font-size:12px;margin-top:1px}.chat-preview{font-size:13px;margin-top:5px}.chat-meta{align-self:stretch;display:flex;flex-direction:column;align-items:flex-end;justify-content:space-between;color:var(--muted);font-size:12px}.unread{min-width:20px;height:20px;display:grid;place-items:center;padding:0 6px;border-radius:999px;background:var(--accent);color:#fff;font-size:12px;font-weight:750}.takeover-dot{width:8px;height:8px;border-radius:50%;background:var(--warn)}.kind-pill{padding:1px 6px;border-radius:999px;background:var(--soft-2);color:var(--muted);font-size:12px}.list-loader,.history-loader{width:100%;margin-top:8px;background:transparent;color:var(--accent)}.history-loader{width:auto;align-self:center;margin:0 auto 6px}
    .conversation-pane{display:grid;grid-template-rows:auto minmax(0,1fr) auto;position:relative}.conversation-head{min-height:76px;display:flex;justify-content:space-between;align-items:center;gap:14px;padding:13px 18px;border-bottom:1px solid var(--line)}.conversation-title{gap:11px;min-width:0}.mobile-back{display:none}.conversation-name{font-size:16px;font-weight:740;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.conversation-meta{color:var(--muted);font-size:12px;margin-top:2px}.takeover-actions{gap:8px}.state-pill{min-height:34px;display:inline-flex;align-items:center;gap:7px;border-radius:999px;padding:0 11px;background:var(--good-soft);color:var(--good);font-size:12px;font-weight:720}.state-pill.human{background:var(--warn-soft);color:var(--warn)}.state-dot{width:7px;height:7px;border-radius:50%;background:currentColor}.breathing-toggle{position:relative;isolation:isolate;animation:toggle-breathe 2.8s ease-in-out infinite}.breathing-toggle.active{border-color:color-mix(in srgb,var(--accent) 58%,var(--line));background:var(--accent-soft);color:var(--accent)}@keyframes toggle-breathe{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--accent) 0%,transparent)}50%{box-shadow:0 0 0 5px color-mix(in srgb,var(--accent) 12%,transparent)}}
    .message-area{position:relative;overflow:auto;background:color-mix(in srgb,var(--bg) 70%,var(--solid));padding:22px clamp(14px,3.2vw,44px)}.message-loading{position:absolute;top:10px;right:18px;z-index:10;display:inline-flex;align-items:center;gap:7px;min-height:30px;padding:0 9px;border:1px solid var(--line);border-radius:999px;background:color-mix(in srgb,var(--solid) 92%,transparent);color:var(--muted);font-size:12px;font-weight:700;box-shadow:0 4px 14px rgba(0,0,0,.06)}.loading-spinner{width:13px;height:13px;border:2px solid color-mix(in srgb,var(--accent) 22%,transparent);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite}.message-stack{max-width:880px;min-height:100%;margin:0 auto;display:flex;flex-direction:column;gap:13px}.message-row{display:flex;flex-direction:column;align-items:flex-start}.message-row.out{align-items:flex-end}.bubble{max-width:min(76%,680px);border:1px solid var(--line);border-radius:18px 18px 18px 6px;padding:10px 12px;background:var(--bubble-in);box-shadow:0 1px 2px rgba(0,0,0,.03);overflow-wrap:anywhere;white-space:pre-wrap}.out .bubble{border-radius:18px 18px 6px 18px;background:var(--bubble-out)}.message-image{display:block;width:min(340px,100%);aspect-ratio:4/3;max-height:360px;object-fit:contain;border-radius:12px;margin-bottom:8px;background:var(--soft);cursor:zoom-in}.message-image:focus-visible{box-shadow:var(--focus);outline:none}.message-copy{display:grid;gap:6px}.message-original{white-space:pre-wrap}.message-translation{padding-top:6px;border-top:1px solid var(--line);color:var(--accent);white-space:pre-wrap}.message-translation.pending{color:var(--muted);font-size:12px}.message-tools{display:flex;gap:6px;margin-top:5px}.text-action{min-height:36px;border-radius:10px;padding:0 10px;background:transparent;color:var(--muted);font-size:13px}.text-action:hover{color:var(--accent);background:var(--accent-soft)}.assistant-card{width:min(680px,90%);margin-top:7px;border:1px solid color-mix(in srgb,var(--accent) 34%,var(--line));border-radius:15px;padding:13px;background:var(--solid)}.assistant-card.stale{opacity:.7;border-color:var(--warn)}.assistant-kicker{display:flex;align-items:center;gap:7px;color:var(--accent);font-size:12px;font-weight:760;letter-spacing:.04em}.assistant-body[hidden]{display:none}.assistant-section{margin-top:10px}.assistant-label{color:var(--muted);font-size:12px;font-weight:700}.assistant-value{margin-top:3px;white-space:pre-wrap;overflow-wrap:anywhere}.assistant-card textarea,.assistant-card select{width:100%;min-height:44px;margin-top:5px;border:1px solid var(--line);border-radius:11px;padding:9px 10px;background:var(--soft);color:var(--ink)}.assistant-card textarea{min-height:92px;resize:vertical}.card-actions{display:flex;flex-wrap:wrap;gap:7px;margin-top:11px}.card-actions button{min-height:40px}.message-skeleton{min-height:280px;display:grid;align-content:center;gap:16px;padding:28px}.skeleton-row{display:flex}.skeleton-row.out{justify-content:flex-end}.skeleton-bubble{width:min(58%,430px);height:54px;border-radius:18px;background:linear-gradient(90deg,var(--soft) 25%,var(--soft-2) 50%,var(--soft) 75%);background-size:220% 100%;animation:skeleton-pulse 1.4s ease-in-out infinite}.skeleton-row.out .skeleton-bubble{width:min(70%,520px);height:72px}.inline-error{color:var(--bad)}.loading-line,.empty-state,.error-state{display:grid;place-items:center;min-height:180px;padding:28px;text-align:center;color:var(--muted)}.empty-state strong,.error-state strong{display:block;color:var(--ink);font-size:16px;margin-bottom:5px}.error-state{color:var(--bad)}.image-preview-dialog{width:min(960px,calc(100% - 24px));max-width:960px;padding:0;overflow:hidden}.image-preview-shell{display:grid;grid-template-rows:auto minmax(0,1fr) auto;min-height:min(82dvh,760px)}.image-preview-stage{position:relative;display:grid;place-items:center;min-height:0;padding:18px;overflow:hidden;background:color-mix(in srgb,var(--bg) 82%,var(--solid));touch-action:none}.image-preview-stage img{max-width:100%;max-height:calc(82dvh - 150px);object-fit:contain;transform-origin:center;will-change:transform;user-select:none;cursor:grab;border-radius:12px}.image-preview-stage img:active{cursor:grabbing}.image-preview-toolbar{display:flex;justify-content:center;gap:8px;padding:14px;border-top:1px solid var(--line);background:var(--solid)}.image-preview-toolbar button{min-width:76px}@media(prefers-reduced-motion:reduce){.breathing-toggle{animation:none}.image-preview-stage img{transition:none}}
    @keyframes spin{to{transform:rotate(360deg)}}@keyframes skeleton-pulse{0%,100%{opacity:.62;background-position:100% 0}50%{opacity:1;background-position:0 0}}@media(prefers-reduced-motion:reduce){.breathing-toggle{animation:none}}
    .composer-wrap{border-top:1px solid var(--line);padding:12px 16px calc(12px + env(safe-area-inset-bottom));background:var(--surface);backdrop-filter:blur(18px)}.composer{max-width:900px;margin:0 auto}.image-preview{display:flex;align-items:center;gap:10px;margin-bottom:9px;padding:9px;border:1px solid var(--line);border-radius:13px;background:var(--soft)}.image-preview img{width:58px;height:58px;object-fit:cover;border-radius:9px}.image-preview-copy{min-width:0;flex:1}.image-preview-name{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.image-preview-note{color:var(--muted);font-size:12px;margin-top:2px}.compose-assist-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:34px;margin-bottom:8px;padding:6px 9px;border:1px solid color-mix(in srgb,var(--accent) 28%,var(--line));border-radius:11px;background:var(--accent-soft);color:var(--accent);font-size:12px}.compose-assist-bar[hidden]{display:none}.compose-assist-label{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.compose-assist-bar button{min-height:32px;padding:0 9px;border-radius:9px;background:transparent;color:var(--accent);font-size:12px}.composer-row{display:grid;grid-template-columns:44px minmax(0,1fr) auto 48px;gap:8px;align-items:end}.composer textarea{width:100%;min-height:44px;max-height:140px;border:1px solid var(--line);border-radius:14px;padding:11px 13px;background:var(--soft);color:var(--ink);resize:none}.compose-assist-button{min-height:44px;display:inline-flex;align-items:center;justify-content:center;gap:7px;padding:0 12px;border-color:color-mix(in srgb,var(--accent) 35%,var(--line));background:var(--accent-soft);color:var(--accent);white-space:nowrap}.compose-assist-button:hover{background:color-mix(in srgb,var(--accent-soft) 78%,var(--solid))}.compose-assist-button .icon{width:17px;height:17px}.send-button{height:44px;padding:0;border-radius:50%;display:grid;place-items:center}.composer-note{min-height:19px;margin:4px 52px 0;color:var(--muted);font-size:12px}.composer-note.error{color:var(--bad)}
    dialog{width:min(560px,calc(100% - 28px));max-height:calc(100dvh - 36px);overflow:auto;border:1px solid var(--line);border-radius:22px;padding:0;background:var(--solid);color:var(--ink);box-shadow:0 28px 90px rgba(0,0,0,.28)}dialog::backdrop{background:rgba(0,0,0,.34);backdrop-filter:blur(5px)}.dialog-body{padding:23px}.dialog-head{display:flex;justify-content:space-between;align-items:flex-start;gap:14px}.dialog-title{font-size:21px;font-weight:760;letter-spacing:-.025em}.dialog-note{color:var(--muted);font-size:12px;margin-top:4px}.field{margin-top:15px}.field label,.field-label{display:block;font-weight:700;margin-bottom:6px}.field input,.field textarea,.field select{width:100%;border:1px solid var(--line);border-radius:12px;padding:9px 12px;background:var(--soft);color:var(--ink)}.field input,.field select{height:44px}.field textarea{resize:vertical}.check{display:flex!important;align-items:center;gap:8px;min-height:38px}.check input{width:18px;height:18px;accent-color:var(--accent)}.privacy-note{margin-top:15px;padding:12px;border-radius:12px;background:var(--warn-soft);color:var(--warn);font-size:12px}.dialog-actions{display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap;margin-top:19px}.form-status{min-height:20px;margin-top:10px;color:var(--muted);font-size:12px}.form-status.error{color:var(--bad)}.form-status.success{color:var(--good)}.label-groups,.summary-fields{display:grid;gap:14px;margin-top:18px}.label-groups{grid-template-columns:1fr 1fr}.label-groups h3,.follow-up-list+h3{margin:0 0 7px;font-size:13px;color:var(--muted)}.label-list,.follow-up-list{display:grid;gap:7px}.label-row,.follow-up-row{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:var(--soft)}.label-row.manual{color:var(--good)}.label-row.ai{color:var(--accent)}.label-row.system{color:var(--warn);border-style:dashed}.label-actions{display:flex;gap:4px}.label-actions button,.follow-up-row button{min-height:32px;padding:0 8px;border-radius:8px;font-size:12px}.summary-field{padding:10px;border:1px solid var(--line);border-radius:11px;background:var(--soft)}.summary-field-label{font-size:12px;color:var(--muted);font-weight:700}.summary-field-value{margin-top:4px;white-space:pre-wrap;overflow-wrap:anywhere}.summary-generated{font-size:12px;color:var(--muted)}
    .toast-region{position:fixed;right:18px;bottom:18px;z-index:50;display:grid;gap:8px;pointer-events:none}.toast{max-width:360px;padding:12px 14px;border:1px solid var(--line);border-radius:13px;background:var(--solid);box-shadow:var(--shadow);color:var(--ink);animation:toast-in .2s ease-out}.toast.error{border-color:color-mix(in srgb,var(--bad) 45%,var(--line))}@keyframes toast-in{from{opacity:0;transform:translateY(6px)}}
    .session-switcher { display:grid; gap:6px; width:100%; max-height:180px; overflow:auto; } .session-switcher-button { display:flex; align-items:center; gap:8px; width:100%; min-height:38px; padding:6px 9px; border-radius:11px; background:transparent; color:var(--muted); text-align:left; font-size:12px; } .session-switcher-button:hover { background:var(--soft); } .session-switcher-button.selected { background:var(--accent-soft); color:var(--accent); border-color:color-mix(in srgb,var(--accent) 28%,var(--line)); } .session-switcher-dot { width:7px; height:7px; flex:0 0 auto; border-radius:50%; background:var(--muted); } .session-switcher-dot.good { background:var(--good); } .session-switcher-dot.warn { background:var(--warn); } .session-switcher-dot.bad { background:var(--bad); } .session-switcher-copy { min-width:0; flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .session-switcher-name { display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-weight:720; } .session-switcher-tech { display:block; margin-top:1px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:var(--muted); font:10px ui-monospace,SFMono-Regular,Consolas,monospace; } .session-switcher-unread { display:none; min-width:20px; height:20px; align-items:center; justify-content:center; padding:0 5px; border-radius:999px; background:var(--accent); color:#fff; font-size:10px; font-weight:800; } .session-switcher-unread.visible { display:inline-flex; } .session-select-fallback { position:absolute; width:1px; height:1px; opacity:0; pointer-events:none; }\n    @media(max-width:820px){.session-switcher{display:none}.session-select-fallback{position:static;width:auto;height:32px;flex:1 1 138px;opacity:1;pointer-events:auto}}
    @media(max-width:1100px){.top-status .status-label{display:none}.settings-label{display:none}.workspace{grid-template-columns:320px minmax(0,1fr)}}
     @media(max-width:820px){.topbar{height:auto;min-height:64px;padding:10px 13px;flex-wrap:wrap;overflow:hidden}.brand{min-width:0}.brand-subtitle{max-width:150px}.top-actions{min-width:0;max-width:100%;flex:1 1 auto;flex-wrap:wrap;justify-content:flex-end}.status-group{order:3;width:100%;min-width:0;max-width:100%;justify-content:flex-end}.top-status .status-label{display:inline}.top-actions .nav-link span{display:none}.theme-select{max-width:92px}.workspace{display:block;padding:0;min-height:calc(100dvh - 97px)}.pane{border:0;border-radius:0;box-shadow:none;min-height:calc(100dvh - 97px)}.chat-pane{display:grid}.conversation-pane{display:none}.app.has-chat .chat-pane{display:none}.app.has-chat .conversation-pane{display:grid}.mobile-back{display:inline-grid}.chat-list{padding-bottom:30px}.bubble{max-width:88%}.assistant-card{width:96%}.takeover-actions .state-pill{display:inline-flex}.conversation-head{padding:10px 12px}.message-area{padding:16px 12px}.composer-wrap{padding-left:10px;padding-right:10px}.compose-assist-button{width:44px;padding:0}.compose-assist-button .assist-label{display:none}}
    @media(max-width:420px){.brand-copy{max-width:138px}.top-actions{gap:5px;min-width:0;max-width:100%}.top-actions .nav-link,.top-actions button,.theme-select{padding-left:9px;padding-right:9px}.status-group{overflow:auto;justify-content:flex-start;min-width:0}.top-status{flex:0 0 auto}.conversation-name{max-width:145px}.takeover-actions button{padding:0 9px}.message-tools{flex-wrap:wrap}.composer-note{margin-left:0;margin-right:0}.message-loading{right:10px}.skeleton-bubble{width:68%}.skeleton-row.out .skeleton-bubble{width:82%}}
    @media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
    /* Keep the page shell fixed while each working region owns its scroll. */
     html,body{height:100%;overflow:hidden}.app{height:100dvh;min-height:100dvh;max-height:100dvh;overflow:hidden}.workspace{height:100%;min-height:0;overflow:hidden}.chat-list{min-height:0;overflow:auto}.message-area{min-height:0;overflow:auto}.avatar{overflow:hidden}.avatar img{display:block;width:100%;height:100%;object-fit:cover}
     @media(max-width:820px){.workspace{height:100%;min-height:0;overflow:hidden}.pane{height:100%;min-height:0}.app.has-chat{grid-template-rows:minmax(0,1fr)}.app.has-chat > .topbar{display:none}.app.has-chat .workspace{height:100dvh;min-height:100dvh}.app.has-chat .pane{height:100dvh;min-height:100dvh}}
     .conversation-identity,.conversation-primary-actions,.conversation-more-actions,.desktop-secondary-actions{min-width:0}.conversation-primary-actions,.conversation-more-actions,.desktop-secondary-actions{display:flex;align-items:center;gap:8px}.conversation-identity{display:block}.chat-labels{display:flex;align-items:center;gap:4px;min-width:0;overflow:hidden;margin-top:2px}.chat-label{max-width:82px;padding:1px 5px;border-radius:5px;font-size:10px;line-height:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.chat-label.manual{background:var(--good-soft);color:var(--good)}.chat-label.ai{background:var(--accent-soft);color:var(--accent)}.chat-label.system{background:var(--warn-soft);color:var(--warn)}.chat-label.overflow{background:var(--soft-2);color:var(--muted)}.conversation-more-actions{flex-shrink:0}.desktop-secondary-actions button{min-width:44px}.conversation-primary-actions{flex-shrink:0}.conversation-primary-actions .state-pill{white-space:nowrap}.conversation-head,.conversation-title{min-width:0}#moreButton{display:none}.dialog-body>button[data-mobile-action],.dialog-body>#closeConversationMore{width:100%;margin-top:8px;text-align:left}.dialog-body>#closeConversationMore{text-align:center}.dialog[data-motion] .dialog-body{transform-origin:center;animation:dialog-in 200ms ease-out both}.dialog[data-motion=\"closing\"] .dialog-body{animation:dialog-out 200ms ease-out both}@keyframes dialog-in{from{opacity:0;transform:scale(.97)}to{opacity:1;transform:scale(1)}}@keyframes dialog-out{from{opacity:1;transform:scale(1)}to{opacity:0;transform:scale(.97)}}.toast.closing{opacity:0;transform:translateY(6px);transition:opacity 200ms ease-out,transform 200ms ease-out}.mobile-view-layer{transition:opacity 180ms ease-out,transform 180ms ease-out}.mobile-view-layer.is-entering{opacity:0;transform:translateX(8px)}
      @media(max-width:820px){.conversation-head{display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"identity more" "primary primary";align-items:center}.conversation-title{grid-area:identity}.conversation-primary-actions{grid-area:primary;justify-content:space-between;width:100%;padding-top:8px}.conversation-more-actions{grid-area:more}.conversation-primary-actions button{flex:1;min-width:44px}.conversation-primary-actions .state-pill{display:inline-flex}.desktop-secondary-actions{display:none}#moreButton{display:inline-grid;min-width:44px;min-height:44px}.workspace{position:relative}.chat-pane.mobile-view-layer,.conversation-pane.mobile-view-layer{display:grid;transition:opacity 180ms ease-out,transform 180ms ease-out}.conversation-pane.mobile-view-layer{position:absolute;inset:0;visibility:hidden;opacity:0;transform:translateX(8px);pointer-events:none}.app:not(.has-chat) .chat-pane.mobile-view-layer{visibility:visible;opacity:1;transform:none;pointer-events:auto}.app.has-chat .chat-pane.mobile-view-layer{visibility:hidden;opacity:0;transform:translateX(-8px);pointer-events:none}.app.has-chat .conversation-pane.mobile-view-layer{visibility:visible;opacity:1;transform:none;pointer-events:auto}.conversation-identity{max-width:calc(100vw - 125px)}.conversation-name{max-width:100%}}
      dialog[data-motion="opening"] .dialog-body{transform-origin:center;animation:dialog-in 200ms ease-out both}dialog[data-motion="closing"] .dialog-body{animation:dialog-out 200ms ease-out both}
      @media(prefers-reduced-motion:reduce){dialog[data-motion] .dialog-body,.toast.closing,.mobile-view-layer{animation:none;transition:opacity 120ms ease-out}dialog[data-motion="closing"] .dialog-body{animation:none}.mobile-view-layer.is-entering{transform:none}}
    .message-time{display:flex;align-items:center;gap:6px;margin-top:5px;color:var(--muted);font-size:12px}
    .breathing-toggle{--breathe-color:var(--muted);animation-duration:4s}.breathing-toggle.active{--breathe-color:var(--accent);animation-duration:2.8s}.state-pill.breathing-toggle{--breathe-color:var(--good)}.state-pill.human,.breathing-toggle#resumeButton{--breathe-color:var(--warn);color:var(--warn);background:var(--warn-soft);border-color:color-mix(in srgb,var(--warn) 45%,var(--line))}
    @keyframes toggle-breathe{0%,100%{box-shadow:0 0 0 0 color-mix(in srgb,var(--breathe-color) 0%,transparent)}50%{box-shadow:0 0 0 4px color-mix(in srgb,var(--breathe-color) 12%,transparent)}}
    /* Bento visual system: chat workspace — approved v2 */
    __VISUAL_STYLE__
</style>
</head>
<body data-session="__SESSION__">
__VISUAL_ICONS__
<div class="app window" id="app" data-view="chat">
  <aside class="topbar app-navigation" aria-label="主导航">
    <div class="brand side-brand"><div class="brand-mark" aria-hidden="true"><svg class="icon" viewBox="0 0 24 24"><path d="M8 9h8M8 13h5"/><path d="M21 12a8.8 8.8 0 0 1-9 9 9.7 9.7 0 0 1-4-.9L3 21l1.2-4A9 9 0 1 1 21 12Z"/></svg></div><div class="brand-copy"><div class="brand-title">WhatsAPP AI管理面板</div><div class="brand-subtitle" id="sessionLabel">WAHA / __SESSION__</div></div></div>
    <nav class="navigation"><a class="nav-item" href="/"  aria-label="工作台" title="工作台"><svg class="icon" aria-hidden="true"><use href="#ui-home"/></svg><span class="nav-label">工作台</span></a><a class="nav-item active" data-session-path="chats" href="/sessions/__SESSION__/chats" aria-current="page" aria-label="聊天" title="聊天"><svg class="icon" aria-hidden="true"><use href="#ui-chat"/></svg><span class="nav-label">聊天</span><span class="nav-count" id="navChatCount">0</span></a><a class="nav-item" href="#chatListTitle"  aria-label="客户" title="客户"><svg class="icon" aria-hidden="true"><use href="#ui-users"/></svg><span class="nav-label">客户</span></a><a class="nav-item" data-session-query="settings" href="/settings?session=__SESSION__"  aria-label="自动回复" title="自动回复"><svg class="icon" aria-hidden="true"><use href="#ui-bolt"/></svg><span class="nav-label">自动回复</span></a><button class="nav-item sidebar-button" type="button" data-inspector-action="openAssistantSettings" aria-label="AI 设置" title="AI 设置"><svg class="icon" aria-hidden="true"><use href="#ui-settings"/></svg><span class="nav-label">AI 设置</span></button><a class="nav-item" data-session-query="settings" href="/settings?session=__SESSION__"  aria-label="系统设置" title="系统设置"><svg class="icon" aria-hidden="true"><use href="#ui-settings"/></svg><span class="nav-label">系统设置</span></a></nav>
    <div class="side-bottom">
      <div class="sidebar-status-card"><div class="status-group" aria-live="polite"><span class="top-status" id="sessionStatus"><span class="status-dot"></span><span class="status-label">检查会话</span></span><span class="top-status" id="realtimeStatus"><span class="status-dot"></span><span class="status-label">实时更新连接中</span></span><span class="top-status" id="translationServiceStatus"><span class="status-dot"></span><span class="status-label">翻译未配置</span></span></div></div>
      <div class="sidebar-controls"><div class="session-switcher" id="sessionSwitcher" role="listbox" aria-label="切换 WhatsApp 会话"></div><label class="sr-only" for="sessionSelect">切换 WhatsApp 会话</label><select class="session-select-fallback" id="sessionSelect" aria-label="切换 WhatsApp 会话"><option value="">读取会话…</option></select><select class="theme-select" id="themeSelect" aria-label="选择界面主题"><option value="daylight">白天</option><option value="night">夜间</option></select></div>
      <div class="sidebar-tools"><button type="button" id="translationSettingsButton" aria-label="阿里云机器翻译设置"><svg class="icon" viewBox="0 0 24 24"><path d="m5 8 6 6M4 14l6-7 2-3M2 5h12M7 2v3M22 22l-5-10-5 10M14 18h6"/></svg><span class="settings-label">翻译设置</span></button><a href="/" aria-label="返回多会话面板"><svg class="icon" aria-hidden="true"><use href="#ui-back"/></svg><span>多会话面板</span></a></div>
    </div>
  </aside>
  <main class="workspace chat-grid">
    <section class="pane chat-pane mobile-view-layer" aria-labelledby="chatListTitle"><div class="pane-head"><div class="pane-title-row"><h1 class="pane-title" id="chatListTitle">最近聊天</h1><span class="count" id="chatCount">0</span></div></div><label class="search"><span class="sr-only">搜索聊天</span><svg class="icon" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg><input id="chatSearch" type="search" placeholder="搜索姓名、号码或消息" autocomplete="off"></label><div class="chat-filters" aria-label="聊天筛选"><button class="filter-button active" id="allFilter" type="button" aria-pressed="true">全部</button><button class="filter-button" id="unreadFilter" type="button" aria-pressed="false">只看未读</button></div><div class="chat-list" id="chatList"><div class="loading-line">正在读取聊天…</div></div></section>
     <section class="pane conversation-pane mobile-view-layer" aria-label="聊天详情">
       <header class="conversation-head">
         <div class="conversation-title">
           <button class="icon-button mobile-back" id="mobileBack" type="button" aria-label="返回聊天列表"><svg class="icon" viewBox="0 0 24 24"><path d="m15 18-6-6 6-6"/></svg></button>
           <div class="avatar" id="conversationAvatar" aria-hidden="true">—</div>
           <div class="conversation-identity">
             <div class="conversation-name" id="conversationName">请选择聊天</div>
             <div class="conversation-meta" id="conversationMeta">从左侧列表选择客户</div>
             <div class="chat-labels" id="conversationLabels" aria-label="客户标签"></div>
           </div>
         </div>
         <div class="conversation-tools"><div class="conversation-primary-actions">
           <span class="state-pill" id="takeoverPill"><span class="state-dot"></span><span>AI 可回复</span></span>
           <button class="breathing-toggle" id="translationToggle" type="button" aria-pressed="false" disabled>全局翻译：关闭</button>
           <button class="breathing-toggle" id="takeoverButton" type="button" aria-pressed="false">人工接管：关闭</button>
           <button class="breathing-toggle active" id="resumeButton" type="button" aria-pressed="true" hidden>人工接管：开启</button>
         </div>
         <div class="conversation-more-actions">
           <button class="icon-button" id="moreButton" type="button" aria-haspopup="dialog" aria-label="更多客户操作" title="更多客户操作"><svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg></button>

         </div>
         </div>
       </header>
       <dialog id="conversationMoreDialog" aria-labelledby="conversationMoreTitle">
         <div class="dialog-body" tabindex="-1">
           <div class="dialog-head"><div class="dialog-title" id="conversationMoreTitle">客户信息与操作</div></div>
           <div class="customer-mobile-info"><div class="inspector-name" data-customer-field="name">请选择聊天</div><div class="inspector-identifier" data-customer-field="identifier">—</div><dl class="inspector-grid"><div class="inspector-row"><dt>类型</dt><dd data-customer-field="kind">—</dd></div><div class="inspector-row"><dt>回复模式</dt><dd data-customer-field="reply">—</dd></div><div class="inspector-row"><dt>翻译</dt><dd data-customer-field="translation">—</dd></div></dl><div class="inspector-labels" data-customer-labels>暂无标签</div><div class="inspector-note" data-customer-field="note">暂无备注</div></div>
           <button type="button" data-mobile-action="note">客户备注</button>
           <button type="button" data-mobile-action="labels">标签</button>
           <button type="button" data-mobile-action="summary">当前总结</button>
           <button type="button" data-mobile-action="follow-up">跟进</button>
           <button type="button" id="closeConversationMore">关闭</button>
         </div>
       </dialog>
      <dialog id="imagePreviewDialog" class="image-preview-dialog" aria-labelledby="imagePreviewTitle">
        <div class="image-preview-shell">
          <div class="dialog-body"><div class="dialog-head"><div><div class="dialog-title" id="imagePreviewTitle">图片预览</div><div class="dialog-note">可放大、缩小或拖动查看客户发送的图片。</div></div><button class="icon-button" id="imagePreviewClose" type="button" aria-label="关闭图片预览"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div></div>
          <div class="image-preview-stage" id="imagePreviewStage" role="application" aria-label="图片预览区域"><img id="imagePreviewImage" alt=""></div>
          <div class="image-preview-toolbar" role="toolbar" aria-label="图片缩放控制"><button id="imagePreviewZoomOut" type="button">缩小</button><button id="imagePreviewReset" type="button">复位</button><button id="imagePreviewZoomIn" type="button">放大</button></div>
        </div>
      </dialog>
      <div class="message-viewport"><svg class="chat-wallpaper" aria-hidden="true" focusable="false"><rect width="100%" height="100%" fill="url(#ui-chat-wallpaper)"/></svg><div class="message-area" id="messageArea" aria-busy="false"><div class="message-loading" id="messageLoading" hidden role="status" aria-live="polite"><span class="loading-spinner" aria-hidden="true"></span><span>正在更新消息…</span></div><div class="message-stack" id="messageStack"><div class="empty-state"><div><strong>选择一个聊天</strong>查看历史消息、翻译并生成可编辑回复建议。</div></div></div></div><button class="primary" id="latestMessageButton" type="button" hidden aria-label="回到最新消息" style="position:absolute;right:18px;bottom:18px;z-index:12;min-height:38px;border-radius:999px">有新消息 · 回到最新</button></div>
      <footer class="composer-wrap"><div class="composer"><div class="image-preview" id="imagePreview" hidden><img id="previewImage" alt="待发送图片预览"><div class="image-preview-copy"><div class="image-preview-name" id="previewName"></div><div class="image-preview-note">输入框文字将作为图片说明发送</div></div><button class="icon-button danger" id="removeImage" type="button" aria-label="移除图片"><svg class="icon" viewBox="0 0 24 24"><path d="M3 6h18M8 6V4h8v2M19 6l-1 15H6L5 6M10 11v6M14 11v6"/></svg></button></div><div class="compose-assist-bar" id="composeAssistBar" hidden role="status" aria-live="polite"><span class="compose-assist-label" id="composeAssistLabel"></span><button id="restoreDraftButton" type="button">恢复中文原稿</button></div><div class="composer-row"><label class="icon-button" for="imageInput" role="button" tabindex="0" aria-label="选择图片"><svg class="icon" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 15-4-4L5 20"/></svg></label><input id="imageInput" type="file" accept="image/jpeg,image/png,image/webp" hidden><textarea id="composerInput" rows="1" maxlength="65535" placeholder="输入人工回复…" aria-label="人工回复输入框；Enter 发送，Shift+Enter 换行" disabled></textarea><button class="compose-assist-button" id="composeAssistButton" type="button" aria-label="优化并翻译当前中文草稿" disabled><svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="m12 3 1.3 4.2L17 9l-3.7 1.8L12 15l-1.3-4.2L7 9l3.7-1.8Z"/><path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7Z"/></svg><span class="assist-label">优化并翻译</span></button><button class="primary send-button" id="sendButton" type="button" aria-label="发送消息" disabled><svg class="icon" viewBox="0 0 24 24"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg></button></div><div class="composer-note" id="composerNotice" role="status" aria-live="polite">选择聊天后可发送；也可以先输入中文，再优化并翻译为客户语言。</div></div></footer>
    </section>
  <aside class="customer-inspector" id="customerInspector" aria-label="客户信息">
    <section class="customer-profile">
      <button type="button" class="profile-more" data-inspector-action="moreButton" aria-label="更多客户资料"><svg class="icon" aria-hidden="true"><use href="#ui-more"/></svg></button>
      <div class="profile-identity"><div class="avatar inspector-avatar" id="inspectorAvatar" aria-hidden="true">—</div><div style="min-width:0"><div class="inspector-name" data-customer-field="name">请选择聊天</div><div class="inspector-identifier" data-customer-field="identifier">从左侧列表选择客户</div></div></div>
      <div class="profile-actions"><div class="profile-action"><button type="button" data-inspector-action="noteButton" aria-label="打开客户备注"><svg class="icon" aria-hidden="true"><use href="#ui-note"/></svg></button>备注</div><div class="profile-action"><button type="button" data-inspector-action="labelButton" aria-label="打开客户标签"><svg class="icon" aria-hidden="true"><use href="#ui-tag"/></svg></button>标签</div><div class="profile-action"><button type="button" data-inspector-action="summaryButton" aria-label="打开客户总结"><svg class="icon" aria-hidden="true"><use href="#ui-file"/></svg></button>总结</div><div class="profile-action"><button type="button" data-inspector-action="followUpButton" aria-label="打开客户跟进"><svg class="icon" aria-hidden="true"><use href="#ui-clock"/></svg></button>跟进</div></div>
    </section>
    <section class="rail-card"><h2 class="rail-title">客户信息</h2><dl class="customer-data"><dt>标识</dt><dd data-customer-field="identifier">—</dd><dt>类型</dt><dd data-customer-field="kind">—</dd><dt>来源</dt><dd>WhatsApp</dd><dt>标签</dt><dd class="tag-line"><div class="inspector-labels" data-customer-labels>暂无标签</div></dd></dl><div class="inspector-note" data-customer-field="note">暂无备注</div></section>
    <section class="rail-card"><h2 class="rail-title">快捷操作</h2><div class="inspector-actions desktop-secondary-actions"><button type="button" id="noteButton"><svg class="icon" aria-hidden="true"><use href="#ui-note"/></svg>客户备注</button><button type="button" id="labelButton"><svg class="icon" aria-hidden="true"><use href="#ui-tag"/></svg>客户标签</button><button type="button" id="summaryButton"><svg class="icon" aria-hidden="true"><use href="#ui-file"/></svg>当前总结</button><button type="button" id="followUpButton"><svg class="icon" aria-hidden="true"><use href="#ui-clock"/></svg>跟进任务</button></div></section>
    <section class="rail-card"><h2 class="rail-title">AI 助手</h2>
      <button class="assistant-row" type="button" data-inspector-action="replyMode"><svg class="icon" aria-hidden="true"><use href="#ui-robot"/></svg><span>回复模式</span><strong data-customer-field="reply">—</strong><svg class="icon" aria-hidden="true"><use href="#ui-chevron"/></svg></button>
      <button class="assistant-row" type="button" data-inspector-action="translationToggle"><svg class="icon" aria-hidden="true"><use href="#ui-translate"/></svg><span>全局翻译</span><strong data-customer-field="translation">—</strong><svg class="icon" aria-hidden="true"><use href="#ui-chevron"/></svg></button>
      <button class="assistant-row" type="button" data-inspector-action="summaryButton"><svg class="icon" aria-hidden="true"><use href="#ui-file"/></svg><span>当前总结</span><svg class="icon" aria-hidden="true"><use href="#ui-chevron"/></svg></button>
    </section>
  </aside>
</main>
</div>

<dialog id="aliyunTranslationDialog" aria-labelledby="aliyunTranslationTitle"><form class="dialog-body" id="aliyunTranslationForm"><div class="dialog-head"><div><div class="dialog-title" id="aliyunTranslationTitle">阿里云机器翻译</div><div class="dialog-note">全局翻译是所有聊天共用的总开关，默认关闭。开启后所有聊天中的非中文内容都会按当前引擎翻译，包含客户、AI 和人工回复；关闭后所有聊天都会停止新翻译。切换翻译引擎后会取消旧请求并按新引擎重新翻译当前聊天。</div></div><button class="icon-button" id="closeAliyunTranslationDialog" type="button" aria-label="关闭">×</button></div><div class="field"><label for="translationProvider">翻译引擎</label><select id="translationProvider" aria-label="选择全局翻译引擎"><option value="aliyun_professional">阿里云机器翻译专业版</option><option value="ai_model">AI 模型翻译</option></select></div><div class="field"><label for="aliyunTranslationEndpoint">Endpoint</label><input id="aliyunTranslationEndpoint" required value="mt.cn-hangzhou.aliyuncs.com"></div><div class="field"><label for="aliyunTranslationRegion">地域</label><input id="aliyunTranslationRegion" required value="cn-hangzhou"></div><div class="field"><label for="aliyunAccessKeyId">AccessKey ID</label><input id="aliyunAccessKeyId" type="password" autocomplete="new-password" placeholder="留空表示保持当前凭据"></div><div class="field"><label for="aliyunAccessKeySecret">AccessKey Secret</label><input id="aliyunAccessKeySecret" type="password" autocomplete="new-password" placeholder="留空表示保持当前凭据"></div><div class="field"><label class="check"><input id="clearAliyunCredentials" type="checkbox">清除已保存的凭据</label></div><div class="dialog-note">聊天中以客户原文或客服原文 + 中文翻译双行显示。仅当前聊天加载的文本会发送给阿里云机器翻译服务。</div><div class="form-status" id="aliyunTranslationStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button id="openAssistantSettings" type="button">销售辅助 AI 设置</button><button id="clearAliyunTranslationCache" type="button">清空译文缓存</button><button id="testTranslationProvider" type="button">测试当前引擎</button><button id="testAliyunTranslation" type="button">测试阿里云配置</button><button class="primary" id="saveAliyunTranslation" type="submit">保存设置</button></div></form></dialog>
<dialog id="translationDialog"><form class="dialog-body" id="translationForm"><div class="dialog-head"><div><div class="dialog-title">销售辅助 AI</div><div class="dialog-note">用于销售回复建议、草稿优化和当前总结；与自动回复模型独立。聊天双行翻译使用阿里云机器翻译。</div></div><button class="icon-button" id="closeTranslationDialog" type="button" aria-label="关闭"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div class="field"><label for="translationBaseUrl">服务地址</label><input id="translationBaseUrl" type="url" required placeholder="https://example.com/v1"></div><div class="field"><label for="translationModel">模型名</label><input id="translationModel" type="text" required maxlength="200" placeholder="model-name"></div><div class="field"><label for="translationKey">API Key</label><input id="translationKey" type="password" autocomplete="new-password" placeholder="留空表示保持当前 Key"></div><div class="field"><label class="check" for="clearTranslationKey"><input id="clearTranslationKey" type="checkbox">清除已保存的 API Key</label></div><div class="privacy-note">生成销售建议、优化草稿和总结时，最近对话及相关知识会发送到您配置的 AI 服务。密钥在后端加密保存。</div><div class="form-status" id="translationStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button id="clearTranslationCache" type="button">清空辅助缓存</button><button id="testTranslation" type="button">测试连接</button><button class="primary" id="saveTranslation" type="submit">保存设置</button></div></form></dialog>
<div class="toast-region" id="toastRegion" aria-live="polite"></div>
<dialog id="noteDialog"><form class="dialog-body" id="noteForm"><div class="dialog-head"><div><div class="dialog-title">客户备注</div><div class="dialog-note">备注使用中文并按会话和客户隔离。主动转换时会调用已配置的 AI，确认候选后再保存。</div></div><button class="icon-button" id="closeNoteDialog" type="button" aria-label="关闭"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div class="field"><label for="noteInput">备注内容</label><textarea id="noteInput" maxlength="1000" rows="5" placeholder="记录客户偏好、跟进状态等"></textarea></div><div class="field" id="notePreview" hidden><strong>中文候选（尚未保存）</strong><div id="notePreviewText" style="white-space:pre-wrap;padding:12px;background:var(--soft);border-radius:10px;margin-top:8px"></div><button type="button" id="useNotePreview">采用候选文字</button></div><div class="form-status" id="noteStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button type="button" id="normalizeNote">转换为中文并预览</button><button type="button" id="cancelNote">取消</button><button class="primary" id="saveNote" type="submit">保存备注</button></div></form></dialog>
 <dialog id="labelDialog" aria-labelledby="labelDialogTitle" aria-describedby="labelDialogDescription"><form class="dialog-body" id="labelForm"><div class="dialog-head"><div><div class="dialog-title" id="labelDialogTitle">客户标签</div><div class="dialog-note" id="labelDialogDescription">手动标签可编辑或删除；AI 标签和系统标签为只读。</div></div><button class="icon-button" id="closeLabelDialog" type="button" aria-label="关闭"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div class="field"><label for="manualLabelInput">新增手动标签</label><input id="manualLabelInput" type="text" maxlength="100" placeholder="例如：高意向"></div><div class="form-status" id="labelStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button type="button" id="cancelLabel">取消</button><button class="primary" id="saveManualLabel" type="submit">添加标签</button></div><div class="label-groups"><section><h3>手动</h3><div id="manualLabels" class="label-list"></div></section><section><h3>AI</h3><div id="aiLabels" class="label-list"></div></section><section><h3>系统</h3><div id="systemLabels" class="label-list"></div></section></div></form></dialog>
<dialog id="summaryDialog" aria-labelledby="summaryDialogTitle" aria-describedby="summaryDialogDescription"><div class="dialog-body"><div class="dialog-head"><div><div class="dialog-title" id="summaryDialogTitle">当前总结</div><div class="dialog-note" id="summaryDialogDescription">仅显示当前报告，不保留历史版本。</div></div><button class="icon-button" id="closeSummaryDialog" type="button" aria-label="关闭"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div id="summaryFields" class="summary-fields"></div><div class="form-status" id="summaryStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button class="primary" id="generateSummary" type="button">重新生成当前总结</button></div></div></dialog>
<dialog id="followUpDialog" aria-labelledby="followUpDialogTitle" aria-describedby="followUpDialogDescription"><form class="dialog-body" id="followUpForm"><div class="dialog-head"><div><div class="dialog-title" id="followUpDialogTitle">跟进任务</div><div class="dialog-note" id="followUpDialogDescription">选择延迟时间和发送模式，任务状态会随刷新更新。</div></div><button class="icon-button" id="closeFollowUpDialog" type="button" aria-label="关闭"><svg class="icon" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div class="field"><label for="followUpDelay">延迟时间</label><input id="followUpDelay" type="range" min="0" max="8" step="1" value="8" aria-describedby="followUpDelayValue"><output id="followUpDelayValue" for="followUpDelay">15 天</output></div><fieldset class="field mode-group" role="radiogroup" aria-labelledby="followUpModeLabel"><legend id="followUpModeLabel">发送模式</legend><label class="check" for="followUpModeAI"><input id="followUpModeAI" name="followUpMode" type="radio" value="AI" checked>AI</label><label class="check" for="followUpModeFixed"><input id="followUpModeFixed" name="followUpMode" type="radio" value="FIXED">FIXED</label></fieldset><div class="field" id="fixedCopyField" hidden><label for="fixedCopy">固定文案</label><textarea id="fixedCopy" maxlength="12000" rows="4" placeholder="输入固定跟进文案"></textarea></div><div class="form-status" id="followUpStatus" role="status" aria-live="polite"></div><div class="dialog-actions"><button type="button" id="cancelFollowUpDialog">关闭</button><button class="primary" id="createFollowUp" type="submit">创建跟进</button></div><section><h3>当前任务</h3><div id="followUpTasks" class="follow-up-list"></div></section></form></dialog>

<script>
(()=>{'use strict';
  // INTERNAL_LANGUAGE_VALIDATOR
  const $=id=>document.getElementById(id);let session=document.body.dataset.session;const state={csrf:'',sessions:[],globalEventId:-1,globalEventSource:null,globalIncomingSeen:new Set(),requestGeneration:0,chats:[],selected:null,messages:[],connected:false,chatOffset:0,chatLoadedLimit:30,chatHasMore:false,chatLoading:false,chatReloadQueued:false,unreadOnly:false,messageCache:new Map(),messageOffset:0,messageHasMore:false,messageLoading:false,messageLoadingChatRef:'',messageReloadQueued:false,messageAbort:null,messageRequestId:0,messageHasNew:false,eventId:0,eventFailures:0,eventSource:null,pollTimer:null,image:null,suggestionCard:null,suggestionChatRef:null,suggestionMessageRef:null,translationByMessage:new Map(),translationEnabled:false,translationProvider:'aliyun_professional',translationProviders:{aliyun_professional:false,ai_model:false},translationAbort:null,translationRequestId:0,aliyunConfigured:false,chatListScroll:null,loading:false,composeLoading:false,composeAbort:null,composeRequestId:0,composeOriginal:'',composeOriginalChatRef:'',translationConfigured:false,labels:{manual:[],ai:[],system:[]},summary:null,followUps:[],engagementRequestId:0,pendingActions:{label:0,followUpCreate:0,summary:0}};const imagePreviewState={chatRef:'',messageRef:'',zoom:1,panX:0,panY:0,drag:null,pointers:new Map(),pinchDistance:0,pinchZoom:1};let messageScrollGeneration=0;let messageScrollProgrammatic=false;let messageFollowLatest=true;let messageResizeObserver=null;const messageNodeByRef=new Map();const composerDraftByChat=new Map();let noteSaveId=0;let noteEditVersion=0;let composerDraftVersion=0;let notePreviewId=0;let noteCandidate=null;let notePreviewAbort=null;
  let apiBase='/api/chat/sessions/'+encodeURIComponent(session);const iconSpark='<svg aria-hidden="true" class="icon" viewBox="0 0 24 24"><path d="m12 3 1.3 4.2L17 9l-3.7 1.8L12 15l-1.3-4.2L7 9l3.7-1.8Z"/><path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7Z"/></svg>';
  function applyTheme(value){const theme=['daylight','night'].includes(value)?value:'daylight';document.documentElement.dataset.theme=theme;$('themeSelect').value=theme;localStorage.setItem('waha-panel-theme',theme)}
  function dismissToast(node){if(!node?.isConnected)return;node.classList.add('closing');setTimeout(()=>node.remove(),matchMedia('(prefers-reduced-motion: reduce)').matches?130:220)}
  function toast(message,error=false){const node=document.createElement('div');node.className='toast'+(error?' error':'');node.textContent=String(message||'操作完成');$('toastRegion').append(node);setTimeout(()=>dismissToast(node),4200)}
  async function request(url,options={}){const headers=new Headers(options.headers||{});if(options.mutate)headers.set('X-CSRF-Token',state.csrf);if(options.json!==undefined){headers.set('Content-Type','application/json');options.body=JSON.stringify(options.json)}const response=await fetch(url,{...options,headers,credentials:'same-origin',cache:'no-store'});const type=response.headers.get('content-type')||'';let data;if(type.includes('json'))data=await response.json();else data=await response.blob();if(!response.ok){const error=new Error(data&&data.message?data.message:'请求失败（'+response.status+'）');error.code=data&&data.code;error.status=response.status;throw error}return data}
  function initials(value){const text=String(value||'?').trim();return Array.from(text)[0]?.toUpperCase()||'?'}function formatTime(value){if(!value)return '';const number=Number(value);return new Date(number*(number<1e12?1000:1)).toLocaleString([], {month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})}
  function setAvatar(node,item){const rawUrl=String(item?.avatar_url||'');const avatarUrl=rawUrl.startsWith('/api/chat/sessions/')?rawUrl:'';const fallback=initials(item?.name||item?.display_id);const currentImage=node.querySelector('img');const sameUrl=node.dataset.avatarUrl===avatarUrl;const sameFallback=node.dataset.avatarFallback===fallback;if(sameUrl&&sameFallback&&((avatarUrl&&(currentImage||node.dataset.avatarFailed==='1'))||(!avatarUrl&&!currentImage)))return;if(!sameUrl)node.dataset.avatarFailed='';node.dataset.avatarUrl=avatarUrl;node.dataset.avatarFallback=fallback;if(!avatarUrl){node.replaceChildren();node.textContent=fallback;return}if(node.dataset.avatarFailed==='1'){node.replaceChildren();node.textContent=fallback;return}if(currentImage?.dataset.avatarUrl===avatarUrl)return;const image=document.createElement('img');image.alt='';image.loading='lazy';image.dataset.avatarUrl=avatarUrl;image.src=avatarUrl;image.addEventListener('error',()=>{if(node.dataset.avatarUrl!==avatarUrl)return;node.dataset.avatarFailed='1';node.replaceChildren();node.textContent=fallback});node.replaceChildren(image)}
  function clear(node){node.replaceChildren()}function element(tag,className,text){const node=document.createElement(tag);if(className)node.className=className;if(text!==undefined)node.textContent=String(text);return node}
  function setTopStatus(id,tone,label){const node=$(id);node.className='top-status'+(tone?' '+tone:'');node.querySelector('.status-label').textContent=label}
  function setSessionStatus(){setTopStatus('sessionStatus',state.connected?'good':'bad',state.connected?'WAHA 已连接':'WAHA 未连接')}
  function setRealtimeStatus(mode){if(mode==='live')setTopStatus('realtimeStatus','good','实时更新');else if(mode==='degraded')setTopStatus('realtimeStatus','warn','15 秒刷新');else setTopStatus('realtimeStatus','','实时更新连接中')}
  function syncSessionLinks(){const encoded=encodeURIComponent(session);document.querySelectorAll('[data-session-path]').forEach(link=>{link.href='/sessions/'+encoded+'/'+link.dataset.sessionPath});document.querySelectorAll('[data-session-query]').forEach(link=>{link.href='/settings?session='+encoded})}
  function providerLabel(value){return value==='ai_model'?'AI 模型':'阿里云专业版'}
  function setTranslationServiceStatus(data,error=false){
    state.aliyunConfigured=Boolean(!error&&data?.access_key_id_configured&&data?.access_key_secret_configured);
    if(state.translationProvider!=='aliyun_professional')return;
    if(error)setTopStatus('translationServiceStatus','bad','机器翻译异常');
    else if(!state.aliyunConfigured)setTopStatus('translationServiceStatus','warn','机器翻译未配置');
    else if(data.last_test_status==='failed')setTopStatus('translationServiceStatus','bad','机器翻译测试失败');
    else setTopStatus('translationServiceStatus','good','机器翻译已配置');
  }
  function setAssistantServiceStatus(data){state.translationConfigured=Boolean(data?.base_url&&data?.model&&data?.api_key_configured)}
  function sessionTone(value){return ['WORKING','CONNECTED'].includes(value)?'good':['STARTING','AUTHENTICATING','SCAN_QR_CODE'].includes(value)?'warn':'bad'}
  function sessionStateLabel(value){return ['WORKING','CONNECTED'].includes(value)?'已连接':['STARTING','AUTHENTICATING','SCAN_QR_CODE'].includes(value)?'连接中':'未连接'}
  function renderSessionSwitcher(){
    const root=$('sessionSwitcher');if(!root)return;root.replaceChildren();
    for(const item of state.sessions){
      const name=item.name||item.session_name;const unread=Number(item.unread?.unread_count||0);
      const button=element('button','session-switcher-button'+(name===session?' selected':''));
      button.type='button';button.dataset.session=name;button.setAttribute('role','option');button.setAttribute('aria-selected',String(name===session));
      const dot=element('span','session-switcher-dot '+sessionTone(item.state));dot.setAttribute('aria-hidden','true');
      const copy=element('span','session-switcher-copy');copy.append(element('span','session-switcher-name',item.display_name||name),element('span','session-switcher-tech',name+' · '+sessionStateLabel(item.state)));
      const badge=element('span','session-switcher-unread'+(unread?' visible':''),unread>99?'99+':unread);if(unread)badge.setAttribute('aria-label',unread+' 条未读消息');
      button.append(dot,copy,badge);button.onclick=()=>switchSession(name);root.append(button);
    }
  }
  async function loadSessionChoices(){
    const data=await request('/api/sessions');const items=data.sessions||data.items||[];state.sessions=items;renderSessionSwitcher();
    const select=$('sessionSelect');select.replaceChildren();
    for(const item of items){const option=document.createElement('option');option.value=item.name||item.session_name;option.textContent=(item.display_name||item.name||item.session_name)+' / '+(item.name||item.session_name);select.append(option)}
    select.value=session;
    if(!select.dataset.bound){select.dataset.bound='1';select.addEventListener('change',()=>switchSession(select.value))}
  }
  async function switchSession(next){
    next=String(next||'').trim();if(!next||next===session)return;
    const generation=++state.requestGeneration;state.eventSource?.close();state.eventSource=null;state.globalEventSource?.close();state.globalEventSource=null;stopPolling();
    session=next;apiBase='/api/chat/sessions/'+encodeURIComponent(session);document.body.dataset.session=session;state.connected=false;syncSessionLinks();
    const url=new URL(location.href);url.pathname='/sessions/'+encodeURIComponent(session)+'/chats';url.searchParams.delete('chat');history.replaceState(null,'',url);
    state.selected=null;state.chats=[];state.messages=[];state.messageCache.clear();state.chatOffset=0;state.chatLoadedLimit=30;state.chatHasMore=false;state.messageOffset=0;state.messageHasMore=false;state.messageRequestId++;state.messageAbort?.abort();state.eventId=-1;state.eventFailures=0;state.globalEventId=-1;state.overviewBaselineAt=undefined;state.overviewIncoming=new Map();state.incomingSeen=new Set();state.loadedReadPosition=null;state.ackedReadPositions=new Map();state.pendingReadPositions=new Map();
    setMobileView('list');$('sessionLabel').textContent='切换中 · '+session;setSessionStatus();setRealtimeStatus('connecting');renderSessionSwitcher();
    try{
      const detail=await request('/api/sessions/'+encodeURIComponent(session));if(generation!==state.requestGeneration)return;
      state.connected=Boolean(detail.connected);setSessionStatus();$('sessionLabel').textContent=(detail.display_name||session)+' / '+session;
      await Promise.all([loadSessionChoices(),loadChats({resetScroll:true}),loadTranslationPreferences().catch(()=>{}),loadAliyunTranslationSettings().catch(()=>{}),loadTranslationSettings().catch(()=>{})]);
      if(generation!==state.requestGeneration)return;
      connectEvents();connectGlobalEvents();toast('已切换到 '+(detail.display_name||session));
    }catch(error){if(generation!==state.requestGeneration)return;setSessionStatus();setRealtimeStatus('degraded');renderListError(error.message);toast(error.message,true)}
  }
  async function initialize(){
    applyTheme(localStorage.getItem('waha-panel-theme')||'daylight');
    syncSessionLinks();
    setRealtimeStatus('connecting');
    try{
      const security=await request('/api/security/csrf');
      state.csrf=security.csrf_token;
      const detail=await request('/api/sessions/'+encodeURIComponent(session));
      state.connected=Boolean(detail.connected);
      setSessionStatus();
      $('sessionLabel').textContent=(detail.display_name||session)+' / '+session;
      state.eventId=-1;state.globalEventId=-1;
      connectEvents();
      connectGlobalEvents();
      await Promise.all([loadSessionChoices(),loadChats(),loadTranslationPreferences().catch(()=>{}),loadAliyunTranslationSettings().catch(()=>{}),loadTranslationSettings().catch(()=>{})]);
    }catch(error){
      if(error.name==='AbortError')return;
      setSessionStatus();setRealtimeStatus('degraded');startPolling();renderListError(error.message);toast(error.message,true);
    }
  }
  function renderListError(message){clear($('chatList'));const box=element('div','error-state');const inner=element('div');inner.append(element('strong','', '聊天读取失败'),element('div','',message));const retry=element('button','','重试');retry.type='button';retry.addEventListener('click',loadChats);inner.append(retry);box.append(inner);$('chatList').append(box)}
  async function loadChats(options={}){
    const generation=state.requestGeneration;const append=Boolean(options.append);
    if(state.chatLoading){
      if(!append){
        const queued=state.chatReloadQueued;
        state.chatReloadQueued={...queued,...options,preserveLoaded:!queued?.resetScroll&&!options.resetScroll,notifyIncoming:Boolean(queued?.notifyIncoming||options.notifyIncoming)};
      }
      return;
    }
    state.chatLoading=true;
    try{
      if(!append&&!options.preserveLoaded){state.chatOffset=0;state.chatLoadedLimit=30;}
      const search=$('chatSearch').value.trim();
      const unreadOnly=state.unreadOnly;
      const limit=append?30:Math.max(30,Number(state.chatLoadedLimit)||30);
      const offset=append?state.chatOffset:0;
      const fetchPage=async(pageLimit,pageOffset)=>{const query=new URLSearchParams({limit:String(pageLimit),offset:String(pageOffset)});if(search)query.set('search',search);if(unreadOnly)query.set('unread_only','true');return request(apiBase+'/overview?'+query)};
      let data;
      if(!append&&limit>100){
        const items=[];let pageOffset=offset;let remaining=limit;let hasMore=false;let nextOffset=offset;
        while(remaining>0){
          const page=await fetchPage(Math.min(100,remaining),pageOffset);
          const pageItems=page.items||[];
          items.push(...pageItems);
          nextOffset=Number(page.next_offset??(pageOffset+pageItems.length));
          const consumed=nextOffset-pageOffset;
          hasMore=Boolean(page.has_more&&consumed>0);
          if(!hasMore)break;
          pageOffset=nextOffset;
          remaining-=consumed;
        }
        data={items,next_offset:nextOffset,has_more:hasMore};
      }else data=await fetchPage(limit,offset);
      if(generation!==state.requestGeneration)return;
      const incoming=data.items||[];
      if(unreadOnly!==state.unreadOnly||search!==$('chatSearch').value.trim())return;
      observeChatIncoming(incoming, Boolean(options.notifyIncoming));
      if(append){const merged=new Map(state.chats.map(item=>[item.chat_ref,item]));for(const item of incoming)merged.set(item.chat_ref,item);state.chats=Array.from(merged.values());state.chatLoadedLimit=Math.max(30,state.chatLoadedLimit+30)}else state.chats=incoming;
      state.chatOffset=Number(data.next_offset??(offset+incoming.length));
      state.chatHasMore=Boolean(data.has_more);
      $('chatCount').textContent=String(state.chats.length);$('navChatCount').textContent=String(state.chats.length);
      const unreadChats=state.chats.filter(item=>item.unread_count>0).length;
      $('unreadFilter').textContent=unreadChats?`只看未读 · ${unreadChats}`:'只看未读';
      renderChats(Boolean(options.resetScroll));
      const wanted=new URLSearchParams(location.search).get('chat');
      let target=state.chats.find(item=>item.chat_ref===wanted)||(state.selected&&state.chats.find(item=>item.display_id===state.selected.display_id));
      if(!target&&wanted&&!state.selected)target={chat_ref:wanted,name:'已恢复的聊天',display_id:'安全引用',takeover_state:'AI_ELIGIBLE'};
      if(target&&(!state.selected||target.chat_ref!==state.selected.chat_ref))await selectChat(target,false);
      else if(target&&state.selected){state.selected={...state.selected,...target};renderChats();renderConversationIdentity(state.selected)}
    }catch(error){if(error.name!=='AbortError'){if(!append)renderListError(error.message);else toast(error.message,true)}}
    finally{
      state.chatLoading=false;
      const queued=state.chatReloadQueued;
      if(queued){state.chatReloadQueued=false;loadChats(queued).catch(()=>{})}
    }
  }
  function rememberIncoming(reference){
    if(!reference)return false;
    const seen=state.incomingSeen??=new Set();
    if(seen.has(reference))return false;
    seen.add(reference);
    if(seen.size>500)seen.delete(seen.values().next().value);
    return true;
  }
  function announceIncoming(chatRef,item){
    if(document.hidden)return;
    if(state.selected?.chat_ref===chatRef&&isConversationVisible()&&messageFollowLatest)return;
    toast(item?'收到 '+displayName(item)+' 的新消息':'收到新消息');
  }
  function observeChatIncoming(items,notify){
    const first=state.overviewBaselineAt===undefined;
    state.overviewBaselineAt??=Date.now();
    const previous=state.overviewIncoming??=new Map();
    for(const item of items){
      const reference=item.last_incoming_ref;
      if(!reference)continue;
      const last=previous.get(item.chat_ref);
      previous.set(item.chat_ref,reference);
      if(last===reference||!rememberIncoming(reference))continue;
      const arrivedSinceBaseline=Number(item.last_incoming_timestamp||0)*1000+999>=state.overviewBaselineAt;
      if(notify&&!first&&item.unread_count>0&&(last||arrivedSinceBaseline)){
        announceIncoming(item.chat_ref,item);
      }
    }
  }
  function setActiveChat(chatRef){document.querySelectorAll('#chatList .chat-item').forEach(button=>{const active=button.dataset.ref===chatRef;button.classList.toggle('active',active);if(active)button.setAttribute('aria-current','true');else button.removeAttribute('aria-current')})}
  function displayName(item){return item && (item.note || item.name || item.display_id) || '未知客户'}
    function renderLabelChips(item){const row=element('div','chat-labels');const labels=Array.isArray(item?.labels)?item.labels.slice(0, 4):[];for(const entry of labels){const source=entry?.source==='manual'?'manual':entry?.source==='system'?'system':'ai';row.append(element('span','chat-label '+source,entry?.label||''))}const overflow=Math.max(0,Number(item?.label_overflow)||0);if(overflow)row.append(element('span','chat-label overflow','+'+overflow));return row}
  function renderCustomerDetails(item){
    const values={name:item?displayName(item):'请选择聊天',identifier:item?(item.display_id||'安全引用'):'从左侧列表选择客户',kind:item?(item.is_group?'群聊':'客户'):'—',reply:!item?'—':!state.connected?'会话未连接':item.takeover_state==='HUMAN_TAKEOVER'?'人工接管中':'AI 可回复',translation:item?(translationIsEnabled()?'已开启':'已关闭'):'—',note:item?(item.note||'暂无备注'):'暂无备注'};
    document.querySelectorAll('[data-customer-field]').forEach(node=>{node.textContent=values[node.dataset.customerField]??'—'});
    document.querySelectorAll('[data-customer-labels]').forEach(node=>{node.replaceChildren();const chips=renderLabelChips(item);if(chips.childElementCount)node.append(...chips.children);else node.textContent='暂无标签'});
    setAvatar($('inspectorAvatar'),item||{});$('customerInspector').dataset.empty=String(!item);
    ['noteButton','labelButton','summaryButton','followUpButton'].forEach(id=>{$(id).disabled=!item});
    document.querySelectorAll('[data-inspector-action]').forEach(button=>{button.disabled=!item&&button.dataset.inspectorAction!=='openAssistantSettings'});
  }
  function renderConversationIdentity(item){if(!item){renderCustomerDetails(null);return}$('conversationName').textContent=displayName(item);$('conversationMeta').textContent=item.note?'备注：'+item.note:item.display_id;const labels=$('conversationLabels');labels.replaceChildren();const compact=renderLabelChips(item);for(const child of [...compact.children])labels.append(child);setAvatar($('conversationAvatar'),item);renderCustomerDetails(item)}
   function syncCompactLabels(){if(!state.selected)return;const all=[...(state.labels.manual||[]).map(item=>({id:item.id,source:'manual',label:item.label})),...(state.labels.ai||[]).map(item=>({id:item.id,source:'ai',label:item.label})),...(state.labels.system||[]).map(item=>({id:item.id,source:'system',label:item.label}))];syncSelectedMetadata({labels:all.slice(0, 4),label_overflow:Math.max(0,all.length-4)})}
  function updateChatButton(button,item){const active=state.selected?.chat_ref===item.chat_ref;button.className='chat-item'+(active?' active':'');button.type='button';button.dataset.ref=item.chat_ref;button.setAttribute('aria-label','打开与 '+displayName(item)+' 的聊天');if(active)button.setAttribute('aria-current','true');else button.removeAttribute('aria-current');const avatar=button.querySelector('.avatar')||element('div','avatar');setAvatar(avatar,item);const main=element('div','chat-main');const nameLine=element('div','chat-name-line');nameLine.append(element('div','chat-name',displayName(item)));if(item.is_group)nameLine.append(element('span','kind-pill','群聊'));if(item.takeover_state==='HUMAN_TAKEOVER')nameLine.append(element('span','takeover-dot'));const secondary=(Array.isArray(item.labels)&&item.labels.length)||item.label_overflow?renderLabelChips(item):element('div','chat-id',item.display_id);main.append(nameLine,secondary,element('div','chat-preview',item.last_message||'暂无文字消息'));const meta=element('div','chat-meta');meta.append(element('span','',formatTime(item.timestamp)));if(item.unread_count)meta.append(element('span','unread',item.unread_count));button.replaceChildren(avatar,main,meta);button.onclick=()=>selectChat(item,true);return button}
  function setMobileView(view){
    const app=$('app');
    if(view==='conversation'){captureChatListScroll();app.classList.add('has-chat')}
    else{stopMachineTranslation();app.classList.remove('has-chat');refreshTranslationLines();requestAnimationFrame(restoreChatListScroll)}
    const next=view==='conversation'?document.querySelector('.conversation-pane'):document.querySelector('.chat-pane');
    next?.classList.add('is-entering');requestAnimationFrame(()=>next?.classList.remove('is-entering'));
  }
   function openDialogWithMotion(dialog){if(!dialog||dialog.open)return;dialog.dataset.motion='opening';dialog.showModal();requestAnimationFrame(()=>dialog.querySelector('button,input,textarea,select,[tabindex]')?.focus())}
  function closeWithMotion(dialog,restoreTarget){if(!dialog?.open||dialog.dataset.motion==='closing')return;dialog.dataset.motion='closing';let finished=false;const finish=()=>{if(finished)return;finished=true;dialog.removeEventListener('animationend',finish);dialog.close();delete dialog.dataset.motion;restoreTarget?.focus()};dialog.addEventListener('animationend',finish,{once:true});setTimeout(finish,matchMedia('(prefers-reduced-motion: reduce)').matches?140:220)}
  function applyImagePreviewTransform(){const image=$('imagePreviewImage');if(!image)return;image.style.transform=`translate3d(${imagePreviewState.panX}px,${imagePreviewState.panY}px,0) scale(${imagePreviewState.zoom})`}
  function resetImagePreviewTransform(){imagePreviewState.zoom=1;imagePreviewState.panX=0;imagePreviewState.panY=0;imagePreviewState.drag=null;imagePreviewState.pointers.clear();imagePreviewState.pinchDistance=0;imagePreviewState.pinchZoom=1;applyImagePreviewTransform()}
  function setImagePreviewZoom(value){imagePreviewState.zoom=Math.min(4,Math.max(.5,Number(value)||1));applyImagePreviewTransform()}
  function zoomImagePreview(delta){setImagePreviewZoom(imagePreviewState.zoom+delta)}
  function openMessageImage(message,imageElement){
    if(!message||!imageElement||!state.selected)return;
    const chatRef=String(state.selected.chat_ref||'');const messageRef=String(message.message_ref||'');const source=String(imageElement.currentSrc||imageElement.src||'');
    if(!chatRef||!messageRef||!source||(!source.includes('/media?')&&!source.includes('/media&')))return;
    const preview=$('imagePreviewImage');const changed=imagePreviewState.chatRef!==chatRef||imagePreviewState.messageRef!==messageRef;
    if(changed)resetImagePreviewTransform();
    imagePreviewState.chatRef=chatRef;imagePreviewState.messageRef=messageRef;preview.src=source;preview.alt=imageElement.alt||'聊天图片';applyImagePreviewTransform();openDialogWithMotion($('imagePreviewDialog'));
  }
  function closeMessageImage(){
    const dialog=$('imagePreviewDialog');const preview=$('imagePreviewImage');resetImagePreviewTransform();imagePreviewState.chatRef='';imagePreviewState.messageRef='';preview.removeAttribute('src');preview.alt='';if(dialog?.open)closeWithMotion(dialog)
  }
  function imagePreviewPointerDown(event){if(event.pointerType==='mouse'&&event.button!==0)return;const stage=$('imagePreviewStage');stage.setPointerCapture?.(event.pointerId);imagePreviewState.pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});if(imagePreviewState.pointers.size===1)imagePreviewState.drag={pointerId:event.pointerId,x:event.clientX,y:event.clientY,panX:imagePreviewState.panX,panY:imagePreviewState.panY};else if(imagePreviewState.pointers.size===2){const points=[...imagePreviewState.pointers.values()];imagePreviewState.pinchDistance=Math.hypot(points[0].x-points[1].x,points[0].y-points[1].y);imagePreviewState.pinchZoom=imagePreviewState.zoom;imagePreviewState.drag=null}}
  function imagePreviewPointerMove(event){if(!imagePreviewState.pointers.has(event.pointerId))return;imagePreviewState.pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});if(imagePreviewState.pointers.size===2&&imagePreviewState.pinchDistance>0){const points=[...imagePreviewState.pointers.values()];const distance=Math.hypot(points[0].x-points[1].x,points[0].y-points[1].y);setImagePreviewZoom(imagePreviewState.pinchZoom*distance/imagePreviewState.pinchDistance);return}const drag=imagePreviewState.drag;if(!drag||drag.pointerId!==event.pointerId)return;imagePreviewState.panX=drag.panX+event.clientX-drag.x;imagePreviewState.panY=drag.panY+event.clientY-drag.y;applyImagePreviewTransform()}
  function imagePreviewPointerUp(event){imagePreviewState.pointers.delete(event.pointerId);if(imagePreviewState.pointers.size<2){imagePreviewState.pinchDistance=0;imagePreviewState.pinchZoom=imagePreviewState.zoom}if(imagePreviewState.drag?.pointerId===event.pointerId)imagePreviewState.drag=null}
  function imagePreviewWheel(event){if(!$('imagePreviewDialog')?.open)return;event.preventDefault();zoomImagePreview(event.deltaY<0?.25:-.25)}
  function syncSelectedMetadata(patch){if(!state.selected)return;Object.assign(state.selected,patch);const listed=state.chats.find(item=>item.chat_ref===state.selected.chat_ref);if(listed)Object.assign(listed,patch);renderChats();renderConversationIdentity(state.selected)}
  function captureChatListScroll(){
    const list=$('chatList');
    if(!list.clientHeight)return state.chatListScroll;
    const previousScrollTop=list.scrollTop;
    const bounds=list.getBoundingClientRect();
    const anchor=[...list.querySelectorAll('.chat-item')].find(node=>node.getBoundingClientRect().bottom>bounds.top);
    const anchorRef=anchor?.dataset.ref||'';
    state.chatListScroll={previousScrollTop,anchorRef,offset:anchor?anchor.getBoundingClientRect().top-bounds.top:0};
    return state.chatListScroll;
  }
  function restoreChatListScroll(snapshot=state.chatListScroll){
    const list=$('chatList');if(!snapshot||!list.clientHeight)return;
    const previousScrollTop=snapshot.previousScrollTop;
    const anchor=[...list.querySelectorAll('.chat-item')].find(node=>node.dataset.ref===snapshot.anchorRef);
    list.scrollTop=previousScrollTop;
    if(anchor)list.scrollTop+=anchor.getBoundingClientRect().top-list.getBoundingClientRect().top-snapshot.offset;
  }
  function renderChats(resetScroll=false){
    const list=$('chatList');const snapshot=resetScroll?null:captureChatListScroll();
    const more=state.chatHasMore?element('button','list-loader','加载更多聊天'):null;
    if(more){more.type='button';more.addEventListener('click',()=>loadChats({append:true}))}
    if(!state.chats.length){
      const empty=element('div','empty-state');const inner=element('div');
      inner.append(element('strong','',state.unreadOnly?'当前页没有未读聊天':'暂无聊天'),element('div','',more?'可以继续加载更多聊天。':state.unreadOnly?'新的未读消息会显示在这里。':'WAHA 返回聊天后会显示在这里。'));
      empty.append(inner);list.replaceChildren(...(more?[empty,more]:[empty]));return;
    }
    const existing=new Map([...list.querySelectorAll('.chat-item')].map(button=>[button.dataset.ref,button]));
    const fragment=document.createDocumentFragment();
    for(const item of state.chats){const button=updateChatButton(existing.get(item.chat_ref)||element('button','chat-item'),item);fragment.append(button);existing.delete(item.chat_ref)}
    if(more)fragment.append(more);
    list.replaceChildren(fragment);setActiveChat(state.selected?.chat_ref);if(!resetScroll)restoreChatListScroll(snapshot);
  }
  function setComposerButtons(){const available=Boolean(state.selected&&state.connected);const busy=state.loading||state.composeLoading;$('composerInput').disabled=!available||state.composeLoading;$('sendButton').disabled=!available||busy;$('composeAssistButton').disabled=!available||busy}
  function clearComposeAssist(){state.composeOriginal='';state.composeOriginalChatRef='';$('composeAssistBar').hidden=true;$('composeAssistLabel').textContent=''}
  async function selectChat(item,push=true){const previous=state.selected?.chat_ref;if(previous!==item.chat_ref){closeMessageImage();resetNoteWork();if(previous)captureComposerDraft();removeImage();const draft=composerDraftByChat.get(item.chat_ref);$('composerInput').value=draft?.text||'';if(draft?.image)setImageFile(draft.image);autoGrow();stopMachineTranslation();state.requestGeneration++;resetEngagementPending();state.messageRequestId++;state.messageAbort?.abort();state.messageAbort=null;state.messageLoading=false;state.messageLoadingChatRef='';state.messageReloadQueued=false;state.messageHasNew=false;showLatestMessageNotice(false);state.composeRequestId++;state.composeAbort?.abort();state.composeAbort=null;state.composeLoading=false;state.labels={manual:[],ai:[],system:[]};state.summary=null;state.followUps=[];messageNodeByRef.clear()}state.selected=item;messageFollowLatest=true;setTranslationToggle();state.suggestionCard=null;state.suggestionChatRef=null;state.suggestionMessageRef=null;clearComposeAssist();state.messageOffset=0;state.messageHasMore=false;setMobileView('conversation');renderConversationIdentity(item);setComposerButtons();if(!state.connected)setComposerNotice('当前 WAHA 会话未连接，暂时不能发送。',true);else setComposerNotice('人工发送会暂停该客户的 AI 自动回复。');if(push){const url=new URL(location.href);url.searchParams.set('chat',item.chat_ref);history.replaceState(null,'',url)}setActiveChat(item.chat_ref);const cached=state.messageCache.get(item.chat_ref);if(cached){state.messages=cached.messages.slice();state.messageOffset=cached.offset;state.messageHasMore=cached.hasMore;setTakeover(cached.takeover?.state||item.takeover_state);renderMessages();requestAnimationFrame(()=>scrollToBottom())}else{state.messages=[];renderMessageSkeleton()}await Promise.all([loadMessages({background:Boolean(cached),open:true}),loadNote(item),loadLabels(),loadSummary(),loadFollowUps()])}
  function setTakeover(value){
    const human=value==='HUMAN_TAKEOVER';if(state.selected)state.selected.takeover_state=value;
    $('takeoverPill').className='state-pill breathing-toggle'+(human?' human':'');$('takeoverPill').lastElementChild.textContent=human?'人工接管中':'AI 可回复';
    $('takeoverButton').hidden=human;$('resumeButton').hidden=!human;
    $('takeoverButton').setAttribute('aria-pressed','false');$('resumeButton').setAttribute('aria-pressed','true');
    renderCustomerDetails(state.selected);
  }
  function setMessageLoading(active,initial=false){const area=$('messageArea');area.setAttribute('aria-busy',String(Boolean(active)));$('messageLoading').hidden=!active;if(active)$('messageLoading').lastElementChild.textContent=initial?'正在读取消息…':'正在更新消息…'}
  function setMessageScrollTop(value){ensureMessageScrollTracking();const area=$('messageArea');messageScrollProgrammatic=true;area.scrollTop=value;requestAnimationFrame(()=>{messageScrollProgrammatic=false})}
  function scrollToBottom(){messageFollowLatest=true;const area=$('messageArea');setMessageScrollTop(area.scrollHeight);showLatestMessageNotice(false);acknowledgeLoadedMessages()}
  function showLatestMessage(){scrollToBottom()}
  async function loadNote(item){try{const data=await request(apiBase+'/note?'+new URLSearchParams({chat_ref:item.chat_ref}));item.note=data.note||'';if(state.selected?.chat_ref===item.chat_ref){syncSelectedMetadata({note:item.note})}}catch(error){toast('读取备注失败：'+error.message,true)}}
  function resetNoteWork(){noteSaveId++;notePreviewId++;noteCandidate=null;notePreviewAbort?.abort();notePreviewAbort=null;$('notePreview').hidden=true;$('notePreviewText').textContent='';$('normalizeNote').disabled=false;$('saveNote').disabled=false}
  async function saveNote(event){event.preventDefault();if(!state.selected)return;const source=$('noteInput').value;if(!isInternalChinese(source,'note')){$('noteStatus').textContent='请使用中文叙述备注，可先转换为中文并预览。';return}const requested=state.selected.chat_ref;const generation=state.requestGeneration;const token=++noteSaveId;const editVersion=noteEditVersion;const button=$('saveNote');button.disabled=true;$('noteStatus').textContent='';try{const result=await request(apiBase+'/note',{method:'POST',mutate:true,json:{chat_ref:requested,note:source}});if(!engagementIsCurrent(requested,generation)||token!==noteSaveId)return;syncSelectedMetadata({note:result.note||''});if(noteEditVersion!==editVersion||$('noteInput').value!==source){$('noteStatus').textContent='此前版本已保存，当前编辑仍未保存。';return}closeWithMotion($('noteDialog'),null);toast('客户备注已保存')}catch(error){if(engagementIsCurrent(requested,generation)&&token===noteSaveId)$('noteStatus').textContent=error.message}finally{if(token===noteSaveId)button.disabled=false}}
  async function normalizeNotePreview(){if(!state.selected)return;const source=$('noteInput').value;if(!source.trim()){$('noteStatus').textContent='请先填写需要转换的备注';return}const requested=state.selected.chat_ref;const generation=state.requestGeneration;const token=++notePreviewId;notePreviewAbort?.abort();const controller=new AbortController();notePreviewAbort=controller;$('normalizeNote').disabled=true;$('noteStatus').textContent='正在生成中文候选…';try{const data=await request(apiBase+'/notes/normalize',{method:'POST',mutate:true,json:{chat_ref:requested,text:source},signal:controller.signal});if(!engagementIsCurrent(requested,generation)||token!==notePreviewId||$('noteInput').value!==source)return;noteCandidate={text:data.note_zh,chat_ref:requested,source};$('notePreviewText').textContent=noteCandidate.text;$('notePreview').hidden=false;$('noteStatus').textContent='请核对事实、姓名、数字和链接，再采用候选。'}catch(error){if(error.name!=='AbortError'&&token===notePreviewId&&engagementIsCurrent(requested,generation))$('noteStatus').textContent=error.message}finally{if(token===notePreviewId){$('normalizeNote').disabled=false;notePreviewAbort=null}}}
  function useNotePreview(){if(!noteCandidate||state.selected?.chat_ref!==noteCandidate.chat_ref||$('noteInput').value!==noteCandidate.source)return;$('noteInput').value=noteCandidate.text;noteEditVersion++;noteCandidate=null;$('notePreview').hidden=true;$('noteStatus').textContent='已采用候选，点击保存备注后生效。'}
  function engagementQuery(chatRef=state.selected?.chat_ref){return new URLSearchParams({chat_ref:chatRef})}
  function engagementIsCurrent(requestedChatRef,requestGeneration){return state.selected?.chat_ref===requestedChatRef&&state.requestGeneration===requestGeneration}
  function resetEngagementPending(){state.pendingActions.label=0;state.pendingActions.followUpCreate=0;state.pendingActions.summary=0;$('saveManualLabel').disabled=false;$('createFollowUp').disabled=false;$('generateSummary').disabled=false}
  function setFormStatus(id,message,error=false){const node=$(id);node.textContent=String(message||'');node.className='form-status'+(error?' error':'')}
   function renderLabels(){const manual=$('manualLabels');const ai=$('aiLabels');const system=$('systemLabels');manual.replaceChildren();ai.replaceChildren();system.replaceChildren();for(const item of state.labels.manual||[]){const row=element('div','label-row manual');row.append(element('span','',item.label));const actions=element('div','label-actions');const edit=element('button','','编辑');edit.type='button';edit.addEventListener('click',()=>editManualLabel(item));const remove=element('button','danger','删除');remove.type='button';remove.addEventListener('click',()=>deleteManualLabel(item));actions.append(edit,remove);row.append(actions);manual.append(row)}for(const item of state.labels.ai||[]){const row=element('div','label-row ai');row.append(element('span','',item.label),element('span','kind-pill','AI'));if(!isInternalChinese(item.label,'label'))row.append(element('span','kind-pill language-review','待中文化'));ai.append(row)}for(const item of state.labels.system||[]){const row=element('div','label-row system');row.append(element('span','',item.label),element('span','kind-pill','系统（只读）'));system.append(row)}if(!manual.childElementCount)manual.append(element('div','dialog-note','暂无手动标签'));if(!ai.childElementCount)ai.append(element('div','dialog-note','暂无 AI 标签'));if(!system.childElementCount)system.append(element('div','dialog-note','暂无系统标签'))}
   async function loadLabels(){if(!state.selected)return;const requested=state.selected.chat_ref;try{const data=await request(apiBase+'/labels?'+engagementQuery());if(state.selected?.chat_ref!==requested)return;state.labels={manual:Array.isArray(data.manual)?data.manual:[],ai:Array.isArray(data.ai)?data.ai:[],system:Array.isArray(data.system)?data.system:[]};renderLabels();syncCompactLabels()}catch(error){if(state.selected?.chat_ref===requested)setFormStatus('labelStatus','标签读取失败：'+error.message,true)}}
  async function saveManualLabel(event){event?.preventDefault();if(!state.selected)return;const requestedChatRef=state.selected.chat_ref;const requestGeneration=state.requestGeneration;const requestToken=++state.engagementRequestId;state.pendingActions.label=requestToken;const input=$('manualLabelInput');const label=input.value.trim();if(!label){state.pendingActions.label=0;setFormStatus('labelStatus','请输入标签',true);return}const button=$('saveManualLabel');button.disabled=true;setFormStatus('labelStatus','保存中…');try{const data=await request(apiBase+'/labels',{method:'POST',mutate:true,json:{chat_ref:requestedChatRef,label,source:'MANUAL'}});if(!engagementIsCurrent(requestedChatRef,requestGeneration))return;state.labels={manual:Array.isArray(data.manual)?data.manual:state.labels.manual,ai:Array.isArray(data.ai)?data.ai:state.labels.ai,system:Array.isArray(data.system)?data.system:state.labels.system};input.value='';renderLabels();syncCompactLabels();setFormStatus('labelStatus','标签已保存',false)}catch(error){if(engagementIsCurrent(requestedChatRef,requestGeneration))setFormStatus('labelStatus',error.message,true)}finally{if(state.pendingActions.label===requestToken){state.pendingActions.label=0;button.disabled=false}}}
  async function editManualLabel(item){if(!state.selected)return;const requestedChatRef=state.selected.chat_ref;const requestGeneration=state.requestGeneration;const label=window.prompt('编辑手动标签',item.label);if(label===null||!engagementIsCurrent(requestedChatRef,requestGeneration))return;const next=label.trim();if(!next){setFormStatus('labelStatus','标签不能为空',true);return}try{const data=await request(apiBase+'/labels/'+encodeURIComponent(String(item.id)),{method:'PUT',mutate:true,json:{chat_ref:requestedChatRef,label:next,source:'MANUAL'}});if(!engagementIsCurrent(requestedChatRef,requestGeneration))return;state.labels={manual:Array.isArray(data.manual)?data.manual:state.labels.manual,ai:Array.isArray(data.ai)?data.ai:state.labels.ai,system:Array.isArray(data.system)?data.system:state.labels.system};renderLabels();syncCompactLabels()}catch(error){if(engagementIsCurrent(requestedChatRef,requestGeneration))setFormStatus('labelStatus',error.message,true)}}
  async function deleteManualLabel(item){if(!state.selected||!window.confirm('删除此手动标签？'))return;const requestedChatRef=state.selected.chat_ref;const requestGeneration=state.requestGeneration;try{const data=await request(apiBase+'/labels/'+encodeURIComponent(String(item.id))+'?'+engagementQuery(requestedChatRef),{method:'DELETE',mutate:true,json:{chat_ref:requestedChatRef,source:'MANUAL'}});if(!engagementIsCurrent(requestedChatRef,requestGeneration))return;state.labels={manual:Array.isArray(data.manual)?data.manual:state.labels.manual,ai:Array.isArray(data.ai)?data.ai:state.labels.ai,system:Array.isArray(data.system)?data.system:state.labels.system};renderLabels();syncCompactLabels()}catch(error){if(engagementIsCurrent(requestedChatRef,requestGeneration))setFormStatus('labelStatus',error.message,true)}}
  function renderSummary(){const wrap=$('summaryFields');wrap.replaceChildren();const summary=state.summary;if(!summary){wrap.append(element('div','dialog-note','暂无当前总结'));return}for(const field of [['summary','摘要'],['customer_need','客户需求'],['intent','意向'],['confirmed_items','已确认事项'],['unresolved_items','未解决事项'],['next_action','下一步行动']]){const box=element('div','summary-field');box.append(element('div','summary-field-label',field[1]),element('div','summary-field-value',summary[field[0]]||'—'));if(summary[field[0]]&&!isInternalChinese(summary[field[0]],'summary'))box.append(element('span','kind-pill language-review','历史内容待中文化'));wrap.append(box)}if(summary.updated_at)wrap.append(element('div','summary-generated','生成时间：'+formatTime(summary.updated_at)))}
  async function loadSummary(){if(!state.selected)return;const requested=state.selected.chat_ref;try{const data=await request(apiBase+'/summary?'+engagementQuery());if(state.selected?.chat_ref!==requested)return;state.summary=data&&typeof data==='object'?data:null;renderSummary()}catch(error){if(state.selected?.chat_ref===requested)setFormStatus('summaryStatus','总结读取失败：'+error.message,true)}}
  async function generateSummary(){if(!state.selected)return;const requested=state.selected.chat_ref;const requestGeneration=state.requestGeneration;const requestToken=++state.engagementRequestId;state.pendingActions.summary=requestToken;const button=$('generateSummary');button.disabled=true;setFormStatus('summaryStatus','正在生成当前总结…');const previous=state.summary;try{const data=await request(apiBase+'/summary',{method:'POST',mutate:true,json:{chat_ref:requested}});if(!engagementIsCurrent(requested,requestGeneration))return;state.summary=data&&typeof data==='object'?data:null;renderSummary();loadLabels().catch(()=>{});setFormStatus('summaryStatus','当前总结已更新')}catch(error){if(engagementIsCurrent(requested,requestGeneration)){state.summary=previous;renderSummary();setFormStatus('summaryStatus',error.message+'，可重试',true)}}finally{if(state.pendingActions.summary===requestToken){state.pendingActions.summary=0;button.disabled=false}}}
  function renderFollowUps(){const wrap=$('followUpTasks');wrap.replaceChildren();for(const task of state.followUps||[]){const row=element('div','follow-up-row');row.setAttribute('data-task-id',String(task.id));const details=element('div');details.append(element('div','',String(task.delay_code||'')+' · '+String(task.mode||'')),element('div','dialog-note',String(task.state||'PENDING')));row.append(details);if(task.state==='PENDING'){const cancel=element('button','danger','取消');cancel.type='button';cancel.setAttribute('data-task-id',String(task.id));cancel.addEventListener('click',()=>cancelFollowUp(task,cancel));row.append(cancel)}wrap.append(row)}if(!wrap.childElementCount)wrap.append(element('div','dialog-note','暂无跟进任务'))}
  async function loadFollowUps(){if(!state.selected)return;const requested=state.selected.chat_ref;try{const data=await request(apiBase+'/follow-ups?'+engagementQuery());if(state.selected?.chat_ref!==requested)return;state.followUps=Array.isArray(data.items)?data.items:[];renderFollowUps()}catch(error){if(state.selected?.chat_ref===requested)setFormStatus('followUpStatus','跟进状态读取失败：'+error.message,true)}}
  const followUpDelayOptions=[{code:'1h',label:'1 小时'},{code:'2h',label:'2 小时'},{code:'3h',label:'3 小时'},{code:'6h',label:'6 小时'},{code:'12h',label:'12 小时'},{code:'24h',label:'24 小时'},{code:'3d',label:'3 天'},{code:'7d',label:'7 天'},{code:'15d',label:'15 天'}];
  function renderFollowUpDelay(value){const input=$('followUpDelay');const output=$('followUpDelayValue');const index=Math.max(0,Math.min(followUpDelayOptions.length-1,Number(value)||0));input.value=String(index);output.value=followUpDelayOptions[index].label;output.textContent=followUpDelayOptions[index].label;input.setAttribute('aria-valuetext',followUpDelayOptions[index].label);return followUpDelayOptions[index].code}
  function followUpDelayCode(){return followUpDelayOptions[Math.max(0,Math.min(followUpDelayOptions.length-1,Number($('followUpDelay').value)||0))].code}
  async function createFollowUp(event){event?.preventDefault();if(!state.selected)return;const requestedChatRef=state.selected.chat_ref;const requestGeneration=state.requestGeneration;const requestToken=++state.engagementRequestId;state.pendingActions.followUpCreate=requestToken;const button=$('createFollowUp');const mode=document.querySelector('input[name="followUpMode"]:checked')?.value||'AI';const fixedCopy=$('fixedCopy').value.trim();if(mode==='FIXED'&&!fixedCopy){state.pendingActions.followUpCreate=0;setFormStatus('followUpStatus','请输入固定文案',true);return}button.disabled=true;setFormStatus('followUpStatus','创建中…');try{const data=await request(apiBase+'/follow-ups',{method:'POST',mutate:true,json:{chat_ref:requestedChatRef,delay_code:followUpDelayCode(),mode,fixed_copy:fixedCopy}});if(!engagementIsCurrent(requestedChatRef,requestGeneration))return;state.followUps=[data,...state.followUps];renderFollowUps();setFormStatus('followUpStatus','跟进任务已创建')}catch(error){if(engagementIsCurrent(requestedChatRef,requestGeneration))setFormStatus('followUpStatus',error.message,true)}finally{if(state.pendingActions.followUpCreate===requestToken){state.pendingActions.followUpCreate=0;button.disabled=false}}}
  async function cancelFollowUp(task,button){if(!state.selected)return;const requestedChatRef=state.selected.chat_ref;const requestGeneration=state.requestGeneration;if(button)button.disabled=true;try{const data=await request(apiBase+'/follow-ups/'+encodeURIComponent(String(task.id))+'/cancel',{method:'POST',mutate:true,json:{}});if(!engagementIsCurrent(requestedChatRef,requestGeneration))return;state.followUps=state.followUps.map(item=>item.id===task.id?data:item);renderFollowUps()}catch(error){if(engagementIsCurrent(requestedChatRef,requestGeneration))setFormStatus('followUpStatus',error.message,true)}finally{if(engagementIsCurrent(requestedChatRef,requestGeneration)&&button)button.disabled=false}}
  function renderMessageSkeleton(){ensureMessageScrollTracking();const wrap=element('div','message-skeleton');for(const direction of ['in','out','in']){const row=element('div','skeleton-row'+(direction==='out'?' out':''));row.append(element('span','skeleton-bubble'));wrap.append(row)}$('messageStack').replaceChildren(wrap)}
  function isMessageNearBottom(area){return area.scrollHeight-area.scrollTop-area.clientHeight<80}
  function isConversationVisible(){
    return !document.hidden&&(!matchMedia('(max-width:820px)').matches||$('app').classList.contains('has-chat'));
  }
  function acknowledgeLoadedMessages(){
    const position=state.loadedReadPosition;
    if(!position||position.chatRef!==state.selected?.chat_ref||!messageFollowLatest||!isConversationVisible()||!isMessageNearBottom($('messageArea')))return;
    const acknowledged=state.ackedReadPositions??=new Map();
    const pending=state.pendingReadPositions??=new Map();
    const {chatRef,through}=position;
    if((acknowledged.get(chatRef)||0)>=through||pending.has(chatRef))return;
    pending.set(chatRef,through);
    request(apiBase+'/read',{method:'POST',mutate:true,json:{chat_ref:chatRef,read_through:through}})
      .then(()=>{
        acknowledged.set(chatRef,through);
        if(!document.hidden){loadChats({preserveLoaded:true,notifyIncoming:true}).catch(()=>{});if(typeof loadSessionChoices==='function')loadSessionChoices().catch(()=>{})}
      })
      .catch(()=>{})
      .finally(()=>{
        pending.delete(chatRef);
        if(acknowledged.get(chatRef)===through&&state.loadedReadPosition?.through>through)acknowledgeLoadedMessages();
      });
  }
  function showLatestMessageNotice(visible){state.messageHasNew=Boolean(visible);$('latestMessageButton').hidden=!state.messageHasNew}
  function latestMessageRef(messages){const visible=(messages||[]).filter(isDisplayableMessage);return visible.length?String(visible[visible.length-1].message_ref||''):''}
  function ensureMessageScrollTracking(){
    const area=$('messageArea');
    if(!area.dataset.scrollTracking){
      area.dataset.scrollTracking='1';
      const intent=()=>{messageFollowLatest=false;messageScrollGeneration++};
      area.addEventListener('wheel',intent,{passive:true});
      area.addEventListener('touchmove',intent,{passive:true});
      area.addEventListener('pointerdown',intent,{passive:true});
      area.addEventListener('keydown',event=>{if(['ArrowUp','PageUp','Home'].includes(event.key))intent()});
      area.addEventListener('scroll',()=>{
        if(!messageScrollProgrammatic&&isMessageNearBottom(area)){
          messageFollowLatest=true;showLatestMessageNotice(false);acknowledgeLoadedMessages();
        }
      },{passive:true});
    }
    if(!messageResizeObserver&&typeof ResizeObserver!=='undefined'){
      messageResizeObserver=new ResizeObserver(()=>{if(messageFollowLatest&&state.selected&&isConversationVisible())scrollToBottom()});
      messageResizeObserver.observe($('messageStack'));messageResizeObserver.observe(area);
    }
  }
  function messageSignature(messages){return JSON.stringify((messages||[]).map(item=>[item.message_ref,item.timestamp,item.from_me,item.body,item.caption,item.has_media,item.ack_name]))}
  function renderMessageError(message){const box=element('div','error-state');const inner=element('div');inner.append(element('strong','','消息读取失败'),element('div','',message));const retry=element('button','','重试');retry.type='button';retry.addEventListener('click',()=>loadMessages());inner.append(retry);box.append(inner);$('messageStack').replaceChildren(box)}
  function isDisplayableMessage(message){return Boolean(message&&(String(message.body||'').trim()||String(message.caption||'').trim()||message.has_media))}
  async function loadMessages(options={}){
    if(!state.selected)return;
    ensureMessageScrollTracking();
    const older=Boolean(options.older);if(older)messageFollowLatest=false;
    const requestedChatRef=state.selected.chat_ref;
    if(state.messageLoading){if(!older&&state.messageLoadingChatRef===requestedChatRef)state.messageReloadQueued=true;return}
    if(older&&!state.messageHasMore)return;
    const requestId=++state.messageRequestId;
    const controller=new AbortController();
    state.messageAbort=controller;state.messageLoading=true;state.messageLoadingChatRef=requestedChatRef;
    const area=$('messageArea');const previousHeight=area.scrollHeight;const previousScrollTop=area.scrollTop;const wasAtBottom=isMessageNearBottom(area);const scrollGeneration=messageScrollGeneration;const open=Boolean(options.open);const cached=state.messageCache.get(requestedChatRef);const hasVisible=Boolean(cached||state.messages.length);const previousLatest=latestMessageRef(state.messages);
    setMessageLoading(true,!hasVisible);
    if(!older&&!hasVisible&&!document.querySelector('#messageStack .message-skeleton'))renderMessageSkeleton();
    try{
      const offset=older?state.messageOffset:0;
      const query=new URLSearchParams({chat_ref:requestedChatRef,limit:'50',offset:String(offset)});
      const data=await request(apiBase+'/messages?'+query,{signal:controller.signal});
      if(state.selected?.chat_ref!==requestedChatRef||requestId!==state.messageRequestId)return;
      const incoming=data.items||[];let nextMessages=incoming;
      const preservingHistory=!older&&state.messageOffset>50;const knownRefs=new Set(state.messages.map(item=>item.message_ref));
      if(older||preservingHistory){const merged=new Map(state.messages.map(item=>[item.message_ref,item]));for(const item of incoming)merged.set(item.message_ref,item);nextMessages=Array.from(merged.values()).sort((a,b)=>(Number(a.timestamp)-Number(b.timestamp))||String(a.message_ref).localeCompare(String(b.message_ref)))}
      const nextOffset=preservingHistory?state.messageOffset+incoming.filter(item=>!knownRefs.has(item.message_ref)).length:Number(data.next_offset??(offset+incoming.length));const nextHasMore=preservingHistory?state.messageHasMore:Boolean(data.has_more);const nextTakeover=data.takeover||{state:state.selected.takeover_state};const nextLatest=latestMessageRef(nextMessages);const newerMessage=!older&&Boolean(previousLatest)&&Boolean(nextLatest)&&previousLatest!==nextLatest;const changed=messageSignature(state.messages)!==messageSignature(nextMessages)||state.messageOffset!==nextOffset||state.messageHasMore!==nextHasMore;
      state.messages=nextMessages;state.messageOffset=nextOffset;state.messageHasMore=nextHasMore;state.messageCache.set(requestedChatRef,{messages:nextMessages.slice(),offset:nextOffset,hasMore:nextHasMore,takeover:nextTakeover});setTakeover(nextTakeover.state||state.selected.takeover_state);
      if(changed||!hasVisible||document.querySelector('#messageStack .message-skeleton'))renderMessages();
      if(!older&&Number.isSafeInteger(data.read_through)&&data.read_through>0){
        state.loadedReadPosition={chatRef:requestedChatRef,through:data.read_through};
      }
      const previousIndex=nextMessages.findIndex(item=>item.message_ref===previousLatest);
      const newIncoming=newerMessage&&nextMessages.slice(previousIndex+1).some(item=>!item.from_me&&!knownRefs.has(item.message_ref)&&isDisplayableMessage(item));
      if(newIncoming&&!wasAtBottom)showLatestMessageNotice(true);
      loadFollowUps().catch(()=>{});loadCachedTranslations().catch(()=>{});
       requestAnimationFrame(()=>{
         if(state.selected?.chat_ref!==requestedChatRef||requestId!==state.messageRequestId)return;
         const scrollChanged=scrollGeneration!==messageScrollGeneration;
         if(older&&!scrollChanged)setMessageScrollTop(Math.max(0,previousScrollTop+area.scrollHeight-previousHeight));
         else if(!scrollChanged&&isConversationVisible()&&(open||(wasAtBottom&&messageFollowLatest)))scrollToBottom();
         else if(!newerMessage&&!scrollChanged)setMessageScrollTop(previousScrollTop);
       });
    }catch(error){if(error.name==='AbortError'||state.selected?.chat_ref!==requestedChatRef||requestId!==state.messageRequestId)return;if(older)toast(error.message,true);else if(!hasVisible)renderMessageError(error.message);else toast('消息更新失败：'+error.message,true)}
    finally{if(requestId===state.messageRequestId){state.messageLoading=false;state.messageLoadingChatRef='';setMessageLoading(false);if(state.messageAbort===controller)state.messageAbort=null;if(state.messageReloadQueued){state.messageReloadQueued=false;loadMessages().catch(()=>{})}}}
  }
  function messageSignatureForItem(message){return JSON.stringify([message.message_ref,message.timestamp,message.from_me,message.body,message.caption,message.has_media,message.ack_name])}
  function messageNodeKey(message){return String(state.selected?.chat_ref||'')+'::'+String(message.message_ref||'')}
  function syncMessageRows(){const stack=$('messageStack');const hasDisplayable=state.messages.some(isDisplayableMessage);if(!hasDisplayable&&!state.messageHasMore){messageNodeByRef.clear();const empty=element('div','empty-state');const inner=element('div');inner.append(element('strong','','暂无消息'),element('div','','可以在下方输入第一条人工消息。'));empty.append(inner);stack.replaceChildren(empty);return}const desired=[];let older=[...stack.children].find(node=>node.classList.contains('history-loader'));if(state.messageHasMore){if(!older){older=element('button','history-loader','加载更早消息');older.type='button';older.addEventListener('click',()=>loadMessages({older:true}))}desired.push(older)}else if(older)older.remove();const suggestionRow=state.suggestionCard?.closest('.message-row');const seen=new Set();for(const message of state.messages){if(!isDisplayableMessage(message))continue;const key=messageNodeKey(message);const signature=messageSignatureForItem(message);let row=messageNodeByRef.get(key);if(suggestionRow&&state.suggestionChatRef===state.selected?.chat_ref&&message.message_ref===state.suggestionMessageRef)row=suggestionRow;else if(!row||row.dataset.signature!==signature)row=renderMessage(message);row.dataset.messageRef=String(message.message_ref||'');row.dataset.signature=signature;messageNodeByRef.set(key,row);seen.add(key);desired.push(row)}for(const [key,row] of messageNodeByRef){if(!seen.has(key)){row.remove();messageNodeByRef.delete(key)}}const desiredNodes=new Set(desired);for(const child of [...stack.children]){if(!desiredNodes.has(child))child.remove()}let cursor=stack.firstElementChild;for(const node of desired){if(node!==cursor)stack.insertBefore(node,cursor||null);cursor=node.nextElementSibling}}
  function renderMessages(){syncMessageRows();refreshTranslationLines()}
  function renderMessage(message){
    const row=element('article','message-row'+(message.from_me?' out':''));row.dataset.messageRef=message.message_ref;
    const bubble=element('div','bubble');
    if(message.has_media&&String(message.media_type||'').toLowerCase().includes('image')){const image=document.createElement('img');image.className='message-image';image.alt=message.filename?'图片：'+message.filename:'聊天图片';image.loading='lazy';image.decoding='async';image.tabIndex=0;image.setAttribute('role','button');image.setAttribute('aria-label','打开图片预览');const query=new URLSearchParams({chat_ref:state.selected.chat_ref,message_ref:message.message_ref});image.src=apiBase+'/media?'+query;image.style.aspectRatio='auto 4 / 3';image.addEventListener('load',()=>{if(messageFollowLatest&&!document.hidden)requestAnimationFrame(scrollToBottom)});image.addEventListener('click',()=>openMessageImage(message,image));image.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();openMessageImage(message,image)}});bubble.append(image)}
    const content=message.body||message.caption;
    if(content){const copy=element('div','message-copy');const original=element('div','message-original',content);original.setAttribute('aria-label',message.from_me?'客服原文':'客户原文');copy.append(original);bubble.append(copy)}
    else if(message.has_media)bubble.append(element('div','','[媒体消息]'));
    const time=element('div','message-time',(message.from_me?'我 · ':'客户 · ')+formatTime(message.timestamp));if(message.from_me&&message.ack_name)time.append(element('span','',message.ack_name));row.append(bubble,time);
    if(content&&!message.from_me){const tools=element('div','message-tools');const suggest=element('button','text-action','生成销售回复');suggest.type='button';suggest.addEventListener('click',()=>suggestReply(message,row,suggest));tools.append(suggest);row.append(tools)}
    return row;
  }
  function appendField(parent,label,value){const section=element('div','assistant-section');section.append(element('div','assistant-label',label),element('div','assistant-value',value||'—'));parent.append(section)}
  function renderAssistantError(row,kind,message,retry){const card=element('div','assistant-card inline-error');card.dataset.kind=kind;appendField(card,'操作未完成',message);const actions=element('div','card-actions');const retryButton=element('button','','重试');retryButton.type='button';retryButton.addEventListener('click',retry);actions.append(retryButton);card.append(actions);row.append(card)}
  async function copyText(value){const text=String(value||'');try{await navigator.clipboard.writeText(text)}catch(_error){const area=document.createElement('textarea');area.value=text;area.setAttribute('readonly','');area.style.position='fixed';area.style.opacity='0';document.body.append(area);area.select();document.execCommand('copy');area.remove()}toast('建议已复制')}
  function fillLanguageOptions(select,selected=''){const choices=[['','自动判断'],['英语','英语'],['西班牙语','西班牙语'],['阿拉伯语','阿拉伯语'],['法语','法语'],['葡萄牙语','葡萄牙语'],['孟加拉语','孟加拉语'],['印地语','印地语'],['俄语','俄语'],['德语','德语'],['日语','日语'],['韩语','韩语'],['泰语','泰语'],['越南语','越南语'],['印度尼西亚语','印度尼西亚语'],['土耳其语','土耳其语']];for(const [value,label] of choices){const option=document.createElement('option');option.value=value;option.textContent=label;select.append(option)}select.value=selected}
  function translationKey(message){return state.selected?.chat_ref+'::'+message.message_ref}
  function providerAwareTranslationKey(message){return state.translationProvider+'::'+translationKey(message)}
  function providerAwareItemKey(chatRef,messageRef){return state.translationProvider+'::'+chatRef+'::'+messageRef}
  function buildTranslationCard(message,row,button,result){const card=element('div','assistant-card');card.dataset.kind='translation';const stored=state.translationByMessage.get(providerAwareTranslationKey(message))||{};const role=result.speaker_role||(message.from_me?'agent':'customer');const roleLabel=role==='agent'?'客服（我）':'客户';const kicker=element('div','assistant-kicker');kicker.insertAdjacentHTML('afterbegin',iconSpark);kicker.append(document.createTextNode((result.already_zh?'原文已是中文':'中文翻译 · '+(result.source_language_name_zh||''))+' · 消息来源：'+roleLabel));const body=element('div','assistant-body');body.hidden=stored.expanded===false;appendField(body,'消息来源',roleLabel);appendField(body,'中文内容',result.chinese_translation);appendField(body,'含义解释',result.chinese_explanation);const intent=result.speaker_intent_zh||result.customer_intent_zh;if(intent)appendField(body,role==='agent'?'客服表达目的':'客户意图',intent);if(result.tone_zh)appendField(body,'语气',result.tone_zh);const actions=element('div','card-actions');const collapse=element('button','','');collapse.type='button';collapse.textContent=body.hidden?'展开':'收起';collapse.addEventListener('click',()=>{body.hidden=!body.hidden;collapse.textContent=body.hidden?'展开':'收起';state.translationByMessage.set(providerAwareTranslationKey(message),{result,expanded:!body.hidden})});const retry=element('button','','重新翻译');retry.type='button';retry.addEventListener('click',()=>translateMessage(message,row,button,true));actions.append(collapse,retry);card.append(kicker,body,actions);return card}
  async function translateMessage(message){
    if(!isCurrentChatVisible()||!translationIsEnabled())return;
    state.translationByMessage.delete(providerAwareTranslationKey(message));await translateCurrentChat();
  }
  async function suggestReply(message,row,button,targetLanguage=''){if(!state.selected)return;const requestedChatRef=state.selected.chat_ref;button.disabled=true;button.textContent='生成中…';row.querySelector('[data-kind="suggestion"]')?.remove();try{const payload={session,chat_ref:requestedChatRef};if(targetLanguage)payload.target_language=targetLanguage;const result=await request('/api/translation/suggest-reply',{method:'POST',mutate:true,json:payload});if(state.selected?.chat_ref!==requestedChatRef||!row.isConnected)return;const card=element('div','assistant-card');card.dataset.kind='suggestion';const kicker=element('div','assistant-kicker');kicker.insertAdjacentHTML('afterbegin',iconSpark);kicker.append(document.createTextNode('可编辑回复建议 · '+(result.target_language_name_zh||result.target_language_code)));card.append(kicker);const body=element('div','assistant-body');appendField(body,'上下文范围','已使用最近 '+String(result.context_message_count||0)+' 条消息');appendField(body,'客户需求（中文）',result.customer_need_zh);appendField(body,'营销思路（中文）',result.marketing_strategy_zh);const languageSection=element('div','assistant-section');languageSection.append(element('div','assistant-label','目标语言'));const languageSelect=document.createElement('select');languageSelect.setAttribute('aria-label','选择建议的客户语言');fillLanguageOptions(languageSelect,targetLanguage);languageSection.append(languageSelect);body.append(languageSection);const section=element('div','assistant-section');section.append(element('div','assistant-label','客户语言回复（仅建议，不会自动发送）'));const editor=document.createElement('textarea');editor.value=result.suggested_reply||'';editor.maxLength=65535;section.append(editor);body.append(section);appendField(body,'中文对应内容',result.suggested_reply_zh);appendField(body,'回复解释（中文）',result.reply_explanation_zh);const actions=element('div','card-actions');const copy=element('button','','复制建议');copy.type='button';copy.addEventListener('click',()=>copyText(editor.value));const insert=element('button','primary','插入输入框');insert.type='button';insert.addEventListener('click',()=>{$('composerInput').value=editor.value;$('composerInput').focus();autoGrow();toast('建议已插入输入框，请确认后手动发送')});const regenerate=element('button','','重新生成');regenerate.type='button';regenerate.addEventListener('click',()=>suggestReply(message,row,button,languageSelect.value));actions.append(copy,insert,regenerate);card.append(body,actions);row.append(card);state.suggestionCard=card;state.suggestionChatRef=requestedChatRef;state.suggestionMessageRef=message.message_ref}catch(error){renderAssistantError(row,'suggestion',error.message,()=>suggestReply(message,row,button,targetLanguage))}finally{button.disabled=false;button.textContent='生成销售回复'}}
  async function composeAssist(){if(!state.selected||state.composeLoading)return;const draft=$('composerInput').value.trim();if(!draft){setComposerNotice('请先输入中文草稿',true);$('composerInput').focus();return}const requestedChatRef=state.selected.chat_ref;const original=$('composerInput').value;const requestId=++state.composeRequestId;const controller=new AbortController();state.composeAbort=controller;state.composeLoading=true;setComposerButtons();$('composeAssistButton').querySelector('.assist-label').textContent='处理中…';setComposerNotice('正在优化并翻译，请稍候…');try{const result=await request('/api/translation/compose',{method:'POST',mutate:true,signal:controller.signal,json:{session,chat_ref:requestedChatRef,draft}});if(state.selected?.chat_ref!==requestedChatRef||requestId!==state.composeRequestId)return;const translated=String(result.translated_text||'').trim();if(!translated)throw new Error('翻译结果为空，请重试');state.composeOriginal=original;state.composeOriginalChatRef=requestedChatRef;$('composerInput').value=translated;$('composeAssistLabel').textContent='已翻译为 '+(result.target_language_name_zh||result.target_language_code||'客户语言')+' · 最近 '+String(result.context_message_count||0)+' 条消息';$('composeAssistBar').hidden=false;$('composerInput').focus();autoGrow();setComposerNotice('请检查并编辑译文，确认后再手动发送。')}catch(error){if(error.name==='AbortError'||requestId!==state.composeRequestId)return;if(state.selected?.chat_ref===requestedChatRef)setComposerNotice(error.message,true)}finally{if(requestId===state.composeRequestId){state.composeLoading=false;if(state.composeAbort===controller)state.composeAbort=null;$('composeAssistButton').querySelector('.assist-label').textContent='优化并翻译';setComposerButtons()}}}
  function restoreOriginalDraft(){if(!state.selected||state.composeOriginalChatRef!==state.selected.chat_ref||!state.composeOriginal)return;$('composerInput').value=state.composeOriginal;$('composerInput').focus();autoGrow();clearComposeAssist();setComposerNotice('已恢复中文原稿，请重新优化或手动编辑。')}
  function markSuggestionStale(eventData){if(!state.suggestionCard||!state.suggestionCard.isConnected||!state.selected)return;if(eventData?.chat_ref!==state.selected.chat_ref||state.suggestionChatRef!==state.selected.chat_ref)return;state.suggestionCard.classList.add('stale');let note=state.suggestionCard.querySelector('.stale-note');if(!note){note=element('div','assistant-section stale-note','上下文已更新，这条建议可能已过时，请重新生成。');state.suggestionCard.append(note)}}
  function autoGrow(){$('composerInput').style.height='auto';$('composerInput').style.height=Math.min($('composerInput').scrollHeight,140)+'px'}
  function captureComposerDraft(force=false){
    if(!state.selected)return null;
    const ref=state.selected.chat_ref;const previous=composerDraftByChat.get(ref);const value=$('composerInput').value;
    if(!force&&previous&&previous.text===value&&previous.image===state.image)return previous;
    const draft={chat_ref:ref,text:value,image:state.image,version:++composerDraftVersion};composerDraftByChat.set(ref,draft);return draft;
  }
  function clearSubmittedDraft(draft){
    const current=state.selected?.chat_ref===draft.chat_ref?captureComposerDraft():composerDraftByChat.get(draft.chat_ref);
    if(current?.version!==draft.version)return;
    composerDraftByChat.delete(draft.chat_ref);
    if(state.selected?.chat_ref===draft.chat_ref){$('composerInput').value='';clearComposeAssist();removeImage();autoGrow()}
  }
  async function sendText(){
    if(!state.selected||state.loading)return;if(state.image){await sendImage();return}
    const draft=captureComposerDraft();const text=draft.text.trim();if(!text){setComposerNotice('请输入要发送的文字',true);return}
    await sendPayload(()=>request(apiBase+'/send-text',{method:'POST',mutate:true,json:{chat_ref:draft.chat_ref,text,client_request_id:crypto.randomUUID()}}),'人工文字已发送',draft);
  }
  async function sendImage(){
    if(!state.selected||!state.image||state.loading)return;const draft=captureComposerDraft();const form=new FormData();
    form.append('chat_ref',draft.chat_ref);form.append('client_request_id',crypto.randomUUID());form.append('caption',draft.text.trim());form.append('image',draft.image,draft.image.name);
    await sendPayload(()=>request(apiBase+'/send-image',{method:'POST',mutate:true,body:form}),'图片已发送',draft);
  }
  async function sendPayload(operation,success,draft){
    state.loading=true;setComposerButtons();setComposerNotice('正在发送…');
    try{
      const result=await operation();const owner=state.chats.find(item=>item.chat_ref===draft.chat_ref);if(owner)owner.takeover_state='HUMAN_TAKEOVER';
      const cached=state.messageCache.get(draft.chat_ref);if(cached)cached.takeover={...cached.takeover,state:'HUMAN_TAKEOVER'};
      clearSubmittedDraft(draft);
      if(state.selected?.chat_ref===draft.chat_ref){setTakeover('HUMAN_TAKEOVER');setComposerNotice(result.state==='UNKNOWN'?'发送状态待确认，请刷新聊天记录核对。':success);await loadMessages()}
    }catch(error){if(state.selected?.chat_ref===draft.chat_ref)setComposerNotice(error.message,true);throw error}
    finally{state.loading=false;setComposerButtons()}
  }
  function setComposerNotice(message,error=false){$('composerNotice').textContent=message;$('composerNotice').className='composer-note'+(error?' error':'')}
  async function takeover(){await chatStateAction('takeover','已切换为人工接管')}
  async function resumeAI(){await chatStateAction('resume-ai','已恢复此客户的 AI 自动回复')}
  async function chatStateAction(action,success){if(!state.selected)return;const button=action==='takeover'?$('takeoverButton'):$('resumeButton');button.disabled=true;try{const result=await request(apiBase+'/'+action,{method:'POST',mutate:true,json:{chat_ref:state.selected.chat_ref}});setTakeover(result.state);toast(success)}catch(error){toast(error.message,true)}finally{button.disabled=false}}
  function setImageFile(file){if(!file)return false;if(!['image/jpeg','image/png','image/webp'].includes(file.type)){toast('仅支持 JPG、PNG 或 WebP 图片',true);return false}if(file.size>10*1024*1024){toast('图片不能超过 10MB',true);return false}if(!file.name)try{Object.defineProperty(file,'name',{value:'pasted-image.png'})}catch(_error){}state.image=file;$('previewName').textContent=file.name||'pasted-image.png';$('previewImage').src=URL.createObjectURL(file);$('imagePreview').hidden=false;$('composerInput').placeholder='输入图片说明（可选）';return true}
  function chooseImage(){const file=$('imageInput').files[0];if(!setImageFile(file))$('imageInput').value=''}
  function handlePaste(event){const item=[...(event.clipboardData?.items||[])].find(entry=>entry.kind==='file'&&entry.type.startsWith('image/'));if(!item)return;event.preventDefault();setImageFile(item.getAsFile())}
  function handleDrop(event){event.preventDefault();$('composerInput').classList.remove('drop-target');const file=[...(event.dataTransfer?.files||[])].find(item=>item.type.startsWith('image/'));if(file)setImageFile(file)}
  function removeImage(){if($('previewImage').src)URL.revokeObjectURL($('previewImage').src);state.image=null;$('imageInput').value='';$('previewImage').removeAttribute('src');$('imagePreview').hidden=true;$('composerInput').placeholder='输入人工回复；Enter 发送，Shift+Enter 换行'}
  async function loadTranslationPreferences(){try{const data=await request('/api/translation/preferences');state.translationProvider=data.provider||'aliyun_professional';state.translationEnabled=Boolean(data.enabled);state.translationProviders={aliyun_professional:Boolean(data.aliyun_configured),ai_model:Boolean(data.ai_configured)};$('translationProvider').value=state.translationProvider;setTopStatus('translationServiceStatus',state.translationProviders[state.translationProvider]?'good':'warn',state.translationProviders[state.translationProvider]?'当前引擎已配置':providerLabel(state.translationProvider)+'未配置');setTranslationToggle();return data}catch(error){state.translationEnabled=false;state.translationProviders={aliyun_professional:false,ai_model:false};setTopStatus('translationServiceStatus','bad','翻译设置异常');throw error}}
  async function saveTranslationProvider(){const next=$('translationProvider').value;if(!['aliyun_professional','ai_model'].includes(next)||next===state.translationProvider){setTranslationToggle();return}const previous=state.translationProvider;try{const data=await request('/api/translation/preferences',{method:'PUT',mutate:true,json:{provider:next}});stopMachineTranslation();state.translationByMessage.clear();state.translationProvider=data.provider||next;state.translationProviders={aliyun_professional:Boolean(data.aliyun_configured),ai_model:Boolean(data.ai_configured)};setTranslationToggle();refreshTranslationLines();setFormStatus('aliyunTranslationStatus','已切换到'+providerLabel(state.translationProvider)+'。切换翻译引擎后会取消旧请求并按新引擎重新翻译当前聊天。');if(translationIsEnabled())translateCurrentChat().catch(()=>{})}catch(error){$('translationProvider').value=previous;setFormStatus('aliyunTranslationStatus',error.message,true)}}
  async function loadTranslationSettings(){try{const data=await request('/api/translation/settings');$('translationBaseUrl').value=data.base_url||'';$('translationModel').value=data.model||'';$('translationKey').value='';$('clearTranslationKey').checked=false;setAssistantServiceStatus(data);$('translationStatus').className='form-status';const tested=data.last_test_at?(' 最近测试：'+formatTime(data.last_test_at)+'，'+(data.last_test_status==='success'?'正常':'失败')+'。'):'';$('translationStatus').textContent=(data.api_key_configured?'API Key 已配置并隐藏。':'尚未配置 API Key。')+tested;return data}catch(error){setAssistantServiceStatus(null,true);$('translationStatus').textContent=error.message;$('translationStatus').className='form-status error';throw error}}
  async function saveTranslation(event){event.preventDefault();const button=$('saveTranslation');button.disabled=true;try{const payload={base_url:$('translationBaseUrl').value.trim(),model:$('translationModel').value.trim(),clear_api_key:$('clearTranslationKey').checked};if($('translationKey').value.trim())payload.api_key=$('translationKey').value.trim();const result=await request('/api/translation/settings',{method:'PUT',mutate:true,json:payload});$('translationKey').value='';$('clearTranslationKey').checked=false;setAssistantServiceStatus(result);$('translationStatus').className='form-status success';$('translationStatus').textContent=result.api_key_configured?'设置已保存，API Key 已安全隐藏。':'设置已保存，尚未配置 API Key。'}catch(error){$('translationStatus').className='form-status error';$('translationStatus').textContent=error.message}finally{button.disabled=false}}
  async function testTranslation(){const button=$('testTranslation');button.disabled=true;$('translationStatus').textContent='正在测试连接…';try{await request('/api/translation/settings/test',{method:'POST',mutate:true,json:{}});const data=await loadTranslationSettings();setAssistantServiceStatus(data);$('translationStatus').className='form-status success';$('translationStatus').textContent='连接正常，测试时间：'+formatTime(data.last_test_at)}catch(error){try{const data=await request('/api/translation/settings');setAssistantServiceStatus(data)}catch(_ignored){setAssistantServiceStatus(null,true)}$('translationStatus').className='form-status error';$('translationStatus').textContent=error.message}finally{button.disabled=false}}
  async function clearTranslationCache(){if(!confirm('确认清空全局中文翻译缓存？'))return;try{const result=await request('/api/translation/cache',{method:'DELETE',mutate:true});toast('已清理 '+result.deleted+' 条翻译缓存')}catch(error){toast(error.message,true)}}
  async function loadAliyunTranslationSettings(){
    try{const data=await request('/api/translation/aliyun/settings');$('aliyunTranslationEndpoint').value=data.endpoint||'mt.cn-hangzhou.aliyuncs.com';$('aliyunTranslationRegion').value=data.region_id||'cn-hangzhou';$('aliyunAccessKeyId').value='';$('aliyunAccessKeySecret').value='';$('clearAliyunCredentials').checked=false;setTranslationServiceStatus(data);state.translationProviders.aliyun_professional=Boolean(data.access_key_id_configured&&data.access_key_secret_configured);setFormStatus('aliyunTranslationStatus',(state.aliyunConfigured?'凭据已配置并隐藏。':'尚未配置完整凭据。')+(data.last_test_at?' 最近测试：'+formatTime(data.last_test_at)+' · '+(data.last_test_status==='success'?'成功':'失败'):''));return data}
    catch(error){setTranslationServiceStatus(null,true);setFormStatus('aliyunTranslationStatus',error.message,true);throw error}
  }
  async function saveAliyunTranslation(event){
    event.preventDefault();const button=$('saveAliyunTranslation');button.disabled=true;
    try{const payload={endpoint:$('aliyunTranslationEndpoint').value.trim(),region_id:$('aliyunTranslationRegion').value.trim(),clear_credentials:$('clearAliyunCredentials').checked};if($('aliyunAccessKeyId').value.trim())payload.access_key_id=$('aliyunAccessKeyId').value.trim();if($('aliyunAccessKeySecret').value.trim())payload.access_key_secret=$('aliyunAccessKeySecret').value.trim();const data=await request('/api/translation/aliyun/settings',{method:'PUT',mutate:true,json:payload});$('aliyunAccessKeyId').value='';$('aliyunAccessKeySecret').value='';$('clearAliyunCredentials').checked=false;setTranslationServiceStatus(data);state.translationProviders.aliyun_professional=Boolean(data.access_key_id_configured&&data.access_key_secret_configured);setFormStatus('aliyunTranslationStatus','阿里云设置已保存，凭据保持隐藏。')}
    catch(error){setFormStatus('aliyunTranslationStatus',error.message,true)}finally{button.disabled=false}
  }
  async function testAliyunTranslation(){
    const button=$('testAliyunTranslation');button.disabled=true;setFormStatus('aliyunTranslationStatus','正在测试已保存的阿里云配置…');
    try{const result=await request('/api/translation/aliyun/test',{method:'POST',mutate:true,json:{}});await loadAliyunTranslationSettings();setFormStatus('aliyunTranslationStatus',result.ok?'阿里云机器翻译连接正常。':'连接测试失败：'+(result.error_code||'请检查配置'),!result.ok)}
    catch(error){setFormStatus('aliyunTranslationStatus',error.message,true)}finally{button.disabled=false}
  }
  async function testTranslationProvider(){const button=$('testTranslationProvider');button.disabled=true;setFormStatus('aliyunTranslationStatus','正在测试当前翻译引擎…');try{const result=await request('/api/translation/preferences/test',{method:'POST',mutate:true,json:{}});await loadTranslationPreferences();setFormStatus('aliyunTranslationStatus',result.ok?'当前引擎连接正常。':'连接测试失败：'+(result.error_code||'请检查配置'),!result.ok)}catch(error){setFormStatus('aliyunTranslationStatus',error.message,true)}finally{button.disabled=false}}
  async function clearAliyunTranslationCache(){
    try{const endpoint=state.translationProvider==='ai_model'?'/api/translation/cache':'/api/translation/aliyun/cache';const result=await request(endpoint,{method:'DELETE',mutate:true});stopMachineTranslation();state.translationByMessage.clear();refreshTranslationLines();toast('已清理 '+result.deleted+' 条当前引擎缓存')}
    catch(error){toast(error.message,true)}
  }
  function isCurrentChatVisible(){return Boolean(state.selected&&!document.hidden&&(!matchMedia('(max-width:820px)').matches||$('app').classList.contains('has-chat')))}
  function translationIsEnabled(){return state.translationEnabled===true}
  function setTranslationToggle(){const enabled=translationIsEnabled();const button=$('translationToggle');button.disabled=false;button.classList.toggle('active',enabled);button.setAttribute('aria-pressed',String(enabled));button.textContent='全局翻译：'+providerLabel(state.translationProvider)+' · '+(enabled?'开启':'关闭');renderCustomerDetails(state.selected)}
  function stopMachineTranslation(){state.translationRequestId++;state.translationAbort?.abort();state.translationAbort=null}
  async function toggleTranslation(){
    const next=!translationIsEnabled();if(next&&!state.translationProviders[state.translationProvider]){toast('请先配置'+providerLabel(state.translationProvider));openDialogWithMotion($('aliyunTranslationDialog'));return}
    if(!next)stopMachineTranslation();
    const button=$('translationToggle');button.disabled=true;
    try{
      const data=await request('/api/translation/preferences',{method:'PUT',mutate:true,json:{enabled:next}});
      state.translationEnabled=Boolean(data.enabled);stopMachineTranslation();setTranslationToggle();refreshTranslationLines();if(state.translationEnabled)translateCurrentChat().catch(()=>{});
    }catch(error){setTranslationToggle();toast(error.message,true)}
  }
  function textNeedsTranslation(text){return [...String(text||'')].some(character=>/[\p{L}\p{M}]/u.test(character)&&!/[\p{Script=Han}]/u.test(character))}
  function syncMachineTranslationLine(message,row){
    if(!row)return;row.querySelector('.message-translation')?.remove();const text=String(message.body||message.caption||'').trim();
    if(!isCurrentChatVisible()||!textNeedsTranslation(text))return;
    const saved=state.translationByMessage.get(providerAwareTranslationKey(message));if(saved&&saved.source!==text)return;
    if(!translationIsEnabled()&&saved?.status!=='READY')return;
    if(saved?.status==='SKIPPED')return;
    const line=element('div','message-translation'+(saved?.status==='READY'?'':' pending'));
    line.setAttribute('aria-label','中文翻译');
    if(saved?.status==='READY')line.textContent='中文：'+saved.translation;
    else if(saved?.status==='FAILED'){line.append(document.createTextNode(saved.error_code==='ALIYUN_CONFIG_MISSING'?'阿里云机器翻译未配置 · ':'中文翻译暂不可用 · '));const retry=element('button','text-action','重试');retry.type='button';retry.addEventListener('click',()=>translateMessage(message));line.append(retry)}
    else line.textContent='正在翻译为中文…';
    row.querySelector('.message-copy')?.append(line);
  }
  async function loadCachedTranslations(){
    if(!state.selected||!isCurrentChatVisible())return;
    const requestedChatRef=state.selected.chat_ref;
    const items=state.messages.map(message=>({message_ref:message.message_ref,text:String(message.body||message.caption||'').trim(),role:message.from_me?'agent':'customer'})).filter(item=>item.message_ref&&textNeedsTranslation(item.text));
    if(!items.length)return;
    try{
      for(let offset=0;offset<items.length;offset+=30){
        if(state.selected?.chat_ref!==requestedChatRef)return;
        const batch=items.slice(offset,offset+30);
        const data=await request(apiBase+'/machine-translations/cache',{method:'POST',mutate:true,json:{chat_ref:requestedChatRef,items:batch.map(item=>({message_ref:item.message_ref,text:item.text}))}});
        if(state.selected?.chat_ref!==requestedChatRef)return;
        for(const item of data.items||[]){
          if(item.status!=='READY')continue;
          const source=batch.find(input=>input.message_ref===item.message_ref)?.text;
          if(source)state.translationByMessage.set(providerAwareItemKey(requestedChatRef,item.message_ref),{...item,source});
        }
      }
      refreshTranslationLines();
      if(translationIsEnabled())translateCurrentChat().catch(()=>{});
    }catch(_error){refreshTranslationLines()}
  }
  function refreshTranslationLines(){
    const area=$('messageArea');const nearBottom=isMessageNearBottom(area);const previousTop=area.scrollTop;
    const bounds=area.getBoundingClientRect();const anchor=[...$('messageStack').querySelectorAll('.message-row')].find(row=>row.getBoundingClientRect().bottom>bounds.top);
    const offset=anchor?anchor.getBoundingClientRect().top-bounds.top:0;
    for(const message of state.messages)syncMachineTranslationLine(message,messageNodeByRef.get(messageNodeKey(message)));
    if(nearBottom)setMessageScrollTop(area.scrollHeight);else if(anchor)setMessageScrollTop(previousTop+anchor.getBoundingClientRect().top-bounds.top-offset);
  }
  async function translateCurrentChat(){
    if(!state.translationProviders[state.translationProvider]||!translationIsEnabled()||!isCurrentChatVisible()||state.translationAbort)return;
    const requestedChatRef=state.selected.chat_ref;
    const pending=state.messages.filter(message=>{const text=String(message.body||message.caption||'').trim();const saved=state.translationByMessage.get(providerAwareTranslationKey(message));return message.message_ref&&textNeedsTranslation(text)&&(!saved||saved.source!==text||saved.status==='PENDING')});
    if(!pending.length)return;
    const controller=new AbortController();const requestId=++state.translationRequestId;state.translationAbort=controller;
    try{
      for(let offset=0;offset<pending.length;offset+=30){
        if(!translationIsEnabled()||!isCurrentChatVisible()||state.selected?.chat_ref!==requestedChatRef||requestId!==state.translationRequestId)return;
        const batch=pending.slice(offset,offset+30);const items=batch.map(message=>({message_ref:message.message_ref,text:String(message.body||message.caption||'').trim(),role:message.from_me?'agent':'customer'}));
        for(const item of items)state.translationByMessage.set(providerAwareItemKey(requestedChatRef,item.message_ref),{source:item.text,status:'PENDING'});refreshTranslationLines();
        const data=await request(apiBase+'/machine-translations',{method:'POST',mutate:true,signal:controller.signal,json:{chat_ref:requestedChatRef,items}});
        if(state.selected?.chat_ref!==requestedChatRef||requestId!==state.translationRequestId||!translationIsEnabled()||!isCurrentChatVisible())return;
        for(const item of data.items||[]){const source=items.find(input=>input.message_ref===item.message_ref)?.text;state.translationByMessage.set(providerAwareItemKey(requestedChatRef,item.message_ref),{...item,source})}refreshTranslationLines();
      }
    }catch(error){
      if(error.name==='AbortError'||state.selected?.chat_ref!==requestedChatRef||requestId!==state.translationRequestId)return;
      for(const message of pending){const key=providerAwareItemKey(requestedChatRef,message.message_ref);if(state.translationByMessage.get(key)?.status==='PENDING')state.translationByMessage.set(key,{source:String(message.body||message.caption||'').trim(),status:'FAILED',error_code:error.code||'REQUEST_FAILED'})}refreshTranslationLines();
    }finally{if(state.translationAbort===controller)state.translationAbort=null;if(requestId===state.translationRequestId)translateCurrentChat().catch(()=>{})}
  }
  function startPolling(){if(state.pollTimer)return;state.pollTimer=setInterval(refreshChatActivity,15000)}
  function refreshChatActivity(chatRef){
    if(document.hidden)return;
    loadChats({preserveLoaded:true,notifyIncoming:true}).catch(()=>{});if(typeof loadSessionChoices==='function')loadSessionChoices().catch(()=>{});
    if(state.selected&&isConversationVisible()&&(!chatRef||state.selected.chat_ref===chatRef)){
      loadMessages().catch(()=>{});
    }
  }
  function stopPolling(){if(!state.pollTimer)return;clearInterval(state.pollTimer);state.pollTimer=null}
  function rememberGlobalIncoming(reference){if(!reference)return false;const seen=state.globalIncomingSeen;if(seen.has(reference))return false;seen.add(reference);if(seen.size>1000)seen.delete(seen.values().next().value);return true}
  function connectGlobalEvents(afterId=state.globalEventId){
    if(document.hidden)return;state.globalEventSource?.close();
    const source=new EventSource('/api/events?after='+encodeURIComponent(afterId),{withCredentials:true});state.globalEventSource=source;
    source.onopen=()=>{};
    source.addEventListener('message',event=>{
      if(state.globalEventSource!==source)return;const cursor=Number(event.lastEventId);if(Number.isSafeInteger(cursor))state.globalEventId=Math.max(state.globalEventId,cursor);
      let data;try{data=JSON.parse(event.data)}catch(_error){return}
      if(data.type!=='message'||data.from_me||!data.incoming_ref||!rememberGlobalIncoming(data.incoming_ref))return;
      const item=state.sessions.find(entry=>(entry.name||entry.session_name)===data.session);if(data.session===session)return;
      if(!item){if(typeof loadSessionChoices==='function')loadSessionChoices().catch(()=>{});toast(data.session+' 收到新消息');return}
      item.unread=item.unread||{unread_count:0,unread_chats:0,last_incoming_at:0};item.unread.unread_count=Number(item.unread.unread_count||0)+1;item.unread.unread_chats=Math.max(1,Number(item.unread.unread_chats||0));item.unread.last_incoming_at=Number(data.timestamp||0);renderSessionSwitcher();toast((item.display_name||item.name||data.session)+' 收到新消息')
    });
    source.addEventListener('heartbeat',event=>{if(state.globalEventSource!==source)return;const cursor=Number(event.lastEventId);if(Number.isSafeInteger(cursor)&&cursor>=0)state.globalEventId=cursor});
    source.onerror=()=>{if(state.globalEventSource!==source)return;state.globalEventSource=null;source.close();setTimeout(()=>{if(!document.hidden&&!state.globalEventSource)connectGlobalEvents(state.globalEventId)},1000)};
  }
  function connectEvents(afterId=state.eventId){
    if(document.hidden)return;
    startPolling();
    state.eventSource?.close();
    const source=new EventSource(apiBase+'/events?after='+encodeURIComponent(afterId),{withCredentials:true});
    let received=false;
    state.eventSource=source;
    const receivedFrame=()=>{
      received=true;state.eventFailures=0;setRealtimeStatus('live');
    };
    source.onopen=()=>setRealtimeStatus('live');
    source.addEventListener('message',event=>{
      if(state.eventSource!==source)return;
      const cursor=Number(event.lastEventId);
      if(Number.isSafeInteger(cursor))state.eventId=Math.max(state.eventId,cursor);
      receivedFrame();
      let data;
      try{data=JSON.parse(event.data)}catch(_error){return}
      if(!data.from_me&&data.type==='message'&&data.incoming_ref){
        markSuggestionStale(data);
        if(!document.hidden&&rememberIncoming(data.incoming_ref)){
          announceIncoming(data.chat_ref,state.chats.find(item=>item.chat_ref===data.chat_ref));
        }
      }
      refreshChatActivity(data.chat_ref);
    });
    source.addEventListener('heartbeat',event=>{
      if(state.eventSource!==source)return;
      const cursor=Number(event.lastEventId);
      if(Number.isSafeInteger(cursor)&&cursor>=0){
        if(cursor!==state.eventId){state.eventId=cursor;refreshChatActivity()}
      }
      receivedFrame();
    });
    source.onerror=()=>{
      if(state.eventSource!==source)return;
      state.eventSource=null;source.close();
      let delay=400;
      if(!received){
        state.eventFailures++;
        setRealtimeStatus('degraded');
        delay=Math.min(12000,1200*Math.pow(1.5,state.eventFailures));
      }
      setTimeout(()=>{if(!state.eventSource)connectEvents()},delay);
    };
  }
  function setUnreadOnly(value){state.unreadOnly=Boolean(value);$('allFilter').classList.toggle('active',!state.unreadOnly);$('unreadFilter').classList.toggle('active',state.unreadOnly);$('allFilter').setAttribute('aria-pressed',String(!state.unreadOnly));$('unreadFilter').setAttribute('aria-pressed',String(state.unreadOnly));loadChats({resetScroll:true})}
  let searchTimer;$('chatSearch').addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>loadChats({resetScroll:true}),260)});$('allFilter').addEventListener('click',()=>setUnreadOnly(false));$('unreadFilter').addEventListener('click',()=>setUnreadOnly(true));$('mobileBack').addEventListener('click',()=>{setMobileView('list');const url=new URL(location.href);url.searchParams.delete('chat');history.replaceState(null,'',url)});$('latestMessageButton').addEventListener('click',showLatestMessage);$('composerInput').addEventListener('input',()=>{autoGrow();captureComposerDraft(true)});$('composerInput').addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();sendText().catch(()=>{})}});$('sendButton').addEventListener('click',()=>sendText().catch(()=>{}));$('composeAssistButton').addEventListener('click',()=>composeAssist().catch(()=>{}));$('restoreDraftButton').addEventListener('click',restoreOriginalDraft);$('imageInput').addEventListener('change',chooseImage);$('removeImage').addEventListener('click',removeImage);$('takeoverButton').addEventListener('click',takeover);$('resumeButton').addEventListener('click',resumeAI);$('themeSelect').addEventListener('change',event=>applyTheme(event.target.value));$('translationSettingsButton').addEventListener('click',()=>{openDialogWithMotion($('aliyunTranslationDialog'));Promise.all([loadTranslationPreferences(),loadAliyunTranslationSettings()]).catch(()=>{})});$('closeTranslationDialog').addEventListener('click',()=>closeWithMotion($('translationDialog')));$('translationForm').addEventListener('submit',saveTranslation);$('testTranslation').addEventListener('click',testTranslation);$('clearTranslationCache').addEventListener('click',clearTranslationCache);document.querySelector('label[for="imageInput"]').addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();$('imageInput').click()}});
   $('composerInput').addEventListener('paste',handlePaste);$('composerInput').addEventListener('dragover',event=>{event.preventDefault();$('composerInput').classList.add('drop-target')});$('composerInput').addEventListener('dragleave',()=> $('composerInput').classList.remove('drop-target'));$('composerInput').addEventListener('drop',handleDrop);$('noteButton').addEventListener('click',()=>{if(!state.selected)return;resetNoteWork();$('noteInput').value=state.selected.note||'';$('noteStatus').textContent=isInternalChinese($('noteInput').value,'note')?'':'历史备注待中文化，请编辑或转换后保存。';openDialogWithMotion($('noteDialog'));$('noteInput').focus()});$('closeNoteDialog').addEventListener('click',()=>closeWithMotion($('noteDialog')));$('cancelNote').addEventListener('click',()=>closeWithMotion($('noteDialog')));$('noteForm').addEventListener('submit',saveNote);$('normalizeNote').addEventListener('click',normalizeNotePreview);$('useNotePreview').addEventListener('click',useNotePreview);$('noteInput').addEventListener('input',()=>{noteEditVersion++;notePreviewId++;notePreviewAbort?.abort();notePreviewAbort=null;noteCandidate=null;$('notePreview').hidden=true;$('normalizeNote').disabled=false});
   $('labelButton').addEventListener('click',()=>{if(!state.selected)return;openDialogWithMotion($('labelDialog'));loadLabels().catch(()=>{})});$('closeLabelDialog').addEventListener('click',()=>closeWithMotion($('labelDialog')));$('cancelLabel').addEventListener('click',()=>closeWithMotion($('labelDialog')));$('labelForm').addEventListener('submit',saveManualLabel);$('summaryButton').addEventListener('click',()=>{if(!state.selected)return;openDialogWithMotion($('summaryDialog'));loadSummary().catch(()=>{})});$('closeSummaryDialog').addEventListener('click',()=>closeWithMotion($('summaryDialog')));$('generateSummary').addEventListener('click',()=>generateSummary().catch(()=>{}));$('followUpButton').addEventListener('click',()=>{if(!state.selected)return;openDialogWithMotion($('followUpDialog'));loadFollowUps().catch(()=>{})});$('closeFollowUpDialog').addEventListener('click',()=>closeWithMotion($('followUpDialog')));$('cancelFollowUpDialog').addEventListener('click',()=>closeWithMotion($('followUpDialog')));$('followUpForm').addEventListener('submit',createFollowUp);$('followUpDelay').addEventListener('input',event=>renderFollowUpDelay(event.target.value));renderFollowUpDelay($('followUpDelay').value);document.querySelectorAll('input[name="followUpMode"]').forEach(input=>input.addEventListener('change',()=>{$('fixedCopyField').hidden=input.value!=='FIXED'||!input.checked}));
   $('imagePreviewClose').addEventListener('click',closeMessageImage);$('imagePreviewZoomIn').addEventListener('click',()=>zoomImagePreview(.25));$('imagePreviewZoomOut').addEventListener('click',()=>zoomImagePreview(-.25));$('imagePreviewReset').addEventListener('click',resetImagePreviewTransform);$('imagePreviewStage').addEventListener('wheel',imagePreviewWheel,{passive:false});$('imagePreviewStage').addEventListener('pointerdown',imagePreviewPointerDown);$('imagePreviewStage').addEventListener('pointermove',imagePreviewPointerMove);$('imagePreviewStage').addEventListener('pointerup',imagePreviewPointerUp);$('imagePreviewStage').addEventListener('pointercancel',imagePreviewPointerUp);$('imagePreviewDialog').addEventListener('close',()=>{resetImagePreviewTransform();imagePreviewState.chatRef='';imagePreviewState.messageRef='';$('imagePreviewImage').removeAttribute('src')});document.addEventListener('keydown',event=>{if(event.key==='Escape'&&$('imagePreviewDialog')?.open){event.preventDefault();closeMessageImage()}});
   function wireDialogMotion(id,restoreId){const dialog=$(id);if(!dialog)return;dialog.addEventListener('cancel',event=>{event.preventDefault();if(id==='imagePreviewDialog')closeMessageImage();else closeWithMotion(dialog,restoreId?$(restoreId):null)});dialog.addEventListener('click',event=>{if(event.target===dialog){if(id==='imagePreviewDialog')closeMessageImage();else closeWithMotion(dialog,restoreId?$(restoreId):null)}});dialog.addEventListener('close',()=>{delete dialog.dataset.motion})}
   for(const id of ['aliyunTranslationDialog','translationDialog','noteDialog','labelDialog','summaryDialog','followUpDialog','imagePreviewDialog'])wireDialogMotion(id);
   $('moreButton').addEventListener('click',()=>{if(!state.selected)return;openDialogWithMotion($('conversationMoreDialog'))});
   $('closeConversationMore').addEventListener('click',()=>closeWithMotion($('conversationMoreDialog'),$('moreButton')));
   $('conversationMoreDialog').querySelectorAll('[data-mobile-action]').forEach(button=>button.addEventListener('click',()=>{const target={note:'noteButton',labels:'labelButton',summary:'summaryButton','follow-up':'followUpButton'}[button.dataset.mobileAction];closeWithMotion($('conversationMoreDialog'),$('moreButton'));setTimeout(()=>$(target)?.click(),220)}));
   wireDialogMotion('conversationMoreDialog','moreButton');
   $('translationToggle').addEventListener('click',toggleTranslation);
   $('aliyunTranslationForm').addEventListener('submit',saveAliyunTranslation);
   $('testAliyunTranslation').addEventListener('click',testAliyunTranslation);
   $('clearAliyunTranslationCache').addEventListener('click',clearAliyunTranslationCache);$('testTranslationProvider').addEventListener('click',testTranslationProvider);$('translationProvider').addEventListener('change',()=>saveTranslationProvider().catch(()=>{}));
   $('closeAliyunTranslationDialog').addEventListener('click',()=>closeWithMotion($('aliyunTranslationDialog')));
   $('openAssistantSettings').addEventListener('click',()=>{closeWithMotion($('aliyunTranslationDialog'));setTimeout(()=>{openDialogWithMotion($('translationDialog'));loadTranslationSettings().catch(()=>{})},230)});
   document.addEventListener('visibilitychange',()=>{
     if(document.hidden){stopMachineTranslation();state.eventSource?.close();state.eventSource=null;state.globalEventSource?.close();state.globalEventSource=null;stopPolling()}
     else{
       loadCachedTranslations().catch(()=>{});
       refreshChatActivity();
       if(!state.eventSource)connectEvents();
       if(!state.globalEventSource)connectGlobalEvents();
     }
     refreshTranslationLines();
   });
   window.addEventListener('beforeunload',()=>{stopMachineTranslation();state.eventSource?.close();state.globalEventSource?.close();stopPolling()});
   document.querySelectorAll('[data-inspector-action]').forEach(button=>button.addEventListener('click',()=>{const action=button.dataset.inspectorAction;if(action==='openAssistantSettings'){$('openAssistantSettings').click();return}if(!state.selected)return;const target=action==='replyMode'?(state.selected.takeover_state==='HUMAN_TAKEOVER'?'resumeButton':'takeoverButton'):action;$(target)?.click()}));
   renderCustomerDetails(null);
   initialize();
})();
</script>
</body>
</html>'''
    return page.replace("__SESSION__", escaped).replace("__VISUAL_STYLE__", SHARED_CSS + CHAT_CSS).replace("__VISUAL_ICONS__", ICON_SPRITE).replace("// INTERNAL_LANGUAGE_VALIDATOR", frontend_validator_source())
