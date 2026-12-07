"""
Content System & Owner Content Studio Routes (/studio & /api/studio/* & /api/content/*).

Allows the owner to create, edit, validate, AI-check, and review data-driven
lessons, questions, reading passages, listening scripts, writing prompts,
speaking cues, mock sets, and missions.
"""

import hmac
import hashlib
import os
import time
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from backend.config import load_settings
from backend.engine.auth_token import get_auth_secret
from backend.engine.content_store import (
    ContentItem,
    ContentKind,
    ContentStore,
    ReviewStatus,
    run_structural_content_check,
)

router = APIRouter(tags=["content_studio"])

_store: Optional[ContentStore] = None


def get_content_store() -> ContentStore:
    global _store
    if _store is None:
        _store = ContentStore()
    return _store


def set_content_store(store: Optional[ContentStore]) -> None:
    global _store
    _store = store


def _create_studio_token() -> str:
    exp = int(time.time()) + 86400
    payload = f"studio_owner:{exp}"
    sig = hmac.new(get_auth_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def _verify_studio_token(token: str) -> bool:
    parts = token.split(":")
    if len(parts) != 3 or parts[0] != "studio_owner":
        return False
    try:
        exp = int(parts[1])
    except ValueError:
        return False
    if exp < time.time():
        return False
    payload = f"{parts[0]}:{parts[1]}"
    expected = hmac.new(get_auth_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(parts[2], expected)


def require_studio_owner(authorization: Optional[str] = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Studio owner authentication required")
    token = authorization[7:].strip()
    if not _verify_studio_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired studio session")
    return "studio_owner"


class StudioLoginRequest(BaseModel):
    password: str


@router.post("/api/studio/login")
async def studio_login(req: StudioLoginRequest):
    """Authenticate owner into Content Studio."""
    settings = load_settings()
    expected = settings.studio.owner_password
    if not expected:
        if os.environ.get("TEST_MODE", "").lower() in ("true", "1", "yes"):
            expected = "test-studio-pass"
        else:
            raise HTTPException(
                status_code=503,
                detail="STUDIO_OWNER_PASSWORD is not configured in server .env.",
            )
    if not hmac.compare_digest(req.password, expected):
        raise HTTPException(status_code=403, detail="Invalid studio password")
    return {"token": _create_studio_token(), "role": "owner"}


@router.get("/api/content/items")
async def list_public_content(
    kind: Optional[ContentKind] = None,
    exam_type: Optional[str] = None,
    skill: Optional[str] = None,
    review_status: Optional[ReviewStatus] = None,
):
    """Student-facing content feed. Always returns honest review_status and review_badge."""
    store = get_content_store()
    items = store.list_items(kind=kind, exam_type=exam_type, skill=skill, review_status=review_status)
    return [i.to_public_dict() for i in items]


@router.get("/api/content/items/{kind}/{item_id}")
async def get_public_content_item(kind: ContentKind, item_id: str):
    store = get_content_store()
    item = store.get_item(kind, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    return item.to_public_dict()


@router.get("/api/studio/items")
async def studio_list_items(
    kind: Optional[ContentKind] = None,
    exam_type: Optional[str] = None,
    skill: Optional[str] = None,
    review_status: Optional[ReviewStatus] = None,
    _: str = Depends(require_studio_owner),
):
    store = get_content_store()
    items = store.list_items(kind=kind, exam_type=exam_type, skill=skill, review_status=review_status)
    return [i.to_public_dict() for i in items]


@router.post("/api/studio/items")
async def studio_create_or_update_item(
    item: ContentItem,
    _: str = Depends(require_studio_owner),
):
    """Create or update a validated content item in draft/ai_checked/teacher_checked status."""
    store = get_content_store()
    saved = store.save_item(item)
    return saved.to_public_dict()


@router.post("/api/studio/items/{kind}/{item_id}/ai-check")
async def studio_run_ai_check(
    kind: ContentKind,
    item_id: str,
    _: str = Depends(require_studio_owner),
):
    """Run Content Loop structural validation and upgrade draft -> ai_checked if clean.

    Never auto-marks teacher_checked.
    """
    store = get_content_store()
    item = store.get_item(kind, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content item not found")
    issues = run_structural_content_check(item)
    if issues:
        item.review_status = ReviewStatus.DRAFT
        item.review_notes.append(f"AI check failed: {'; '.join(issues)}")
        store.save_item(item)
        return {"passed": False, "issues": issues, "item": item.to_public_dict()}

    if item.review_status == ReviewStatus.DRAFT:
        item.review_status = ReviewStatus.AI_CHECKED
    item.review_notes.append("AI structural Content Loop check passed.")
    store.save_item(item)
    return {"passed": True, "issues": [], "item": item.to_public_dict()}


@router.delete("/api/studio/items/{kind}/{item_id}")
async def studio_delete_item(
    kind: ContentKind,
    item_id: str,
    _: str = Depends(require_studio_owner),
):
    store = get_content_store()
    if not store.delete_item(kind, item_id):
        raise HTTPException(status_code=404, detail="Content item not found")
    return {"status": "deleted"}


_STUDIO_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Speakaboo Content Studio</title>
  <style>
    body { font-family: system-ui, sans-serif; background:#F7F5EE; color:#121116; margin:0; padding:24px; }
    .card { background:#fff; border:2px solid #121116; border-radius:16px; padding:20px; box-shadow:4px 5px 0 #121116; margin-bottom:20px; max-width:960px; }
    h1 { margin-top:0; }
    input, select, textarea { width:100%; padding:10px; border:2px solid #121116; border-radius:10px; margin:6px 0 12px; box-sizing:border-box; font-family:inherit; }
    button { background:#E8641C; color:#fff; border:2px solid #121116; border-radius:999px; padding:10px 18px; font-weight:700; cursor:pointer; box-shadow:3px 4px 0 #121116; }
    button.sec { background:#D4F03C; color:#121116; }
    .pill { display:inline-block; padding:3px 10px; border:1.5px solid #121116; border-radius:999px; font-size:12px; font-weight:700; background:#FFCC3D; }
    .row { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
    .hidden { display:none; }
  </style>
</head>
<body>
  <div class="card" id="loginCard">
    <h1>Speakaboo Content Studio</h1>
    <p>Owner login to add, edit, AI-check, and teacher-review IELTS &amp; fluency items.</p>
    <input id="pw" type="password" placeholder="Studio Owner Password">
    <button onclick="login()">Sign In</button>
    <p id="loginErr" style="color:#b00020"></p>
  </div>
  <div id="app" class="hidden">
    <div class="card">
      <h1>Content Editor</h1>
      <div class="row">
        <div><label>ID (slug)</label><input id="fId" placeholder="reading_urban_trees_q1"></div>
        <div><label>Kind</label><select id="fKind">
          <option value="lesson">lesson</option><option value="question">question</option>
          <option value="reading_passage">reading_passage</option><option value="listening_script">listening_script</option>
          <option value="writing_prompt">writing_prompt</option><option value="speaking_cue">speaking_cue</option>
          <option value="mock_set">mock_set</option><option value="mission">mission</option>
        </select></div>
      </div>
      <div class="row">
        <div><label>Exam Type</label><select id="fExam">
          <option value="ielts_academic">ielts_academic</option><option value="ielts_general">ielts_general</option>
          <option value="fluency">fluency</option>
        </select></div>
        <div><label>Review Status</label><select id="fStatus">
          <option value="draft">draft</option><option value="ai_checked">ai_checked</option><option value="teacher_checked">teacher_checked</option>
        </select></div>
      </div>
      <label>Title</label><input id="fTitle" placeholder="True / False / Not Given: Urban Parks">
      <label>Bangla Help Note</label><input id="fBangla" placeholder="প্যাসেজের তথ্যের সাথে মিলিয়ে দেখুন">
      <label>Body JSON</label><textarea id="fBody" rows="6">{"prompt":"Sample question","answer":"True","explanation":"Proved in paragraph 1."}</textarea>
      <button onclick="saveItem()">Save Item</button>
      <button class="sec" onclick="loadItems()">Refresh List</button>
      <p id="msg"></p>
    </div>
    <div class="card"><h2>Saved Items</h2><div id="items"></div></div>
  </div>
<script>
let tok = localStorage.getItem('studio_tok') || '';
if (tok) showApp();
async function login() {
  const res = await fetch('/api/studio/login', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({password:document.getElementById('pw').value})});
  const d = await res.json();
  if (!res.ok) { document.getElementById('loginErr').innerText = d.detail || 'Login failed'; return; }
  tok = d.token; localStorage.setItem('studio_tok', tok); showApp();
}
function showApp() { document.getElementById('loginCard').classList.add('hidden'); document.getElementById('app').classList.remove('hidden'); loadItems(); }
async function loadItems() {
  const res = await fetch('/api/studio/items', {headers:{'Authorization':'Bearer '+tok}});
  if (res.status === 401) { localStorage.removeItem('studio_tok'); location.reload(); return; }
  const items = await res.json();
  document.getElementById('items').innerHTML = items.map(i => `<div style="border-bottom:1px solid #ddd;padding:10px 0"><strong>${i.title}</strong> (${i.kind} · ${i.exam_type}) <span class="pill">${i.review_badge}</span> <button class="sec" onclick="aiCheck('${i.kind}','${i.id}')">Run AI Check</button></div>`).join('') || '<p>No items yet.</p>';
}
async function saveItem() {
  const payload = { id:fId.value, kind:fKind.value, exam_type:fExam.value, skill:'general', title:fTitle.value, review_status:fStatus.value, bangla_note:fBangla.value, body:JSON.parse(fBody.value) };
  const res = await fetch('/api/studio/items', {method:'POST', headers:{'Content-Type':'application/json','Authorization':'Bearer '+tok}, body:JSON.stringify(payload)});
  const d = await res.json();
  document.getElementById('msg').innerText = res.ok ? 'Saved: '+d.id+' ('+d.review_badge+')' : (d.detail || JSON.stringify(d));
  if (res.ok) loadItems();
}
async function aiCheck(kind, id) {
  const res = await fetch(`/api/studio/items/${kind}/${id}/ai-check`, {method:'POST', headers:{'Authorization':'Bearer '+tok}});
  const d = await res.json();
  alert(d.passed ? 'AI Check Passed!' : 'Issues: ' + d.issues.join(', '));
  loadItems();
}
</script>
</body>
</html>"""


@router.get("/studio", response_class=HTMLResponse)
async def studio_web_ui():
    """Owner Content Studio web page."""
    return HTMLResponse(content=_STUDIO_HTML)
