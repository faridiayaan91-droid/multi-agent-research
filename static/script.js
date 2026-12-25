const $ = id => document.getElementById(id);
const steps = [...$('steps').children];
let current = null, tab = 'report', busy = false;

function load() {
  try { return JSON.parse(localStorage.getItem('research')) || []; }
  catch { return []; }
}
function save(item) {
  try { localStorage.setItem('research', JSON.stringify([item, ...load()].slice(0, 20))); }
  catch {}
}
function drawHistory() {
  $('history').replaceChildren(...load().map(item => {
    const b = document.createElement('button');
    b.textContent = item.topic;
    b.onclick = () => { if (!busy) { show(item); $('side').classList.remove('open'); } };
    return b;
  }));
}
function view(topic) {
  $('empty').hidden = true;
  $('result').hidden = false;
  $('output').hidden = true;
  $('question').textContent = topic;
  $('status').textContent = '';
  $('status').className = '';
  steps.forEach(s => s.className = '');
}
function show(item) {
  view(item.topic);
  current = item;
  steps.forEach(s => s.className = 'done');
  $('output').hidden = false;
  openTab('report');
}
function openTab(name) {
  tab = name;
  $('doc').innerHTML = DOMPurify.sanitize(marked.parse(current[name] || ''));
  $('doc').querySelectorAll('a').forEach(a => { a.target = '_blank'; a.rel = 'noopener'; });
  document.querySelectorAll('[data-tab]').forEach(b =>
    b.setAttribute('aria-selected', b.dataset.tab === name));
}

async function research() {
  const topic = $('topic').value.trim();
  if (!topic || busy) return;
  busy = true;
  $('send').disabled = true;
  $('topic').value = '';
  $('topic').style.height = '';
  view(topic);
  $('status').textContent = 'Working. This can take a few minutes.';
  try {
    const res = await fetch('/api/research', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ topic })
    });
    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const reader = res.body.getReader(), decoder = new TextDecoder();
    let buffer = '', finished = false;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines.filter(Boolean)) {
        const msg = JSON.parse(line);
        if (msg.error) throw new Error(msg.error);
        if ('step' in msg) {
          steps.forEach((s, i) => s.className = i < msg.step ? 'done' : i === msg.step ? 'active' : '');
        }
        if (msg.result) {
          finished = true;
          save(msg.result);
          drawHistory();
          show(msg.result);
        }
      }
    }
    if (!finished) throw new Error('Connection closed before the report was ready');
  } catch (e) {
    steps.forEach(s => s.classList.remove('active'));
    $('status').className = 'error';
    $('status').textContent = `${e.message}. Check the server logs, then try again.`;
    $('topic').value = topic;
  }
  busy = false;
  $('send').disabled = false;
}

$('send').onclick = research;
$('topic').onkeydown = e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); research(); }
};
$('topic').oninput = e => {
  e.target.style.height = 'auto';
  e.target.style.height = e.target.scrollHeight + 'px';
};
document.querySelectorAll('.ideas button').forEach(b =>
  b.onclick = () => { $('topic').value = b.textContent; research(); });
document.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => openTab(b.dataset.tab));
$('new').onclick = () => {
  if (busy) return;
  $('empty').hidden = false;
  $('result').hidden = true;
  $('side').classList.remove('open');
  $('topic').focus();
};
$('clear').onclick = () => {
  try { localStorage.removeItem('research'); } catch {}
  drawHistory();
};
$('menu').onclick = e => { e.stopPropagation(); $('side').classList.toggle('open'); };
document.querySelector('main').onclick = () => $('side').classList.remove('open');
$('copy').onclick = async () => {
  await navigator.clipboard.writeText(current[tab]);
  $('copy').textContent = 'Copied';
  setTimeout(() => $('copy').textContent = 'Copy', 1500);
};
$('download').onclick = () => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([current[tab]], { type: 'text/markdown' }));
  a.download = `${tab}.md`;
  a.click();
  URL.revokeObjectURL(a.href);
};

function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem('theme', t); } catch {}
}
$('theme').onclick = () =>
  setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
let saved;
try { saved = localStorage.getItem('theme'); } catch {}
setTheme(saved || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
drawHistory();