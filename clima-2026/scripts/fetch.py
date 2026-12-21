import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(__file__)); from points import P
OUT = "/tmp/claude-0/s/770076803897/scratchpad/data/om"; os.makedirs(OUT, exist_ok=True)
END = "2026-12-19"
years = list(range(1991, 2027))
for y in years:
    f = f"{OUT}/{y}.json"
    if os.path.exists(f): continue
    end = END if y == 2026 else f"{y}-12-31"
    url = ("https://archive-api.open-meteo.com/v1/archive?latitude=" + ",".join(str(p[3]) for p in P)
           + "&longitude=" + ",".join(str(p[4]) for p in P)
           + f"&start_date={y}-07-01&end_date={end}&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=America%2FSao_Paulo")
    while True:
        try:
            d = urllib.request.urlopen(url, timeout=120).read(); open(f, "wb").write(d); print(y, "ok", flush=True); time.sleep(20); break
        except urllib.error.HTTPError as e:
            ra = int(e.headers.get("Retry-After") or 600); print(y, e.code, e.read()[:120], "sleep", ra, flush=True); time.sleep(min(ra + 30, 3600))
        except Exception as e:
            print(y, "err", e, flush=True); time.sleep(120)
print("DONE")
