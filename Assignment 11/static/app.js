const state = {
  conversationId: null,
  conversations: [],
};

const el = (id) => document.getElementById(id);
const thread = el('thread');
const docList = el('docList');
const convList = el('convList');
const uploadStatus = el('uploadStatus');

// ---------- upload ----------

const dropzone = el('dropzone');
const fileInput = el('fileInput');

dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.style.borderColor = '#7fa8a5'; });
dropzone.addEventListener('dragleave', () => { dropzone.style.borderColor = ''; });
dropzone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropzone.style.borderColor = '';
  if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files.length) uploadFiles(fileInput.files);
});

async function uploadFiles(fileList) {
  const formData = new FormData();
  for (const f of fileList) formData.append('files', f);

  uploadStatus.textContent = `Ingesting ${fileList.length} file(s)…`;
  uploadStatus.classList.remove('error');

  try {
    const res = await fetch('/api/upload', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.errors && data.errors.length) {
      uploadStatus.textContent = data.errors.map(e => `${e.filename}: ${e.error}`).join(' | ');
      uploadStatus.classList.add('error');
    } else {
      uploadStatus.textContent = `Ingested ${data.ingested.length} file(s).`;
    }
    loadDocuments();
  } catch (err) {
    uploadStatus.textContent = 'Upload failed: ' + err.message;
    uploadStatus.classList.add('error');
  }
  fileInput.value = '';
}

async function loadDocuments() {
  const res = await fetch('/api/documents');
  const docs = await res.json();
  if (!docs.length) {
    docList.innerHTML = '<li class="doc-empty">No sources yet</li>';
    return;
  }
  docList.innerHTML = docs.map(d => `
    <li class="doc-item">
      <div class="doc-name">${escapeHtml(d.filename)}</div>
      <div class="doc-meta">${d.source_type} · ${d.chunk_count} chunks</div>
    </li>
  `).join('');
}

// ---------- conversations ----------

el('newConvBtn').addEventListener('click', () => createConversation());

async function createConversation() {
  const res = await fetch('/api/conversations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  });
  const data = await res.json();
  state.conversationId = data.conversation_id;
  await loadConversations();
  renderThread([]);
}

async function loadConversations() {
  const res = await fetch('/api/conversations');
  state.conversations = await res.json();
  convList.innerHTML = state.conversations.map(c => `
    <li class="conv-item ${c.id === state.conversationId ? 'active' : ''}" data-id="${c.id}">
      ${c.title || 'Conversation #' + c.id}
    </li>
  `).join('');
  convList.querySelectorAll('.conv-item').forEach(item => {
    item.addEventListener('click', () => selectConversation(parseInt(item.dataset.id)));
  });
}

async function selectConversation(id) {
  state.conversationId = id;
  await loadConversations();
  const res = await fetch(`/api/conversations/${id}/messages`);
  const messages = await res.json();
  renderThread(messages);
}

// ---------- chat ----------

el('chatForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const input = el('chatInput');
  const message = input.value.trim();
  if (!message) return;

  if (!state.conversationId) await createConversation();

  input.value = '';
  appendMessage({ role: 'user', content: message });
  const typingEl = appendTyping();

  el('sendBtn').disabled = true;
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation_id: state.conversationId, message }),
    });
    const data = await res.json();
    typingEl.remove();
    if (!res.ok) {
      appendMessage({ role: 'assistant', content: 'Error: ' + (data.detail || 'request failed') });
    } else {
      appendMessage({ role: 'assistant', content: data.answer, sources: data.sources });
    }
  } catch (err) {
    typingEl.remove();
    appendMessage({ role: 'assistant', content: 'Error: ' + err.message });
  }
  el('sendBtn').disabled = false;
});

function renderThread(messages) {
  thread.innerHTML = '';
  if (!messages.length) {
    thread.innerHTML = `<div class="empty-state"><div class="empty-mark">§</div><p>Ask a question about your uploaded sources.</p></div>`;
    return;
  }
  messages.forEach(appendMessage);
}

function appendMessage(msg) {
  if (thread.querySelector('.empty-state')) thread.innerHTML = '';
  const wrap = document.createElement('div');
  wrap.className = `msg ${msg.role}`;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = msg.content;
  wrap.appendChild(bubble);

  if (msg.sources && msg.sources.length) {
    const src = document.createElement('div');
    src.className = 'sources';
    msg.sources.forEach(s => {
      const tag = document.createElement('span');
      tag.className = 'source-tag';
      tag.textContent = formatSource(s);
      src.appendChild(tag);
    });
    wrap.appendChild(src);
  }

  thread.appendChild(wrap);
  thread.scrollTop = thread.scrollHeight;
  return wrap;
}

function appendTyping() {
  const wrap = document.createElement('div');
  wrap.className = 'typing';
  wrap.textContent = 'thinking…';
  thread.appendChild(wrap);
  thread.scrollTop = thread.scrollHeight;
  return wrap;
}

function formatSource(s) {
  const m = s.metadata || {};
  if (s.source_type === 'pdf') return `${s.filename} · p.${m.page}`;
  if (s.source_type === 'confluence') return `${m.page_title || s.filename}`;
  if (s.source_type === 'csv') return `${s.filename} · rows ${m.row_start}-${m.row_end}`;
  return s.filename;
}

function escapeHtml(str) {
  const d = document.createElement('div');
  d.textContent = str;
  return d.innerHTML;
}

// ---------- init ----------

loadDocuments();
loadConversations().then(() => {
  if (state.conversations.length) {
    selectConversation(state.conversations[0].id);
  }
});
