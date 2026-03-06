const API_BASE = 'http://localhost:8000';

export async function selectFolder(path) {
    const res = await fetch(`${API_BASE}/api/folder/select`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
    });
    return res.json();
}

export async function browseFolder(path) {
    const res = await fetch(`${API_BASE}/api/folder/browse`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
    });
    return res.json();
}

export async function previewFile(path, workingDir) {
    const res = await fetch(
        `${API_BASE}/api/file/preview?path=${encodeURIComponent(path)}&working_dir=${encodeURIComponent(workingDir)}`
    );
    return res.json();
}

export async function getDrives() {
    const res = await fetch(`${API_BASE}/api/folder/drives`);
    return res.json();
}

export async function getCwd() {
    const res = await fetch(`${API_BASE}/api/folder/cwd`);
    return res.json();
}

export async function getConversations() {
    const res = await fetch(`${API_BASE}/api/conversations`);
    return res.json();
}

export async function getConversation(id) {
    const res = await fetch(`${API_BASE}/api/conversations/${id}`);
    return res.json();
}

export async function deleteConversation(id) {
    const res = await fetch(`${API_BASE}/api/conversations/${id}`, { method: 'DELETE' });
    return res.json();
}
