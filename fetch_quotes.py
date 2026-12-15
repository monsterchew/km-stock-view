"""codes.txt 의 종목 현재가를 네이버 시세에서 받아 quotes.json 으로 저장한다 (GitHub Actions 에서 실행)."""
import json, urllib.request, datetime, pathlib, sys

ROOT = pathlib.Path(__file__).parent
URL = "https://polling.finance.naver.com/api/realtime?query=SERVICE_ITEM:{}"
KST = datetime.timezone(datetime.timedelta(hours=9))


def fetch(codes):
    req = urllib.request.Request(URL.format(",".join(codes)), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    try:
        j = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        j = json.loads(raw.decode("euc-kr", "replace"))
    out = {}
    for a in j.get("result", {}).get("areas", []):
        for d in a.get("datas", []):
            cr = -abs(d["cr"]) if str(d.get("rf")) in ("4", "5") else abs(d["cr"])  # rf 4·5 = 하락
            out[d["cd"]] = {"p": d["nv"], "cr": cr, "ms": d.get("ms")}
    return out


codes = [c.strip() for c in (ROOT / "codes.txt").read_text().split() if c.strip()]
old = {}
qf = ROOT / "quotes.json"
if qf.exists():
    try:
        old = json.loads(qf.read_text(encoding="utf-8")).get("q", {})
    except Exception:
        pass
q = dict(old)
got = 0
for i in range(0, len(codes), 40):
    try:
        r = fetch(codes[i:i + 40])
        q.update(r); got += len(r)
    except Exception as e:
        print("batch failed:", str(e)[:80])
if not got:
    print("no quotes received"); sys.exit(1)
now = datetime.datetime.now(KST)
new = {"d": now.strftime("%Y-%m-%d"), "t": now.isoformat(timespec="seconds"), "q": q}
# 값이 그대로면(휴장일 등) 다시 쓰지 않아 불필요한 커밋을 막는다
if old == q and qf.exists():
    print("unchanged"); sys.exit(0)
qf.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("saved", got, "of", len(codes))
