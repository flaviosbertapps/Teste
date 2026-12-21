import json, os, sys, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from points import P
D = "/tmp/claude-0/s/770076803897/scratchpad/data/om"
BASE = range(1991, 2021); YEARS = list(range(1991, 2027))
raw = {}  # year -> (dates, arr[pt, var, day])
for y in YEARS:
    j = json.load(open(f"{D}/{y}.json")); j = j if isinstance(j, list) else [j]
    dates = j[0]["daily"]["time"]
    a = np.array([[np.array(r["daily"][k], dtype=float) for k in ("temperature_2m_max","temperature_2m_min","precipitation_sum")] for r in j])
    raw[y] = (dates, a)
# last valid 2026 day
d26, a26 = raw[2026]
valid = ~np.isnan(a26).any(axis=(0,1)); n = int(np.where(valid)[0].max()) + 1
last = d26[n-1]; print("last", last)
# units
ufs = sorted({p[0] for p in P}); regs = ["Norte","Nordeste","Centro-Oeste","Sudeste","Sul"]
reg_of = {p[0]: p[1] for p in P}
units = [("BR","Brasil","brasil",None)] + [(r, r, "regiao", None) for r in regs] + [(u, u, "uf", reg_of[u]) for u in ufs]
def idx(uid):
    if uid == "BR": return list(range(len(P)))
    if uid in regs: return [i for i,p in enumerate(P) if p[1]==uid]
    return [i for i,p in enumerate(P) if p[0]==uid]
def agg(a, ii):  # mean over points
    return a[ii].mean(axis=0)
MONTHS = [7,8,9,10,11,12]
lastd = dt.date.fromisoformat(last)
out = {"meta": {"last_date": last, "baseline": "1991–2020", "first_date": "2026-07-01",
       "source": "ERA5 / ERA5-Land via Open-Meteo Historical Weather API",
       "points": [{"uf":p[0],"regiao":p[1],"nome":p[2],"lat":p[3],"lon":p[4]} for p in P]},
       "units": [{"id":u[0],"name":u[1],"type":u[2],"region":u[3]} for u in units], "data": {}}
for uid, *_ in units:
    ii = idx(uid); U = {}
    per = {y: (raw[y][0], agg(raw[y][1], ii)) for y in YEARS}
    def msel(dates, m, upto=None):
        return [k for k,s in enumerate(dates) if int(s[5:7])==m and (upto is None or s[8:] <= upto)]
    mon = []
    for m in MONTHS:
        partial = (m == lastd.month and lastd.day < 28); upto = f"{lastd.day:02d}" if m >= lastd.month else None
        if m > lastd.month: mon.append(None); continue
        vals = {}
        for y in YEARS:
            dts, a = per[y]; k = msel(dts, m, upto)
            vals[y] = (a[0,k].mean(), a[1,k].mean(), a[2,k].sum())
        nb = np.array([vals[y] for y in BASE]).mean(axis=0); v = vals[2026]
        mon.append({"m": m, "partial": bool(m == lastd.month and upto is not None),
            "tmax": round(v[0],2), "tmin": round(v[1],2), "prcp": round(v[2],1),
            "n_tmax": round(nb[0],2), "n_tmin": round(nb[1],2), "n_prcp": round(nb[2],1),
            "a_tmax": round(v[0]-nb[0],2), "a_tmin": round(v[1]-nb[1],2),
            "p_prcp": round(100*v[2]/nb[2],0) if nb[2] > 0.5 else None})
    U["monthly"] = mon
    # H2 window same day range every year
    ser = {"tmax":[], "tmin":[], "prcp":[]}
    for y in YEARS:
        dts, a = per[y]; a = a[:, :n]
        ser["tmax"].append(round(float(a[0].mean()),2)); ser["tmin"].append(round(float(a[1].mean()),2)); ser["prcp"].append(round(float(a[2].sum()),1))
    U["series"] = ser
    nb = {k: float(np.mean(ser[k][:30])) for k in ser}
    def rank(k, rev=True):
        s = sorted(ser[k], reverse=rev); return s.index(ser[k][-1]) + 1
    U["h2"] = {"d_prcp": round(ser["prcp"][-1]-nb["prcp"],0), "a_tmax": round(ser["tmax"][-1]-nb["tmax"],2), "a_tmin": round(ser["tmin"][-1]-nb["tmin"],2),
               "p_prcp": round(100*ser["prcp"][-1]/nb["prcp"],0), "prcp": ser["prcp"][-1], "n_prcp": round(nb["prcp"],0),
               "rk_tmax": rank("tmax"), "rk_tmin": rank("tmin"), "rk_wet": rank("prcp"), "rk_dry": rank("prcp", False)}
    # daily 2026 vs climatology (7-day smoothed temps), cumulative rain with p10/p90
    base = np.array([per[y][1][:, :n] for y in BASE])  # (30,3,n)
    def smooth(x, w=7):
        k = np.ones(w)/w; pad = np.pad(x, w//2, mode="edge"); return np.convolve(pad, k, mode="valid")
    cum = np.cumsum(base[:,2,:], axis=1)
    a26u = per[2026][1][:, :n]
    U["daily"] = {"tmax": np.round(a26u[0],1).tolist(), "tmin": np.round(a26u[1],1).tolist(),
        "c_tmax": np.round(smooth(base[:,0,:].mean(0)),1).tolist(), "c_tmin": np.round(smooth(base[:,1,:].mean(0)),1).tolist(),
        "c_tmax_hi": np.round(smooth(np.percentile(base[:,0,:],90,axis=0)),1).tolist(), "c_tmax_lo": np.round(smooth(np.percentile(base[:,0,:],10,axis=0)),1).tolist(),
        "c_tmin_hi": np.round(smooth(np.percentile(base[:,1,:],90,axis=0)),1).tolist(), "c_tmin_lo": np.round(smooth(np.percentile(base[:,1,:],10,axis=0)),1).tolist(),
        "cum": np.round(np.cumsum(a26u[2]),1).tolist(), "c_cum": np.round(cum.mean(0),1).tolist(),
        "c_cum_lo": np.round(np.percentile(cum,10,axis=0),1).tolist(), "c_cum_hi": np.round(np.percentile(cum,90,axis=0),1).tolist()}
    # chuva mensal por ano; dezembro cortado no último dia de 2026 em todos os anos
    cm = []
    for y in YEARS:
        dts, a = per[y]
        for m in MONTHS:
            if m > lastd.month: continue
            k = [i for i,s in enumerate(dts) if int(s[5:7])==m and (m != lastd.month or int(s[8:]) <= lastd.day)]
            cm.append({"ano": y, "m": m, "prcp": round(float(a[2,k].sum()),1), "parcial": m == lastd.month})
    U["cm"] = cm
    out["data"][uid] = U

ODIR = "/tmp/claude-0/s/770076803897/scratchpad/data/out"; os.makedirs(ODIR, exist_ok=True)
code = open(__file__).read(); pts = open(os.path.join(os.path.dirname(__file__), "points.py")).read()
uinfo = {u["id"]: u for u in out["units"]}
def base(r, uid): u = uinfo[uid]; return {"unidade": uid, "tipo": u["type"], "regiao": u["region"] or (uid if u["type"]=="regiao" else None), **r}
M = [{"label":"analyze.py","value":code,"type":"code","lang":"python"},{"label":"points.py","value":pts,"type":"code","lang":"python"},
     {"label":"Fonte","value":out["meta"]["source"]},{"label":"Normal","value":"1991–2020"},{"label":"Último dia","value":last}]
tabs = {"mensal":[], "semestre":[], "anual":[], "diario":[], "chuva_mensal":[]}
for uid, U in out["data"].items():
    for r in U["monthly"]:
        if r: tabs["mensal"].append(base(r, uid))
    tabs["semestre"].append(base(U["h2"], uid))
    for r in U["cm"]: tabs["chuva_mensal"].append(base(r, uid))
    for i,y in enumerate(YEARS): tabs["anual"].append(base({"ano":y,"tmax":U["series"]["tmax"][i],"tmin":U["series"]["tmin"][i],"prcp":U["series"]["prcp"][i]}, uid))
    dd = U["daily"]
    for i in range(n): tabs["diario"].append({"unidade": uid, "data": d26[i], **{k: dd[k][i] for k in dd}})
for k,v in tabs.items():
    json.dump({"rows": v, "meta": M}, open(f"{ODIR}/{k}.json","w"), ensure_ascii=False, separators=(",",":"))
    print(k, len(v), os.path.getsize(f"{ODIR}/{k}.json"))
