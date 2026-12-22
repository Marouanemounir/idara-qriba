"""OSRM feasibility test: five Draa-Tafilalet communes, then full matrices with timings."""
import pathlib, sys, time, concurrent.futures as cf
import geopandas as gpd, numpy as np, pandas as pd, requests
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_processed import KEY

ROOT = pathlib.Path(__file__).resolve().parents[1]
P, URL = ROOT / "data/processed", "http://127.0.0.1:5000/table/v1/driving/"


def hav(a, b):
    la, lb = np.radians(a)[:, None], np.radians(b)[None]
    d = lb - la
    h = np.sin(d[..., 1] / 2) ** 2 + np.cos(la[..., 1]) * np.cos(lb[..., 1]) * np.sin(d[..., 0] / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(h))


def table(a, b, size=100):
    """Return minutes, km and snapping distances (m) for origins a and destinations b, in (lon, lat)."""
    T, D = np.full((len(a), len(b)), np.nan), np.full((len(a), len(b)), np.nan)
    sa, sb = np.zeros(len(a)), np.zeros(len(b))

    def one(ij):
        i, j = ij
        x, y = a[i:i + size], b[j:j + size]
        xy = ";".join(f"{p[0]:.6f},{p[1]:.6f}" for p in np.vstack([x, y]))
        r = requests.get(URL + xy, params=dict(sources=";".join(map(str, range(len(x)))), annotations="duration,distance",
                                               destinations=";".join(str(len(x) + k) for k in range(len(y)))), timeout=60)
        r.raise_for_status(); r = r.json()
        T[i:i + size, j:j + size] = np.array(r["durations"], float) / 60
        D[i:i + size, j:j + size] = np.array(r["distances"], float) / 1000
        sa[i:i + size] = [s["distance"] for s in r["sources"]]; sb[j:j + size] = [s["distance"] for s in r["destinations"]]
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(one, [(i, j) for i in range(0, len(a), size) for j in range(0, len(b), size)]))
    return T, D, sa, sb


if __name__ == "__main__":
    c = gpd.read_parquet(P / "communes.parquet").merge(pd.read_parquet(P / "points_communes.parquet"), on="code").dropna(subset=["lon"])
    o = gpd.read_parquet(P / "guichets.parquet")
    o = o[o.coord.eq("valide") & o.type_guichet.isin(KEY)].reset_index(drop=True)
    A, B = c[["lon", "lat"]].to_numpy(), o[["lon", "lat"]].to_numpy()
    dt = c.region.str.contains("Drâa").to_numpy()
    t0 = time.time(); T, D, sa, sb = table(A[dt], B); t1 = time.time() - t0
    print(f"region: {dt.sum()} x {len(B)} = {dt.sum() * len(B)} pairs in {t1:.1f}s")
    cd, H = c[dt].reset_index(drop=True), hav(A[dt], B)
    rows = []
    for name in ("Imilchil", "M'semrir", "M'hamid El Ghizlane", "Et-Taous", "Tazarine"):
        idx = cd.index[cd.nom_affiche.eq(name)]
        if not len(idx):
            print("absent:", name, cd[cd.nom_affiche.str.contains(name[:5])].nom_affiche.tolist()); continue
        i = idx[0]
        for ty in ("tribunal", "cnss", "conservation_fonciere"):
            k = np.where(o.type_guichet.eq(ty))[0]; j = k[np.nanargmin(T[i, k])]
            rows.append([name, cd.province[i].split(maxsplit=1)[1], ty, o.nom_fr[j][:48], o.nom_affiche[j], round(H[i, j], 1), round(D[i, j], 1), round(T[i, j]), cd.source_point[i], round(sa[i])])
    r = pd.DataFrame(rows, columns=["commune", "province", "type", "guichet le plus proche", "commune du guichet", "vol_oiseau_km", "route_km", "minutes", "point", "accroche_m"])
    r.to_csv(P / "test_routage.csv", index=False); print(r.to_string())
    near = H < 300
    ok = near & (H > 5) & ~np.isnan(D)
    print("detour ratio region median/p90", np.round(np.percentile((D / H)[ok], [50, 90]), 2), "km/h median", round(np.median((D / T * 60)[ok]), 1),
          "unreachable", round(np.isnan(T).mean(), 4), "snap m median/p90/max", np.percentile(sa, [50, 90, 100]).round())
    t0 = time.time(); N, ND, na, _ = table(A, B); t2 = time.time() - t0
    print(f"country: {N.size} pairs in {t2:.1f}s, unreachable {np.isnan(N).mean():.4f}, snap>2km {int((na > 2000).sum())}")
    near = pd.DataFrame({ty: np.nanmin(N[:, o.type_guichet.eq(ty)], axis=1) for ty in KEY}).assign(region=c.region.values)
    print(near.groupby("region").median().round().to_string())
