# Simplifica a malha de UFs (IBGE via codeforgermany/click_that_hood) e orienta os anéis no sentido horário, como o d3 espera.
import json, sys
from shapely.geometry import shape, mapping
from shapely.geometry.polygon import orient
from shapely.geometry import MultiPolygon
src, dst = sys.argv[1], sys.argv[2]
def rnd(c): return [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 3), round(c[1], 3)]
rows = []
for f in json.load(open(src))["features"]:
    g = shape(f["geometry"]).simplify(0.04, preserve_topology=True)
    g = orient(g, sign=-1.0) if g.geom_type == "Polygon" else MultiPolygon([orient(p, sign=-1.0) for p in g.geoms])
    m = mapping(g)
    rows.append({"uf": f["properties"]["sigla"], "nome": f["properties"]["name"],
                 "geometria": json.dumps({"type": m["type"], "coordinates": rnd(m["coordinates"])}, separators=(",", ":"))})
meta = [{"label": "simplify_geo.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
        {"label": "Origem", "value": "github.com/codeforgermany/click_that_hood — brazil-states.geojson (malha IBGE)"}]
json.dump({"rows": rows, "meta": meta}, open(dst, "w"), ensure_ascii=False, separators=(",", ":"))
