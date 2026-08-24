const $ = (id) => document.getElementById(id);

const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;'
}[character]));

const pill = (value) => `<span class="pill pill-${escapeHtml(value)}">${escapeHtml(value)}</span>`;

async function getJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Request failed');
  return data;
}

function fillSelect(id, values, firstLabel) {
  const element = $(id);
  if (!element) return;
  const current = element.value;
  element.innerHTML = `<option value="">${firstLabel}</option>` + values
    .map((value) => `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`)
    .join('');
  if (values.includes(current)) element.value = current;
}

async function loadOptions() {
  try {
    const options = await getJson('/api/options');
    fillSelect('cityFilter', options.cities, 'All Pakistan cities');
    fillSelect('complaintsCityFilter', options.cities, 'All cities');
    fillSelect('incidentsCityFilter', options.cities, 'All cities');
    fillSelect('warningsCityFilter', options.cities, 'All cities');
    fillSelect('submitCity', options.cities, 'Select a Pakistan city');
    fillSelect('submitPlaceType', options.place_types, 'Select place type');
    fillSelect('complaintsPlaceFilter', options.place_types, 'All place types');
  } catch (error) {
    console.error(error);
  }
}

function renderMetrics(counts) {
  const items = [
    ['Total reports', counts.total, ''],
    ['Critical priority', counts.critical, 'red'],
    ['High priority', counts.high, 'accent'],
    ['Active incidents', counts.active_incidents, 'teal'],
    ['Early warnings', counts.early_warnings, 'accent'],
    ['Resolved', counts.resolved, 'green']
  ];
  $('metrics').innerHTML = items.map(([label, value, style]) => `
    <div class="metric ${style}">
      <div class="metric-label">${label}</div>
      <div class="metric-value">${value}</div>
    </div>`).join('');
}

function renderBars(target, entries) {
  const element = $(target);
  if (!element) return;
  const max = Math.max(1, ...entries.map((item) => item.value));
  element.innerHTML = entries.length ? entries.map((item) => `
    <div class="bar-row">
      <span class="bar-label" title="${escapeHtml(item.label)}">${escapeHtml(item.label)}</span>
      <span class="bar-track"><span class="bar-fill" style="width:${Math.max(3, item.value / max * 100)}%"></span></span>
      <span class="bar-count">${item.value}</span>
    </div>`).join('') : '<div class="empty">No data for this view.</div>';
}

function renderTrend(entries) {
  const svg = $('trendChart');
  if (!svg) return;
  const values = entries.map((item) => item.value);
  const max = Math.max(1, ...values);
  const chartLeft = 45;
  const chartTop = 16;
  const chartBottom = 185;
  const chartWidth = 815;
  const chartHeight = chartBottom - chartTop;
  const gap = entries.length ? 5 : 0;
  const barWidth = entries.length ? Math.max(4, (chartWidth - gap * (entries.length - 1)) / entries.length) : 0;
  const grid = [0, 1, 2, 3, 4].map((index) => {
    const y = chartBottom - index * (chartHeight / 4);
    const value = Math.round(max * index / 4);
    return `<line x1="${chartLeft}" y1="${y}" x2="870" y2="${y}" stroke="#e1e7eb"/><text x="36" y="${y + 3}" text-anchor="end">${value}</text>`;
  }).join('');
  const bars = entries.map((item, index) => {
    const height = item.value ? Math.max(4, item.value / max * chartHeight) : 2;
    const x = chartLeft + index * (barWidth + gap);
    const y = chartBottom - height;
    const showLabel = index % Math.max(1, Math.ceil(entries.length / 8)) === 0 || index === entries.length - 1;
    return `<rect x="${x}" y="${y}" width="${barWidth}" height="${height}" rx="2" fill="#e4745a"><title>${item.label}: ${item.value} reports</title></rect>${showLabel ? `<text x="${x + barWidth / 2}" y="207" text-anchor="middle">${item.label.slice(5)}</text>` : ''}`;
  }).join('');
  svg.innerHTML = `<g fill="#8b9892" font-size="10">${grid}</g><g>${bars}</g>`;
  const total = entries.reduce((sum, item) => sum + item.value, 0);
  if ($('trendTotal')) $('trendTotal').textContent = `${total} reports shown`;
}

function renderWarnings(warnings) {
  const target = $('warningList');
  if (!target) return;
  target.innerHTML = warnings.length ? warnings.slice(0, 8).map((item, index) => `
    <button class="warning-item" type="button" data-warning-index="${index}">
      <strong>${escapeHtml(item.issue)} · ${escapeHtml(item.city)}</strong>
      <span>${escapeHtml(item.location)} · ${escapeHtml(item.risk)} risk · +${escapeHtml(item.growth_percent)}% · ${item.current_count} recent reports</span>
    </button>`).join('') : '<div class="empty">No unusual activity detected.</div>';
  target.querySelectorAll('[data-warning-index]').forEach((button) => button.addEventListener('click', () => showWarning(warnings[Number(button.dataset.warningIndex)])));
}

function renderComplaintRows(items) {
  const target = $('complaintTable');
  if (!target) return;
  target.innerHTML = items.length ? items.map((item) => `
    <tr data-id="${escapeHtml(item.complaint_id)}">
      <td><strong>${escapeHtml(item.complaint_id)}</strong></td>
      <td>${escapeHtml(item.city)}</td>
      <td>${escapeHtml(item.place_type)}</td>
      <td>${escapeHtml(item.category)}</td>
      <td>${escapeHtml(item.location)}</td>
      <td>${pill(item.priority)}</td>
      <td>${escapeHtml(item.status)}</td>
      <td>${escapeHtml(item.created_at.slice(0, 10))}</td>
    </tr>`).join('') : '<tr><td colspan="8" class="empty">No complaints match this filter.</td></tr>';
  target.querySelectorAll('tr[data-id]').forEach((row) => row.addEventListener('click', () => showDetail(row.dataset.id)));
}

function renderIncidentRows(items) {
  const target = $('incidentTable');
  if (!target) return;
  target.innerHTML = items.length ? items.map((item, index) => `
    <tr data-incident-index="${index}">
      <td><strong>${escapeHtml(item.incident_id)}</strong></td>
      <td>${escapeHtml(item.city)}</td>
      <td>${escapeHtml(item.title)}</td>
      <td>${escapeHtml(item.place_type)}</td>
      <td>${item.complaint_count}</td>
      <td>${pill(item.priority)}</td>
      <td>${escapeHtml(item.trend)}</td>
      <td>${escapeHtml(item.status)}</td>
    </tr>`).join('') : '<tr><td colspan="8" class="empty">No related incidents found for this view.</td></tr>';
  target.querySelectorAll('tr[data-incident-index]').forEach((row) => row.addEventListener('click', () => showIncident(items[Number(row.dataset.incidentIndex)])));
}

function showIncident(item) {
  $('detailContent').innerHTML = `<p class="section-kicker">INCIDENT DETAIL · ${escapeHtml(item.incident_id)}</p><h2 class="detail-title">${escapeHtml(item.title)}</h2><p class="context-line">${escapeHtml(item.city)} · ${escapeHtml(item.place_type)} · ${escapeHtml(item.location)}</p><div class="detail-grid"><div class="detail-stat"><small>Reports grouped</small><strong>${item.complaint_count}</strong></div><div class="detail-stat"><small>Priority</small><strong>${pill(item.priority)}</strong></div><div class="detail-stat"><small>Trend</small><strong>${escapeHtml(item.trend)}</strong></div><div class="detail-stat"><small>Status</small><strong>${escapeHtml(item.status)}</strong></div><div class="detail-stat"><small>First reported</small><strong>${escapeHtml(item.first_reported)}</strong></div><div class="detail-stat"><small>Latest report</small><strong>${escapeHtml(item.latest_report)}</strong></div></div><div class="reason-box"><strong>Why are these reports grouped?</strong><br>They share a category and city, and meet CivicPulse similarity, place, location, and 45-day time-proximity rules.</div><h3>Complaint records in this incident</h3>${item.complaint_ids.map((id) => `<div class="similar-row"><strong>${escapeHtml(id)}</strong><br><small>Select the complaint on the Complaints page to read its full analysis.</small></div>`).join('')}`;
  $('detailModal').classList.remove('hidden');
}

function showWarning(item) {
  $('detailContent').innerHTML = `<p class="section-kicker">WARNING DETAIL</p><h2 class="detail-title">Potential emerging problem detected</h2><p class="context-line">${escapeHtml(item.issue)} · ${escapeHtml(item.city)} · ${escapeHtml(item.location)}</p><div class="detail-grid"><div class="detail-stat"><small>Risk</small><strong>${pill(item.risk)}</strong></div><div class="detail-stat"><small>Recent reports</small><strong>${item.current_count}</strong></div><div class="detail-stat"><small>Growth</small><strong>+${escapeHtml(item.growth_percent)}%</strong></div><div class="detail-stat"><small>Normal average</small><strong>${escapeHtml(item.normal_average)}</strong></div><div class="detail-stat"><small>Issue</small><strong>${escapeHtml(item.issue)}</strong></div><div class="detail-stat"><small>City</small><strong>${escapeHtml(item.city)}</strong></div></div><div class="reason-box"><strong>Reason</strong><br>${escapeHtml(item.reason)}</div><p class="muted">This is a statistical review signal, not a prediction or emergency alert.</p>`;
  $('detailModal').classList.remove('hidden');
}

async function showDetail(id) {
  try {
    const item = await getJson(`/api/complaints/${encodeURIComponent(id)}`);
    const analysis = item.analysis;
    $('detailContent').innerHTML = `<p class="section-kicker">COMPLAINT ANALYSIS · ${escapeHtml(item.complaint_id)}</p><h2 class="detail-title">${escapeHtml(analysis.category)} issue</h2><p class="muted">${escapeHtml(item.description)}</p><p class="context-line">${escapeHtml(item.city)} · ${escapeHtml(item.place_type)} · ${escapeHtml(item.place_name || item.location)}</p><div class="detail-grid"><div class="detail-stat"><small>Match score</small><strong>${analysis.match_score}% · ${escapeHtml(analysis.match_label)}</strong></div><div class="detail-stat"><small>Severity</small><strong>${pill(analysis.severity.level)} · ${analysis.severity.score}/100</strong></div><div class="detail-stat"><small>Priority</small><strong>${pill(analysis.priority.level)} · ${analysis.priority.score}/100</strong></div><div class="detail-stat"><small>Urgency</small><strong>${pill(analysis.urgency.level)}</strong></div><div class="detail-stat"><small>Department</small><strong>${escapeHtml(analysis.department)}</strong></div><div class="detail-stat"><small>Extracted location</small><strong>${escapeHtml(analysis.extracted.location)}</strong></div><div class="detail-stat"><small>Duration</small><strong>${escapeHtml(analysis.extracted.duration_text)}</strong></div><div class="detail-stat"><small>Affected people</small><strong>${analysis.extracted.affected_people}</strong></div><div class="detail-stat"><small>Signals</small><strong>${escapeHtml(analysis.matched_signals.join(', ') || 'None')}</strong></div></div><div class="reason-box"><strong>Why this priority?</strong><br>${escapeHtml(analysis.priority_explanation)}</div><p><strong>Summary:</strong> ${escapeHtml(analysis.summary)}</p><h3>Similar complaints</h3>${item.similar_complaints.length ? item.similar_complaints.map((match) => `<div class="similar-row"><strong>${escapeHtml(match.complaint_id)}</strong> · ${match.similarity}% similar · ${escapeHtml(match.location)}<br><small>${escapeHtml(match.description)}</small></div>`).join('') : '<p class="muted">No sufficiently similar previous complaints.</p>'}${item.related_incident ? `<h3>Related incident</h3><div class="reason-box"><strong>${escapeHtml(item.related_incident.incident_id)} · ${escapeHtml(item.related_incident.title)}</strong><br>${item.related_incident.complaint_count} related reports · ${escapeHtml(item.related_incident.priority)} priority · ${escapeHtml(item.related_incident.status)}</div>` : ''}<p class="muted">${escapeHtml(analysis.urgency.disclaimer)}</p>`;
    $('detailModal').classList.remove('hidden');
  } catch (error) {
    alert(error.message);
  }
}

async function loadOverview() {
  const city = $('cityFilter')?.value || '';
  const data = await getJson(`/api/dashboard?city=${encodeURIComponent(city)}`);
  renderMetrics(data.counts);
  renderTrend(data.trends.daily);
  renderBars('categoryChart', data.trends.category);
  renderBars('priorityChart', data.trends.priority);
  renderBars('locationChart', data.trends.location);
  renderWarnings(data.warnings);
  if ($('overviewWarningCount')) $('overviewWarningCount').textContent = data.warnings.length;
  renderComplaintRows(data.recent_complaints);
  const comparison = data.trends.period_comparison;
  $('periodComparison').textContent = `This week ${comparison.current_week} · ${comparison.change_percent >= 0 ? '+' : ''}${comparison.change_percent}% vs previous`;
}

async function loadComplaints() {
  const city = $('complaintsCityFilter')?.value || '';
  const place = $('complaintsPlaceFilter')?.value || '';
  const priority = $('complaintsPriorityFilter')?.value || '';
  const data = await getJson(`/api/complaints?city=${encodeURIComponent(city)}&place_type=${encodeURIComponent(place)}&priority=${encodeURIComponent(priority)}&limit=200`);
  renderComplaintRows(data.complaints);
}

async function loadIncidents() {
  const city = $('incidentsCityFilter')?.value || '';
  const data = await getJson(`/api/incidents?city=${encodeURIComponent(city)}`);
  renderIncidentRows(data.incidents);
}

async function loadWarnings() {
  const city = $('warningsCityFilter')?.value || '';
  const data = await getJson(`/api/warnings?city=${encodeURIComponent(city)}`);
  renderWarnings(data.warnings);
}

function submissionResult(item) {
  const analysis = item.analysis;
  $('submissionResult').innerHTML = `<p class="section-kicker">SAVED AS ${escapeHtml(item.complaint_id)}</p><h2>${escapeHtml(analysis.category)} · ${pill(analysis.priority.level)}</h2><p class="context-line">${escapeHtml(item.city)} · ${escapeHtml(item.place_type)} · ${escapeHtml(item.place_name || item.location)}</p><div class="detail-grid"><div class="detail-stat"><small>Severity</small><strong>${pill(analysis.severity.level)}</strong></div><div class="detail-stat"><small>Urgency</small><strong>${pill(analysis.urgency.level)}</strong></div><div class="detail-stat"><small>Department</small><strong>${escapeHtml(analysis.department)}</strong></div></div><div class="reason-box">${escapeHtml(analysis.priority_explanation)}</div><button class="small-button" type="button" data-open-detail="${escapeHtml(item.complaint_id)}">Open full analysis</button>`;
  $('submissionResult').classList.remove('hidden');
  $('submissionResult').querySelector('[data-open-detail]').addEventListener('click', () => showDetail(item.complaint_id));
}

function wireCommon() {
  $('refreshButton')?.addEventListener('click', () => window.location.reload());
  document.querySelectorAll('[data-close]').forEach((button) => button.addEventListener('click', () => $(button.dataset.close).classList.add('hidden')));
  document.querySelectorAll('.modal').forEach((modal) => modal.addEventListener('click', (event) => { if (event.target === modal) modal.classList.add('hidden'); }));
}

async function init() {
  wireCommon();
  await loadOptions();
  if ($('metrics')) {
    $('cityFilter').addEventListener('change', loadOverview);
    await loadOverview();
  }
  if ($('complaintsCityFilter')) {
    ['complaintsCityFilter', 'complaintsPlaceFilter', 'complaintsPriorityFilter'].forEach((id) => $(id).addEventListener('change', loadComplaints));
    await loadComplaints();
  }
  if ($('incidentsCityFilter')) {
    $('incidentsCityFilter').addEventListener('change', loadIncidents);
    await loadIncidents();
  }
  if ($('warningsCityFilter')) {
    $('warningsCityFilter').addEventListener('change', loadWarnings);
    await loadWarnings();
  }
  if ($('complaintForm')) {
    $('complaintForm').addEventListener('submit', async (event) => {
      event.preventDefault();
      const message = $('formMessage');
      message.textContent = 'Analyzing report…';
      try {
        const result = await getJson('/api/complaints', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(Object.fromEntries(new FormData(event.target).entries())) });
        message.textContent = 'Saved successfully.';
        submissionResult(result);
        event.target.reset();
      } catch (error) {
        message.textContent = error.message;
      }
    });
  }
}

init();
