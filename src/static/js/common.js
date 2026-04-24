// ── Alert / Confirm 模态框 ────────────────────────────────

let alertCallback = null;

function showAlert(message, title = '提示', callback = null) {
    const modal = document.getElementById('alert-modal');
    document.getElementById('alert-title').textContent = title;
    document.getElementById('alert-message').textContent = message;
    document.getElementById('alert-cancel').classList.add('hidden');
    document.getElementById('alert-confirm').textContent = '确定';
    alertCallback = callback;
    modal.classList.add('active');
}

function showConfirm(message, title = '确认', callback) {
    const modal = document.getElementById('alert-modal');
    document.getElementById('alert-title').textContent = title;
    document.getElementById('alert-message').textContent = message;
    document.getElementById('alert-cancel').classList.remove('hidden');
    document.getElementById('alert-confirm').textContent = '确定';
    alertCallback = callback;
    modal.classList.add('active');
}

function closeAlert(result) {
    const modal = document.getElementById('alert-modal');
    modal.classList.remove('active');
    if (alertCallback) {
        alertCallback(result);
        alertCallback = null;
    }
}

// 绑定按钮事件（页面加载后自动绑定）
document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('alert-confirm')?.addEventListener('click', () => closeAlert(true));
    document.getElementById('alert-cancel')?.addEventListener('click', () => closeAlert(false));
});

// ── 状态显示工具 ──────────────────────────────────────────

function showStatus(elementId, message, type) {
    const status = document.getElementById(elementId);
    status.className = `status ${type}`;
    status.classList.remove('hidden');
    if (type === 'loading') {
        status.innerHTML = `<div class="spinner"></div><span>${message}</span>`;
    } else {
        status.innerHTML = `<span>${message}</span>`;
    }
}

function showProgress(elementId, show) {
    const progress = document.getElementById(elementId);
    if (show) {
        progress.classList.remove('hidden');
    } else {
        progress.classList.add('hidden');
    }
}
