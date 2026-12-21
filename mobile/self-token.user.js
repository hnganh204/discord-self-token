// ==UserScript==
// @name         Discord Self Token (mobile)
// @namespace    local.discord-self-token
// @version      1.0
// @description  Hien thi / copy token Discord cua chinh ban ngay tren trinh duyet dang dang nhap. Khong gui token di dau.
// @match        https://discord.com/*
// @match        https://ptb.discord.com/*
// @match        https://canary.discord.com/*
// @run-at       document-idle
// @grant        none
// ==/UserScript==

(function () {
  'use strict';

  function readStorageToken() {
    try {
      const raw = localStorage.getItem('token');
      if (!raw) return null;
      try {
        const parsed = JSON.parse(raw);
        if (typeof parsed === 'string' && parsed.length > 30) return parsed;
      } catch (_) {
        const cleaned = raw.replace(/^"|"$/g, '');
        if (cleaned.length > 30) return cleaned;
      }
    } catch (_) {}
    return null;
  }

  function readWebpackToken() {
    try {
      if (typeof webpackChunkdiscord_app === 'undefined') return null;
      const mods = webpackChunkdiscord_app.push([[Symbol()], {}, (e) => Object.values(e.c)]);
      webpackChunkdiscord_app.pop();
      for (const m of mods) {
        try {
          const t = m && m.exports && m.exports.default && m.exports.default.getToken
            ? m.exports.default.getToken()
            : null;
          if (typeof t === 'string' && t.length > 30) return t;
        } catch (_) {}
      }
    } catch (_) {}
    return null;
  }

  function getToken() {
    return readWebpackToken() || readStorageToken();
  }

  function maskToken(token) {
    if (!token) return '';
    return token.slice(0, 8) + '•'.repeat(24) + token.slice(-4);
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function fallbackCopy(text) {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); } catch (_) {}
    ta.remove();
  }

  function makeButton(label) {
    const b = document.createElement('button');
    b.textContent = label;
    b.style.cssText =
      'background:#5865f2;color:#fff;border:0;border-radius:6px;padding:7px 10px;' +
      'font:600 12px system-ui,sans-serif;margin-right:6px;cursor:pointer;';
    return b;
  }

  function renderPanel() {
    const box = document.createElement('div');
    box.id = 'dst-panel';
    box.style.cssText =
      'position:fixed;right:12px;bottom:64px;z-index:2147483647;width:min(92vw,420px);' +
      'background:#1e1f22;color:#f2f3f5;border:1px solid #3f4147;border-radius:10px;' +
      'padding:12px;box-shadow:0 8px 24px rgba(0,0,0,.55);font:12px/1.45 system-ui,sans-serif;';

    const title = document.createElement('div');
    title.textContent = 'Discord Self Token — chỉ trên máy này';
    title.style.cssText = 'font-weight:700;margin-bottom:6px;';
    box.appendChild(title);

    let token = getToken();
    let visible = false;

    const out = document.createElement('textarea');
    out.readOnly = true;
    out.style.cssText =
      'width:100%;height:52px;margin:4px 0 8px;background:#2b2d31;color:#f2f3f5;' +
      'border:1px solid #4e5058;border-radius:6px;padding:6px;font:11px/1.4 monospace;' +
      'resize:none;box-sizing:border-box;';
    box.appendChild(out);

    const row = document.createElement('div');

    const copyBtn = makeButton('Copy token');
    copyBtn.onclick = () => {
      token = token || getToken();
      if (!token) return;
      copyText(token).then(() => {
        copyBtn.textContent = 'Đã copy!';
        setTimeout(() => (copyBtn.textContent = 'Copy token'), 1500);
      });
    };

    const toggleBtn = makeButton('Hiện token');
    toggleBtn.onclick = () => {
      token = token || getToken();
      visible = !visible;
      toggleBtn.textContent = visible ? 'Ẩn token' : 'Hiện token';
      draw();
    };

    const refreshBtn = makeButton('Lấy lại');
    refreshBtn.onclick = () => {
      token = getToken();
      visible = false;
      toggleBtn.textContent = 'Hiện token';
      draw();
    };

    const closeBtn = makeButton('Đóng');
    closeBtn.style.background = '#4e5058';
    closeBtn.onclick = () => box.remove();

    row.append(copyBtn, toggleBtn, refreshBtn, closeBtn);
    box.appendChild(row);

    const hint = document.createElement('div');
    hint.style.cssText = 'color:#949ba4;margin-top:8px;font-size:11px;';
    hint.textContent = 'Token chỉ đọc từ phiên đăng nhập trên trình duyệt này. Không gửi đi đâu.';
    box.appendChild(hint);

    function draw() {
      if (!token) {
        out.value = 'Chưa đăng nhập Discord hoặc chưa có token — đăng nhập discord.com rồi bấm "Lấy lại".';
      } else {
        out.value = visible ? token : maskToken(token);
      }
    }
    draw();
    return box;
  }

  function mountLauncher() {
    if (document.getElementById('dst-launcher')) return;
    const btn = document.createElement('button');
    btn.id = 'dst-launcher';
    btn.textContent = 'Token';
    btn.style.cssText =
      'position:fixed;right:12px;bottom:12px;z-index:2147483646;background:#5865f2;' +
      'color:#fff;border:0;border-radius:999px;padding:10px 14px;font:700 13px system-ui,sans-serif;' +
      'box-shadow:0 4px 14px rgba(0,0,0,.5);cursor:pointer;';
    btn.onclick = () => {
      const old = document.getElementById('dst-panel');
      if (old) { old.remove(); return; }
      document.body.appendChild(renderPanel());
    };
    document.body.appendChild(btn);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountLauncher);
  } else {
    mountLauncher();
  }
})();
