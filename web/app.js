'use strict';

const S = { people: [], person: localStorage.getItem('nrrb.person') || '', status: null, timer: null, setupFile: 'notes' };
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function api(path, body) {
  const opt = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
  const r = await fetch(path, opt);
  const j = await r.json().catch(() => ({ error: 'The app did not answer.' }));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

const STATUS_TEXT = { running: 'Working', blocked: 'Needs your decision', built: 'Built', failed: 'Failed', skipped: 'Skipped' };
function chip(b) {
  if (b.status === 'built') { const t = b.tracker_status || 'Resume-ready'; return `<span class="chip ${esc(t)}">${esc(t)}</span>`; }
  return `<span class="chip ${esc(b.status)}">${b.status === 'running' ? '<span class="spin"></span>' : ''}${esc(STATUS_TEXT[b.status] || b.status)}</span>`;
}
const pdfUrl = (name, dl) => `/files/${encodeURIComponent(S.person)}/${encodeURIComponent(name)}${dl ? '?download=1' : ''}`;
const personName = () => (S.people.find((p) => p.id === S.person) || {}).name || '';
const firstName = () => personName().split(' ')[0];

// ---------------------------------------------------------------- theme
// System (follow the computer) -> Light -> Dark, saved in this browser.
const THEMES = ['system', 'light', 'dark'];
const THEME_TEXT = { system: 'Theme: System', light: 'Theme: Light', dark: 'Theme: Dark' };
function applyTheme(t) {
  if (t === 'system') { delete document.documentElement.dataset.theme; localStorage.removeItem('nrrb.theme'); }
  else { document.documentElement.dataset.theme = t; localStorage.setItem('nrrb.theme', t); }
  $('#theme').textContent = THEME_TEXT[t];
}
function setupTheme() {
  const cur = localStorage.getItem('nrrb.theme') || 'system';
  applyTheme(THEMES.includes(cur) ? cur : 'system');
  $('#theme').onclick = () => {
    const now = localStorage.getItem('nrrb.theme') || 'system';
    applyTheme(THEMES[(THEMES.indexOf(now) + 1) % THEMES.length]);
  };
}

// ---------------------------------------------------------------- shell
async function boot() {
  setupTheme();
  [S.people, S.status] = await Promise.all([api('/api/people'), api('/api/status')]);
  const qp = new URLSearchParams(location.search).get('p');  // e.g. /?p=jane opens the people/jane side
  if (qp && S.people.some((p) => p.id === qp)) { S.person = qp; localStorage.setItem('nrrb.person', qp); }
  if (!S.people.some((p) => p.id === S.person)) S.person = (S.people[0] || {}).id || '';
  drawPeople();
  $('#foot').innerHTML = `Resumes are written by Claude Code following the <a href="https://github.com/riazshaik-nm/resume-pdf-engine" target="_blank" rel="noopener">resume-pdf-engine</a> repo's CLAUDE.md, and built and checked by its engine${S.status.engine_commit ? ' (repo ' + esc(S.status.engine_commit) + ')' : ''}. Everything stays on this computer except what Claude Code sends to Claude to write the resume.`;
  window.addEventListener('hashchange', route);
  route();
}
function drawPeople() {
  $('#people').innerHTML = S.people.map((p) => `<button data-p="${esc(p.id)}" class="${p.id === S.person ? 'on' : ''}">${esc(p.name.split(' ')[0])}</button>`).join('');
  $('#people').querySelectorAll('button').forEach((b) => b.onclick = () => {
    S.person = b.dataset.p; localStorage.setItem('nrrb.person', S.person); drawPeople();
    if (location.hash.startsWith('#build/')) location.hash = '#builds'; else route();
  });
}
function route() {
  clearTimeout(S.timer);
  const h = location.hash.slice(1) || 'new';
  const tab = h.startsWith('build/') ? 'builds' : h;
  document.querySelectorAll('#tabs a').forEach((a) => a.classList.toggle('on', a.dataset.tab === tab));
  const views = { new: viewNew, builds: viewBuilds, setup: viewSetup, tracker: viewTracker };
  if (h.startsWith('build/')) return viewBuild(h.slice(6));
  (views[h] || viewNew)().catch(showErr);
}
function showErr(e) { $('#main').innerHTML = `<div class="msg bad">${esc(e.message || e)}</div>`; }

// ---------------------------------------------------------------- new
async function viewNew() {
  const p = S.people.find((x) => x.id === S.person) || { ready: { ok: false, problems: ['No people set up.'], notes: [] } };
  const draft = JSON.parse(sessionStorage.getItem('nrrb.draft.' + S.person) || '{}');
  $('#main').innerHTML = `
    <h1>New resume for ${esc(firstName())}</h1>
    <p class="sub">Open the job posting, copy the whole description, and paste it here. Claude Code tailors ${esc(firstName())}'s resume to it following the repo's rules, and the engine checks the one-page PDF. It takes about 1 to 3 minutes.</p>
    ${p.ready.problems.map((x) => `<div class="msg bad">${esc(x)}</div>`).join('')}
    ${p.ready.notes.map((x) => `<div class="msg warn">${esc(x)} <a href="#setup">Open Setup</a></div>`).join('')}
    <form class="card" id="f">
      <div class="row">
        <div><label for="company">Company</label><input type="text" id="company" required value="${esc(draft.company)}"></div>
        <div><label for="role">Job title <span class="hint">as the posting writes it</span></label><input type="text" id="role" required value="${esc(draft.role)}"></div>
      </div>
      <label for="url">Link to the posting <span class="hint">optional, so you can open it again to apply</span></label>
      <input type="url" id="url" placeholder="https://..." value="${esc(draft.url)}">
      <label for="jd">Job description <span class="hint">paste everything: responsibilities, requirements, nice-to-haves</span></label>
      <textarea id="jd" rows="16" required>${esc(draft.jd)}</textarea>
      <label class="check"><input type="checkbox" id="cover" ${draft.cover ? 'checked' : ''}> Also write a cover letter</label>
      <div class="actions"><button class="btn" id="go" ${p.ready.ok ? '' : 'disabled'}>Build the resume</button><span id="err"></span></div>
    </form>`;
  const save = () => sessionStorage.setItem('nrrb.draft.' + S.person, JSON.stringify({ company: $('#company').value, role: $('#role').value, url: $('#url').value, jd: $('#jd').value, cover: $('#cover').checked }));
  $('#f').addEventListener('input', save);
  $('#f').onsubmit = async (e) => {
    e.preventDefault();
    $('#go').disabled = true; $('#err').innerHTML = '';
    try {
      const r = await api('/api/build', { person: S.person, company: $('#company').value, role: $('#role').value, url: $('#url').value, jd: $('#jd').value, cover: $('#cover').checked });
      sessionStorage.removeItem('nrrb.draft.' + S.person);
      location.hash = '#build/' + r.id;
    } catch (x) { $('#err').innerHTML = `<span class="msg bad">${esc(x.message)}</span>`; $('#go').disabled = false; }
  };
}

// ---------------------------------------------------------------- list
async function viewBuilds() {
  const rows = await api('/api/builds?person=' + encodeURIComponent(S.person));
  $('#main').innerHTML = `
    <h1>${esc(firstName())}'s resumes</h1>
    <p class="sub">One resume per job. Open one to download it, open the posting, apply, then mark it Applied.</p>
    <div class="card">${rows.length ? `
      <table><thead><tr><th>Made</th><th>Company</th><th>Job</th><th>Status</th><th></th></tr></thead><tbody>
      ${rows.map((b) => `<tr class="click" data-id="${esc(b.id)}"><td>${esc((b.created || '').slice(0, 10))}</td><td>${esc(b.company)}</td><td>${esc(b.role)}</td><td>${chip(b)}</td>
        <td>${b.resume_pdf ? `<a href="${pdfUrl(b.resume_pdf, 1)}" onclick="event.stopPropagation()">Resume PDF</a>` : ''}</td></tr>`).join('')}
      </tbody></table>` : `<div class="empty">No resumes yet. <a href="#new">Build the first one</a>.</div>`}
    </div>`;
  document.querySelectorAll('tr.click').forEach((tr) => tr.onclick = () => location.hash = '#build/' + tr.dataset.id);
  if (rows.some((b) => b.status === 'running')) S.timer = setTimeout(() => location.hash === '#builds' && viewBuilds(), 4000);
}

// ---------------------------------------------------------------- one build
async function viewBuild(id, keepScroll) {
  let b;
  try { b = await api(`/api/build?person=${encodeURIComponent(S.person)}&id=${encodeURIComponent(id)}`); }
  catch (e) { return showErr(e); }
  const y = window.scrollY;
  const running = b.status === 'running';
  // While polling, redraw only when something changed (keeps the PDF preview and typing steady).
  if (keepScroll && S.drawn === id + '|' + b.updated) {
    if (running) S.timer = setTimeout(() => location.hash === '#build/' + id && viewBuild(id, true), 2500);
    return;
  }
  S.drawn = id + '|' + b.updated;
  const qRunning = running && b.mode === 'questions';
  const head = `
    <p class="sub" style="margin:0 0 4px"><a href="#builds">&larr; All resumes</a></p>
    <h1>${esc(b.role)} at ${esc(b.company)}</h1>
    <p class="sub">${chip(b)} &nbsp; Made ${esc(b.created)}${b.applied_on ? ' &middot; applied ' + esc(b.applied_on) : ''}${b.url ? ` &middot; <a href="${esc(b.url)}" target="_blank" rel="noopener">Open the job posting</a>` : ''}</p>`;

  let body = '';
  if (running && !qRunning) {
    body = `<div class="card"><h2><span class="spin"></span>Claude Code is working on it</h2><p class="sub">You can leave this page; it keeps going. Steps so far:</p>${eventsHtml(b)}
      <div class="actions"><button class="btn danger" id="stop">Stop</button></div></div>`;
  } else if (b.status === 'blocked') {
    body = `<div class="card"><h2>Claude Code stopped to ask you first</h2>
      <p class="sub">The repo's rules say not to build when the posting has a hard requirement ${esc(firstName())} may not meet, or when there is an earlier application to the same place.</p>
      <div class="msg warn reply">${md(b.reply)}</div>
      <div class="actions"><button class="btn" data-d="build">Build it anyway</button><button class="btn light" data-d="skip">Skip this job</button></div></div>
      ${detailsCard(b)}`;
  } else if (b.status === 'failed' || b.status === 'skipped') {
    body = `<div class="card">${b.status === 'skipped' ? '<h2>Skipped</h2><p class="sub">Logged in the tracker as a skip. Nothing was built.</p>' : '<h2>This build did not finish</h2>'}
      ${b.error ? `<div class="msg bad">${esc(b.error)}</div>` : ''}${b.reply ? `<div class="msg ${b.status === 'skipped' ? 'ok' : 'warn'} reply">${md(b.reply)}</div>` : ''}
      <div class="actions">${b.status === 'failed' ? '<button class="btn" id="again">Try again with the same posting</button>' : ''}<button class="btn danger" id="rm">Remove from my list</button></div></div>
      ${detailsCard(b)}`;
  } else if (b.status === 'built') {
    const st = b.tracker_status || 'Resume-ready';
    body = `
      <div class="split">
        <div>
          <div class="card">
            <h2>Apply with it</h2>
            <div class="actions" style="margin-top:4px">
              <a class="btn" href="${pdfUrl(b.resume_pdf, 1)}">Download resume PDF</a>
              ${b.cl_pdf ? `<a class="btn light" href="${pdfUrl(b.cl_pdf, 1)}">Download cover letter</a>` : ''}
            </div>
            ${b.url ? `<div class="actions"><a class="btn light" href="${esc(b.url)}" target="_blank" rel="noopener">Open the job posting</a></div>` : ''}
            <label for="st">Where this application stands</label>
            <select id="st">${S.status.statuses.map((s) => `<option ${s === st ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select>
            <p class="sub" style="margin:6px 0 0;font-size:13px">Pick Applied after you submit. It updates the repo's tracker too.</p>
          </div>
          <div class="card"><h2>Claude Code's note</h2><div class="reply">${md(b.reply || '(none)')}</div></div>
          <div class="card"><h2>Engine checks</h2>${checksHtml(b.checks)}
            ${(b.keywords || []).length ? `<label>Posting keywords it checked</label><div class="kw">${b.keywords.map((k) => `<span>${esc(k)}</span>`).join('')}</div>` : ''}</div>
          <div class="card answers"><h2>Questions on the application form</h2>
            <p class="sub" style="font-size:13.5px">Paste questions like "Why are you interested in this role?" and Claude Code answers each in 5 lines or fewer, from this resume and ${esc(firstName())}'s notes.</p>
            ${(b.answers || []).map((a) => `<div class="q">${esc(a.q)}</div><div class="a">${a.done ? md(a.a) : '<span class="spin"></span>Writing answers...'}</div>`).join('')}
            <textarea id="qs" rows="5" placeholder="Paste one or more questions" ${qRunning ? 'disabled' : ''}></textarea>
            <div class="actions"><button class="btn light" id="ask" ${qRunning ? 'disabled' : ''}>Answer these</button></div>
          </div>
          <details class="card"><summary>Steps Claude Code took</summary>${eventsHtml(b)}</details>
          <div class="actions"><button class="btn danger" id="rm">Remove from my list</button></div>
        </div>
        <div>
          ${b.cl_pdf ? `<div class="setup-tabs"><button class="on" data-pdf="${esc(b.resume_pdf)}">Resume</button><button data-pdf="${esc(b.cl_pdf)}">Cover letter</button></div>` : ''}
          <iframe class="pdf" id="pdf" src="${pdfUrl(b.resume_pdf)}#view=FitH" title="Resume PDF"></iframe>
        </div>
      </div>`;
  }
  $('#main').innerHTML = head + body;
  if (keepScroll) window.scrollTo(0, y);

  const on = (sel, fn) => { const el = $(sel); if (el) el.onclick = fn; };
  on('#stop', async () => { await api('/api/build/stop', { person: S.person, id }).catch(alertErr); viewBuild(id); });
  document.querySelectorAll('[data-d]').forEach((btn) => btn.onclick = async () => { btn.disabled = true; await api('/api/build/decide', { person: S.person, id, decision: btn.dataset.d }).catch(alertErr); viewBuild(id); });
  on('#rm', async () => { if (!confirm('Remove this from the list? The PDF files and the tracker line stay in the folder.')) return; await api('/api/build/remove', { person: S.person, id }).catch(alertErr); location.hash = '#builds'; });
  on('#again', async () => {
    try { const r = await api('/api/build', { person: S.person, company: b.company, role: b.role, url: b.url, jd: b.jd, cover: b.cover }); location.hash = '#build/' + r.id; } catch (e) { alertErr(e); }
  });
  on('#ask', async () => {
    const qs = $('#qs').value; if (!qs.trim()) return;
    try { await api('/api/build/questions', { person: S.person, id, questions: qs }); viewBuild(id, true); } catch (e) { alertErr(e); }
  });
  const sel = $('#st');
  if (sel) sel.onchange = async () => {
    try { const r = await api('/api/build/status', { person: S.person, id, status: sel.value }); if (!r.tracker_updated) alert('Saved here, but no matching line was found in the tracker file to update.'); viewBuild(id, true); } catch (e) { alertErr(e); }
  };
  document.querySelectorAll('[data-pdf]').forEach((btn) => btn.onclick = () => {
    document.querySelectorAll('[data-pdf]').forEach((x) => x.classList.toggle('on', x === btn));
    $('#pdf').src = pdfUrl(btn.dataset.pdf) + '#view=FitH';
  });
  if (running) S.timer = setTimeout(() => location.hash === '#build/' + id && viewBuild(id, true), 2500);
}
function alertErr(e) { alert(e.message || e); }
// Claude's replies use light Markdown: show **bold**, `code` and "- " lists as such.
function md(s) {
  return esc(s || '').split('\n').map((ln) => {
    let h = ln.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>');
    return /^\s*[-*] /.test(ln) ? '<span class="li">' + h.replace(/^\s*[-*] /, '') + '</span>' : h;
  }).join('\n');
}
function eventsHtml(b) {
  const ev = b.events || [];
  return `<ul class="events">${ev.map((e) => `<li><span class="t">${esc(e.t)}</span>${esc(e.text)}</li>`).join('')}</ul>`;
}
function checksHtml(c) {
  if (!c) return '<p class="sub">Not run yet.</p>';
  const lines = c.lines.map((l) => `<span class="${/\[ERROR\]|FAILED/.test(l) ? 'e' : /\[WARN\]/.test(l) ? 'w' : ''}">${esc(l.trim())}</span>`).join('\n');
  return `<div class="msg ${c.ok ? 'ok' : 'bad'}" style="margin-top:0">${c.ok ? 'Passed: one page, layout and ATS checks.' : 'The engine reported an error.'}</div><pre class="checks">${lines}</pre>`;
}
function detailsCard(b) {
  return `<details class="card"><summary>Steps Claude Code took</summary>${eventsHtml(b)}</details>
    <details class="card"><summary>The job description you pasted</summary><div class="reply" style="margin-top:10px">${esc(b.jd)}</div></details>`;
}

// ---------------------------------------------------------------- setup
const SETUP = {
  notes: ['candidate_notes.md', 'The facts sheet Claude Code reads before every build: titles, years, the only numbers it may use, tools that can be claimed, what must never be claimed, stories for screening questions. Fill in the lines marked FILL IN.'],
  bullet_bank: ['bullet_bank.json', 'Every accomplishment once, with a short key. Claude Code picks keys per job, or rewords one for a posting while keeping the facts. Copied from the master resume.'],
  profile: ['profile.json', 'Name, contact line and education, printed at the top and bottom of every resume. Leave a field "" to hide it.'],
};
async function viewSetup() {
  const d = await api('/api/setup?person=' + encodeURIComponent(S.person));
  const f = S.setupFile; const [fname, help] = SETUP[f];
  $('#main').innerHTML = `
    <h1>${esc(firstName())}'s setup</h1>
    <p class="sub">These are the repo's own input files, kept in ${esc(firstName())}'s private folder. Every claim and number on a resume has to come from them.</p>
    ${d.ready.problems.map((x) => `<div class="msg bad">${esc(x)}</div>`).join('')}${d.ready.notes.map((x) => `<div class="msg warn">${esc(x)}</div>`).join('')}
    <div class="setup-tabs">${Object.keys(SETUP).map((k) => `<button data-f="${k}" class="${k === f ? 'on' : ''}">${SETUP[k][0]}</button>`).join('')}</div>
    <div class="card"><p class="sub" style="margin-bottom:10px">${esc(help)}</p>
      <textarea class="code" id="txt" rows="30" spellcheck="${f === 'notes'}">${esc(d[f])}</textarea>
      <div class="actions"><button class="btn" id="save">Save ${esc(fname)}</button><span id="saved"></span></div></div>`;
  document.querySelectorAll('[data-f]').forEach((b) => b.onclick = () => { S.setupFile = b.dataset.f; viewSetup(); });
  $('#save').onclick = async () => {
    try {
      await api('/api/setup', { person: S.person, file: f, content: $('#txt').value });
      S.people = await api('/api/people');
      $('#saved').innerHTML = '<span class="msg ok">Saved.</span>';
      setTimeout(viewSetup, 900);
    } catch (e) { $('#saved').innerHTML = `<span class="msg bad">${esc(e.message)}</span>`; }
  };
}

// ---------------------------------------------------------------- tracker
async function viewTracker() {
  const d = await api('/api/tracker?person=' + encodeURIComponent(S.person));
  $('#main').innerHTML = `<h1>${esc(firstName())}'s application tracker</h1>
    <p class="sub">The repo's own log (tracker/applications_tracker.txt). Claude Code adds a line for every resume and every skipped job; the status picker on a resume changes its line here.</p>
    <pre class="tracker">${esc(d.text)}</pre>`;
}

boot().catch(showErr);
