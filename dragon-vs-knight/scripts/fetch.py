"""Gets the open models, sky and ground into assets/. python scripts/fetch.py list   shows every file and its size, downloads nothing.
python scripts/fetch.py get   downloads what is missing. Ask the person first: show them the list and the total."""
import concurrent.futures as cf, json, os, sys, urllib.request
H = {"User-Agent": "asset-fetch/1.0"}
def req(u, m="GET"): return urllib.request.urlopen(urllib.request.Request(u, headers=H, method=m), timeout=180)
HUB = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/"
MODELS = dict(dragon="000-083/eca98cf6cd084c1596cecf716e110c29", heavy="000-014/2343cc4a52be4f1eaa64c995886f8273")          # CC BY 4.0: credit both, see references/credits.txt
SKIES = ["belfast_sunset_puresky"]; GROUND = "aerial_rocks_02 burned_ground_01 cliff_side namaqualand_cliff_02 namaqualand_boulder_02 namaqualand_boulder_05".split()   # Poly Haven, CC0
def jobs():
    J = [(HUB + p + ".glb", f"assets/{n}/{n}.glb", None) for n, p in MODELS.items()]; api = lambda n: json.loads(req("https://api.polyhaven.com/files/" + n).read())
    for n in SKIES: f = api(n)["hdri"]["4k"]["hdr"]; J.append((f["url"], f"assets/{n}/{n}.hdr", f.get("size")))
    for n in GROUND:
        g = api(n)["gltf"]["2k"]["gltf"]; J.append((g["url"], f"assets/{n}/{n}.gltf", g.get("size")))
        for k, v in g["include"].items():
            if ".." in k or ":" in k or k.startswith("/"): raise SystemExit("odd file name in the listing: " + k)
            J.append((v["url"], f"assets/{n}/{k}", v.get("size")))
    return J
def size(j): return j[2] or int(req(j[0], "HEAD").headers.get("Content-Length") or 0)
def get(j):
    os.makedirs(os.path.dirname(j[1]), exist_ok=True); d = req(j[0]).read(); t = j[1] + ".part"; open(t, "wb").write(d); os.replace(t, j[1]); return j[1], len(d)
if __name__ == "__main__":
    J = [j for j in jobs() if not os.path.exists(j[1])]
    if not J: print("everything is here already"); sys.exit()
    with cf.ThreadPoolExecutor(6) as ex:
        if sys.argv[1:] == ["get"]: [print(f"{n / 1e6:7.1f} MB  {p}", flush=True) for p, n in ex.map(get, J)]
        else:
            S = list(ex.map(size, J)); [print(f"{n / 1e6:7.1f} MB  {j[1]:<70} {j[0].split('/')[2]}") for j, n in zip(J, S)]; print(f"{sum(S) / 1e6:7.1f} MB  in {len(J)} files; nothing downloaded")
