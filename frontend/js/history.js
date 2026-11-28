/**
 * Battery Assembly Vision - History Module
 */

async function loadHistory() {
  const tbody = document.getElementById('history-tbody');
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="9" class="text-muted" style="text-align:center;padding:24px"><div class="spinner" style="margin:0 auto"></div></td></tr>`;

  try {
    const res = await fetch('/api/v1/history?limit=100');
    const data = await res.json();
    renderHistoryTable(data.entries || []);
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9" class="text-muted" style="text-align:center;padding:24px">Failed to load history.</td></tr>`;
  }
}

function renderHistoryTable(entries) {
  const tbody = document.getElementById('history-tbody');

  if (!entries.length) {
    tbody.innerHTML = `<tr><td colspan="9" class="text-muted" style="text-align:center;padding:32px">No inspection history. Run an image or video inspection first.</td></tr>`;
    return;
  }

  tbody.innerHTML = entries.map(e => `
    <tr>
      <td class="text-mono text-xs" style="color:var(--accent-teal)">${e.inspection_id}</td>
      <td style="color:var(--text-secondary);font-size:12px;white-space:nowrap">${formatTime(e.timestamp)}</td>
      <td style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${e.input_file}">${e.input_file}</td>
      <td>${typeBadge(e.input_type)}</td>
      <td class="text-mono text-xs" style="max-width:100px;overflow:hidden;text-overflow:ellipsis;color:var(--text-secondary)">${(e.model_used || '—').split('/').pop()}</td>
      <td class="text-teal text-mono">${e.total_detections}</td>
      <td class="text-mono">${(e.processing_time_ms || 0).toFixed(0)}</td>
      <td>${statusBadge(e.status)}</td>
      <td>
        <div style="display:flex;gap:6px">
          ${e.annotated_file ? `<a class="btn btn-secondary btn-sm" href="/api/v1/outputs/${e.annotated_file}" download title="Download annotated">⬇️</a>` : ''}
          <a class="btn btn-secondary btn-sm" href="/api/v1/exports/${e.inspection_id}.json" download title="JSON export">📄</a>
          <a class="btn btn-secondary btn-sm" href="/api/v1/exports/${e.inspection_id}.csv" download title="CSV export">📊</a>
        </div>
      </td>
    </tr>
  `).join('');
}
