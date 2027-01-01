import os, re, json, uuid, time, requests
from datetime import datetime, timedelta
LOG_PATH = os.path.join(os.path.dirname(__file__), "worklogs.json")
_CACHE = {"ts": 0.0, "logs": None}
def _now(): return datetime.utcnow() + timedelta(hours=7)
def drive_url(): return os.getenv("GDRIVE_LOG_URL", "").strip()
def _lload():
    try:
        if os.path.isfile(LOG_PATH):
            d = json.load(open(LOG_PATH, encoding="utf-8"))
            if isinstance(d, list): return d
    except Exception: pass
    return []
def _lsave(logs):
    try: json.dump(logs[-1000:], open(LOG_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception: pass
def load_logs(force=False):
    url = drive_url()
    if url:
        if not force and _CACHE["logs"] is not None and time.time() - _CACHE["ts"] < 4: return _CACHE["logs"]
        try:
            j = requests.get(url, timeout=12).json()
            if j.get("status") == "ok" and isinstance(j.get("logs"), list):
                _CACHE.update({"logs": j["logs"], "ts": time.time()}); _lsave(j["logs"]); return j["logs"]
        except Exception: pass
        if _CACHE["logs"] is not None: return _CACHE["logs"]
    return _lload()
def add_log(machine, date_str, task):
    now = _now()
    item = {"id": "wl_" + uuid.uuid4().hex[:10], "machine": (machine or "").strip(), "date": (date_str or now.strftime("%d/%m/%Y")).strip(), "time": now.strftime("%H:%M"), "task": (task or "").strip(), "ts": int(time.time())}
    url = drive_url()
    if url:
        try:
            j = requests.post(url, data=json.dumps({"action": "add", "item": item}, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "text/plain; charset=utf-8"}, timeout=15).json()
            if j.get("status") == "ok" and isinstance(j.get("logs"), list):
                _CACHE.update({"logs": j["logs"], "ts": time.time()}); _lsave(j["logs"]); return item, j["logs"], True
        except Exception: pass
    logs = _lload(); logs.append(item); _lsave(logs); _CACHE.update({"logs": logs, "ts": time.time()})
    return item, logs, False
def del_log(log_id):
    url = drive_url()
    if url:
        try:
            j = requests.post(url, data=json.dumps({"action": "del", "id": log_id}).encode("utf-8"), headers={"Content-Type": "text/plain; charset=utf-8"}, timeout=15).json()
            if j.get("status") == "ok" and isinstance(j.get("logs"), list):
                _CACHE.update({"logs": j["logs"], "ts": time.time()}); _lsave(j["logs"]); return j["logs"]
        except Exception: pass
    logs = [x for x in _lload() if x.get("id") != log_id]; _lsave(logs); _CACHE.update({"logs": logs, "ts": time.time()})
    return logs
def _pdate(msg):
    now, m = _now(), (msg or "").lower()
    if "hôm kia" in m or "hom kia" in m: return (now - timedelta(days=2)).strftime("%d/%m/%Y")
    if "hôm qua" in m or "hom qua" in m: return (now - timedelta(days=1)).strftime("%d/%m/%Y")
    dm = re.search(r'(?:ngày\s*)?(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?', m)
    if dm:
        dd, mm, yy = int(dm.group(1)), int(dm.group(2)), (int(dm.group(3)) if dm.group(3) else now.year)
        if yy < 100: yy += 2000
        if 1 <= dd <= 31 and 1 <= mm <= 12: return f"{dd:02d}/{mm:02d}/{yy}"
    return now.strftime("%d/%m/%Y")
def _pmach(msg):
    m = re.search(r'\b(máy|may|line|chuyền|chuyen|xe|bồn|bon)\s*(?:số|so)?\s*([0-9]+[a-zA-Z]?|[a-zA-Z][0-9]+)\b', msg or "", re.I)
    if not m: return ""
    k = m.group(1).lower()
    k = "Máy" if k in ("máy","may") else ("Chuyền" if k in ("chuyền","chuyen") else ("Bồn" if k in ("bồn","bon") else k.capitalize()))
    return f"{k} {m.group(2).upper()}"
def _ctask(msg):
    s = re.sub(r'^(?:lưu|ghi|thêm|chốt)?\s*(?:sổ\s*)?(?:nhật\s*ký|nhat\s*ky)\s*[:,\-]*\s*', '', (msg or "").strip(), flags=re.I)
    s = re.sub(r'\b(?:máy|may|line|chuyền|chuyen|xe|bồn|bon)\s*(?:số|so)?\s*(?:[0-9]+[a-zA-Z]?|[a-zA-Z][0-9]+)\b', '', s, flags=re.I)
    s = re.sub(r'\b(?:hôm nay|hom nay|hôm qua|hom qua|hôm kia|hom kia|sáng nay|chiều nay|tối nay|lúc nãy|vừa mới|mới|đã)\b', '', s, flags=re.I)
    s = re.sub(r'(?:ngày\s*)?\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?', '', s, flags=re.I)
    return re.sub(r'\s{2,}', ' ', re.sub(r'^[\s:,\.\-]+|[\s:,\.\-]+$', '', s)).strip()
def _norm(s): return (s or "").lower().strip()
def _kws(msg):
    q = re.sub(r'\b(máy|may|line|chuyền|chuyen|xe|bồn|bon)\s*(?:số|so)?\s*(?:[0-9]+[a-zA-Z]?|[a-zA-Z][0-9]+)\b', ' ', _norm(msg))
    q = re.sub(r'\b(liên quan|lien quan|liên|lien|quan|đến|den|tới|toi|về|ve|có|co|không|ko|k|khong|đã|da|từng|tung|chưa|chua|bị|bi|gì|gi|nào|nao|nữa|nua|những|nhung|xem|tra|tìm|tim|liệt kê|liet ke|nhật ký|nhat ky|lịch sử|lich su|sửa chữa|sua chua|bảo trì|bao tri|bảo dưỡng|bao duong|thế nào|the nao|ngày|ngay|tháng|thang|năm|nam|hồi|hoi|lúc|luc|khi|mấy|may|lần|lan|tất cả|tat ca|toàn bộ|toan bo|hoặc|hặc|hay|của|cua|cho|trong|ở|vào|với|này|nay|kia|đó|do)\b', ' ', q)
    words = [w for w in re.sub(r'[?.,!:;()\[\]]+', ' ', q).split() if len(w) >= 2]
    core = [w for w in words if w not in ("sửa","sua","thay","lắp","lap","làm","lam","kiểm","kiem","tra")]
    return core or words
def _query(msg, machine, hist=None):
    logs, m_low, kws = load_logs(), _norm(msg), _kws(msg)
    if not machine and hist:
        for h in reversed((hist or [])[-6:]):
            hm = _pmach(h.get("text") or h.get("content") or "") if isinstance(h, dict) else ""
            if hm:
                if not kws or re.search(r'\b(ngày nào|hồi nào|khi nào|lúc nào)\b', m_low): machine = hm
                break
    if not machine:
        if kws:
            mt = [x for x in logs if all(w in _norm(x.get("task")) for w in kws)] or ([x for x in logs if any(w in _norm(x.get("task")) for w in kws)] if len(kws)>1 else [])
            kt = " ".join(kws)
            if mt: return {"reply": "\n".join([f"✅ **Có!** Tìm thấy **{len(mt)}** lần liên quan tới **\"{kt}\"** trong nhật ký:"] + [f"{i}. **{it['machine']}** · Ngày **{it['date']}** ({it.get('time','')}): {it['task']}" for i, it in enumerate(reversed(mt), 1)]), "worklogs": logs}
            return {"reply": f"❌ **Không!** Trong nhật ký chưa có mục nào liên quan tới **\"{kt}\"**.", "worklogs": logs}
        if any(x in m_low for x in ("tất cả","tat ca","các máy","cac may","toàn bộ","toan bo","nhật ký","nhat ky")):
            if not logs: return {"reply": "📒 Chưa có nhật ký sửa chữa nào được lưu.", "worklogs": logs}
            return {"reply": "\n".join([f"📒 **Toàn bộ nhật ký máy ({len(logs)} mục):**"] + [f"{i}. **{it['machine']}** · Ngày **{it['date']}**: {it['task']}" for i, it in enumerate(reversed(logs[-30:]), 1)]), "worklogs": logs}
        return None
    ml = [x for x in logs if _norm(x.get("machine")) == _norm(machine)]
    if kws:
        mt = [x for x in ml if all(w in _norm(x.get("task")) for w in kws)] or ([x for x in ml if any(w in _norm(x.get("task")) for w in kws)] if len(kws)>1 else [])
        kt = " ".join(kws)
        if mt: return {"reply": "\n".join([f"✅ **Có!** Nhật ký **{machine}** có ghi nhận liên quan tới **\"{kt}\"** ({len(mt)} lần):"] + [f"{i}. Ngày **{it['date']}** ({it.get('time','')}): {it['task']}" for i, it in enumerate(reversed(mt), 1)]), "worklogs": logs}
        out = [f"❌ **Không!** Trong nhật ký **{machine}** chưa thấy mục nào liên quan tới **\"{kt}\"**."]
        if ml: out += [f"\nCác việc khác đã lưu của **{machine}** ({len(ml)} mục):"] + [f"{i}. Ngày **{it['date']}**: {it['task']}" for i, it in enumerate(reversed(ml[-10:]), 1)]
        return {"reply": "\n".join(out), "worklogs": logs}
    if not ml: return {"reply": f"📒 **{machine}** hiện chưa có nhật ký sửa chữa / thay thế nào.", "worklogs": logs}
    return {"reply": "\n".join([f"📒 **Nhật ký sửa chữa {machine} ({len(ml)} mục):**"] + [f"{i}. Ngày **{it['date']}** ({it.get('time','')}): {it['task']}" for i, it in enumerate(reversed(ml), 1)]), "worklogs": logs}
def handle_message(msg, pending=None, hist=None):
    raw, m_low = (msg or "").strip(), _norm(msg)
    if not raw: return None
    if pending and isinstance(pending, dict) and pending.get("machine") and pending.get("task"):
        if m_low in ("ok","oke","okay","ừ","u","uh","đồng ý","dong y","lưu","luu","lưu đi","luu di","lưu ngay","chốt","chot","yes","có","co"):
            it, logs, cl = add_log(pending["machine"], pending.get("date"), pending["task"])
            return {"reply": f"✅ Đã lưu ({'☁️ Google Drive' if cl else 'Server'}) vào **Nhật ký {it['machine']}** (ngày **{it['date']}**): **{it['task']}**", "worklog_saved": it, "worklogs": logs, "clear_pending": True}
        if m_low in ("không","ko","khong","hủy","huy","thôi","thoi","no"): return {"reply": "👍 Đã bỏ qua, không lưu mục vừa rồi.", "clear_pending": True}
    machine = _pmach(raw)
    is_q = bool(re.search(r'(\?|có\b.*\b(ko|không|chưa)|sửa gì|thay gì|làm gì|hỏng gì|lỗi gì|liên quan|xem\s+nhật\s*ký|tra\s+nhật\s*ký|lịch\s*sử|liệt\s*kê|báo\s*cáo|bao\s*nhiêu|ngày\s*nào|hồi\s*nào|khi\s*nào|lúc\s*nào|mấy\s*lần|máy\s*nào)', m_low))
    if is_q:
        res = _query(raw, machine, hist)
        if res: return res
    explicit = bool(re.search(r'\b(nhật\s*ký|nhat\s*ky|ghi\s*sổ|ghi\s*so|lưu\s*sổ|luu\s*so|ghi\s*lại|ghi\s*lai)\b', m_low))
    has_act = bool(re.search(r'\b(thay|sửa|sua|lắp|lap|vệ sinh|ve sinh|bảo trì|bao tri|bảo dưỡng|bao duong|hỏng|hong|hư|hu|cháy|chay|đứt|dut|kiểm tra|kiem tra|hàn|han|bơm|bom|tra dầu|căn chỉnh|can chinh|khắc phục|khac phuc|chỉnh|chinh|đấu|dau|gắn|gan|tháo|thao)\b', m_low))
    if machine and explicit:
        t = _ctask(raw)
        if t:
            it, logs, cl = add_log(machine, _pdate(raw), t)
            return {"reply": f"✅ Đã tự lưu ({'☁️ Google Drive' if cl else 'Server'}) vào **Nhật ký {it['machine']}** (ngày **{it['date']}**): **{it['task']}**", "worklog_saved": it, "worklogs": logs, "clear_pending": True}
    if machine and has_act and not is_q and len(raw) <= 220:
        t = _ctask(raw)
        if t:
            dt = _pdate(raw)
            return {"reply": f"Bồ có muốn tôi lưu vào **Nhật ký {machine}** (ngày **{dt}**): **{t}** không?", "worklog_ask": {"machine": machine, "date": dt, "task": t}, "worklogs": load_logs()}
    return None
