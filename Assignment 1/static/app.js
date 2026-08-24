const state = {
  specId: null,
  endpoints: [],
  activeKey: null,
};

// ---------- Element refs ----------

const uploadView = document.getElementById('upload-view');
const workingView = document.getElementById('working-view');
const jsonInput = document.getElementById('json-input');
const fileInput = document.getElementById('file-input');
const fileNameLabel = document.getElementById('file-name');
const uploadBtn = document.getElementById('upload-btn');
const uploadError = document.getElementById('upload-error');

const specMeta = document.getElementById('spec-meta');
const specTitle = document.getElementById('spec-title');
const specEndpointCount = document.getElementById('spec-endpoint-count');
const resetBtn = document.getElementById('reset-btn');

const endpointItems = document.getElementById('endpoint-items');

const resultEmpty = document.getElementById('result-empty');
const resultLoading = document.getElementById('result-loading');
const resultError = document.getElementById('result-error');
const resultContent = document.getElementById('result-content');

const resultMethod = document.getElementById('result-method');
const resultPath = document.getElementById('result-path');
const resultSummary = document.getElementById('result-summary');
const headersRequired = document.getElementById('headers-required');
const headersOptional = document.getElementById('headers-optional');
const sampleRequest = document.getElementById('sample-request');
const sampleResponse = document.getElementById('sample-response');
const errorScenarios = document.getElementById('error-scenarios');

// ---------- Helpers ----------

function endpointKey(ep) {
  return `${ep.method}::${ep.path}`;
}

function showResultState(stateName) {
  resultEmpty.classList.add('hidden');
  resultLoading.classList.add('hidden');
  resultError.classList.add('hidden');
  resultContent.classList.add('hidden');

  ({ empty: resultEmpty, loading: resultLoading, error: resultError, content: resultContent }[stateName]).classList.remove('hidden');
}

function renderHeaderList(el, items) {
  el.innerHTML = '';
  if (!items || items.length === 0) {
    el.innerHTML = '<li class="kv-empty">None</li>';
    return;
  }
  for (const h of items) {
    const li = document.createElement('li');
    li.innerHTML = `<span class="kv-name">${escapeHtml(h.name || '')}</span><span class="kv-desc">${escapeHtml(h.description || '')}</span>`;
    el.appendChild(li);
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function pretty(obj) {
  try {
    return JSON.stringify(obj, null, 2);
  } catch {
    return String(obj);
  }
}

// ---------- Upload flow ----------

fileInput.addEventListener('change', () => {
  if (fileInput.files.length > 0) {
    fileNameLabel.textContent = fileInput.files[0].name;
  }
});

uploadBtn.addEventListener('click', async () => {
  uploadError.classList.add('hidden');
  uploadBtn.disabled = true;
  uploadBtn.textContent = 'Parsing…';

  try {
    let response;
    if (fileInput.files.length > 0) {
      const formData = new FormData();
      formData.append('file', fileInput.files[0]);
      response = await fetch('/spec/upload', { method: 'POST', body: formData });
    } else {
      const text = jsonInput.value.trim();
      if (!text) {
        throw new Error('Paste a spec JSON or choose a file first.');
      }
      let parsedJson;
      try {
        parsedJson = JSON.parse(text);
      } catch {
        throw new Error('That doesn\'t look like valid JSON.');
      }
      response = await fetch('/spec/upload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(parsedJson),
      });
    }

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Failed to parse spec.');
    }

    state.specId = data.spec_id;
    state.endpoints = data.endpoints;

    specTitle.textContent = `${data.title} (v${data.version})`;
    specEndpointCount.textContent = `${data.endpoint_count} endpoint${data.endpoint_count === 1 ? '' : 's'}`;
    specMeta.classList.remove('hidden');

    renderEndpointList();

    uploadView.classList.add('hidden');
    workingView.classList.remove('hidden');
    showResultState('empty');
  } catch (err) {
    uploadError.textContent = err.message;
    uploadError.classList.remove('hidden');
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = 'Parse spec';
  }
});

resetBtn.addEventListener('click', () => {
  state.specId = null;
  state.endpoints = [];
  state.activeKey = null;
  jsonInput.value = '';
  fileInput.value = '';
  fileNameLabel.textContent = '';
  specMeta.classList.add('hidden');
  workingView.classList.add('hidden');
  uploadView.classList.remove('hidden');
});

// ---------- Endpoint list ----------

function renderEndpointList() {
  endpointItems.innerHTML = '';
  for (const ep of state.endpoints) {
    const li = document.createElement('li');
    li.className = 'endpoint-item';
    li.dataset.key = endpointKey(ep);
    li.innerHTML = `
      <span class="method-tag ${ep.method.toLowerCase()}">${ep.method}</span>
      <span class="path">${escapeHtml(ep.path)}</span>
    `;
    li.addEventListener('click', () => selectEndpoint(ep));
    endpointItems.appendChild(li);
  }
}

async function selectEndpoint(ep) {
  const key = endpointKey(ep);
  state.activeKey = key;

  document.querySelectorAll('.endpoint-item').forEach((el) => {
    el.classList.toggle('active', el.dataset.key === key);
  });

  showResultState('loading');

  try {
    const response = await fetch('/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ spec_id: state.specId, path: ep.path, method: ep.method }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Generation failed.');
    }
    renderResult(data);
    showResultState('content');
  } catch (err) {
    resultError.textContent = err.message;
    showResultState('error');
  }
}

function renderResult(data) {
  resultMethod.textContent = data.method;
  resultMethod.className = `method-badge ${data.method.toLowerCase()}`;
  resultPath.textContent = data.path;
  resultSummary.textContent = data.summary;

  renderHeaderList(headersRequired, data.headers.required);
  renderHeaderList(headersOptional, data.headers.optional);

  sampleRequest.textContent = data.sample_request ? pretty(data.sample_request) : '(no request body)';
  sampleResponse.textContent = pretty({ status: data.sample_response.status, body: data.sample_response.body });

  errorScenarios.innerHTML = '';
  if (!data.error_scenarios || data.error_scenarios.length === 0) {
    errorScenarios.innerHTML = '<p class="kv-empty">No error scenarios generated.</p>';
  } else {
    for (const scenario of data.error_scenarios) {
      const div = document.createElement('div');
      div.className = 'error-scenario';
      div.innerHTML = `
        <div class="error-scenario-header">
          <span class="error-status">${scenario.status}</span>
          <span>${escapeHtml(scenario.reason)}</span>
        </div>
        <pre>${escapeHtml(pretty(scenario.body))}</pre>
      `;
      errorScenarios.appendChild(div);
    }
  }
}
