#!/usr/bin/env python3
"""Turn the raw test results into report-ready tables and figures.

    python analysis/analyze.py --label azure          # results of the Azure runs
    python analysis/analyze.py --label pilot          # local pilot

Reads (each part is optional, missing parts are skipped):
    results/load/<label>/*.csv (+ .meta.json, .stats.jsonl)    from scripts/run_load_tests.py
    results/revocation/<label>/revocation_results.csv          from revocation/revocation_delay.py
    results/security/<label>/security_V*.json                  from scripts/run_security_tests.py
Writes:
    results/report/<label>/figures/*.png (300 dpi) and *.svg (vector, for Word/LaTeX)
    results/report/<label>/tables/*.csv and *.md
    results/report/<label>/SUMMARY.md   (all tables + figure list in one file)

Method (proposal 5.3 + implementation notes):
  * the first <warm-up> seconds of every run are dropped; the login requests are dropped
  * every metric is computed per run, then the mean and the standard deviation over the runs
  * RBAC overhead = (server time of Vx - server time of V0) / server time of V0, using the
    SERVER-SIDE processing time (X-Process-Time-Ms); end-to-end latency is reported alongside
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VERSIONS = ["V0", "V1", "V2", "V3"]
VERSION_LABEL = {
    "V0": "V0 · no RBAC",
    "V1": "V1 · role from DB",
    "V2": "V2 · role in JWT",
    "V3": "V3 · JWT + version check",
}
# Colors: V0 is the baseline -> neutral gray; V1-V3 take the first three categorical slots of a
# colorblind-validated palette (blue, orange, aqua). Markers/hatches add a second channel for print.
COLOR = {"V0": "#666666", "V1": "#257de0", "V2": "#f47230", "V3": "#00b894"}
MARKER = {"V0": "o", "V1": "s", "V2": "^", "V3": "D"}
LINESTYLE = {"V0": (0, (4, 2)), "V1": "-", "V2": "-", "V3": "-"}
HATCH = {"V0": "", "V1": "", "V2": "//", "V3": "\\\\"}
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
GOOD, CRITICAL = "#0aac23", "#dc3c3d"
ENDPOINT_ORDER = ["GET /documents", "GET /documents/{id}", "POST /documents",
                  "PUT /documents/{id}", "DELETE /documents/{id}"]
ENDPOINT_SHORT = {"GET /documents": "List", "GET /documents/{id}": "Read",
                  "POST /documents": "Create", "PUT /documents/{id}": "Update",
                  "DELETE /documents/{id}": "Delete"}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 9,
    "figure.dpi": 110, "savefig.dpi": 300, "savefig.bbox": "tight",
    "svg.fonttype": "none",
})


# =============================================================== helpers


def sd(x) -> float:
    x = pd.Series(x).dropna()
    return float(x.std(ddof=1)) if len(x) > 1 else 0.0


def pm(mean, std, digits=2) -> str:
    if pd.isna(mean):
        return "–"
    return f"{mean:.{digits}f} ± {std:.{digits}f}"


def save(fig, out: Path, name: str, figures: list) -> None:
    for ext in ("png", "svg"):
        fig.savefig(out / f"{name}.{ext}", facecolor="white")
    plt.close(fig)
    figures.append(name)


def write_table(df: pd.DataFrame, out: Path, name: str, tables: dict, title: str) -> None:
    df.to_csv(out / f"{name}.csv", index=False)
    md = to_markdown(df)
    (out / f"{name}.md").write_text(f"### {title}\n\n{md}\n", encoding="utf-8")
    tables[name] = (title, md)


def to_markdown(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in row.values) + " |")
    return "\n".join(lines)


def legend_handles(versions):
    from matplotlib.lines import Line2D
    return [Line2D([0], [0], color=COLOR[v], marker=MARKER[v], linestyle=LINESTYLE[v], linewidth=2,
                   markersize=7, markeredgecolor="white", label=VERSION_LABEL[v]) for v in versions]


# =============================================================== load tests


def parse_mem_mb(text: str) -> float:
    used = str(text).split("/")[0].strip()
    m = re.match(r"([\d.]+)\s*([KMG]i?B|B)", used)
    if not m:
        return np.nan
    value, unit = float(m.group(1)), m.group(2)
    factor = {"B": 1 / 2**20, "KiB": 1 / 1024, "KB": 1 / 1024, "MiB": 1, "MB": 1, "GiB": 1024, "GB": 1024}[unit]
    return value * factor


def load_runs(load_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (per-run metrics, all measured requests)."""
    run_rows, req_frames = [], []
    for csv_path in sorted(load_dir.glob("V*_u*_r*.csv")):
        m = re.match(r"(V\d)_u(\d+)_r(\d+)$", csv_path.stem)
        if not m:
            continue
        version, users, run = m.group(1), int(m.group(2)), int(m.group(3))
        meta = json.loads(csv_path.with_suffix(".meta.json").read_text(encoding="utf-8"))
        if meta.get("api_version") and meta["api_version"] != version:
            print(f"WARNING: {csv_path.name} was recorded against {meta['api_version']}; skipped")
            continue
        df = pd.read_csv(csv_path)
        start = meta["start_epoch"] + float(meta.get("warmup_s") or 0)
        duration = float(meta.get("duration_s") or 0) or (df["ts"].max() - start)
        df = df[(df["ts"] >= start) & (df["ts"] < start + duration) & (df["name"] != "POST /auth/login")].copy()
        if df.empty:
            print(f"WARNING: {csv_path.name} has no measured requests; skipped")
            continue
        df["server_ms"] = pd.to_numeric(df["server_ms"], errors="coerce")
        df["version"], df["users"], df["run"] = version, users, run
        ok = df["status"].between(200, 299)
        errors = (df["status"] >= 500) | (df["status"] == 0)
        reads = df["name"].str.startswith("GET")
        row = {
            "version": version, "users": users, "run": run,
            "requests": len(df),
            "throughput_rps": len(df) / duration,
            "server_mean_ms": df.loc[ok, "server_ms"].mean(),
            "server_p50_ms": df.loc[ok, "server_ms"].quantile(0.50),
            "server_p95_ms": df.loc[ok, "server_ms"].quantile(0.95),
            "e2e_mean_ms": df.loc[ok, "e2e_ms"].mean(),
            "e2e_p50_ms": df.loc[ok, "e2e_ms"].quantile(0.50),
            "e2e_p95_ms": df.loc[ok, "e2e_ms"].quantile(0.95),
            "read_e2e_p95_ms": df.loc[ok & reads, "e2e_ms"].quantile(0.95),
            "error_rate_pct": 100 * errors.mean(),
            "status_4xx": int(df["status"].between(400, 499).sum()),
            "status_401_403": int(df["status"].isin([401, 403]).sum()),
        }
        stats_path = csv_path.with_suffix(".stats.jsonl")
        if stats_path.exists() and stats_path.stat().st_size:
            st = pd.read_json(stats_path, lines=True)
            st = st[(st["ts"] >= start) & (st["ts"] < start + duration)]
            for svc in ("api", "db", "nginx"):
                s = st[st["Name"].astype(str).str.contains(f"-{svc}-")]
                row[f"cpu_{svc}_pct"] = pd.to_numeric(s["CPUPerc"].astype(str).str.rstrip("%"), errors="coerce").mean()
                row[f"mem_{svc}_mb"] = s["MemUsage"].map(parse_mem_mb).mean()
        run_rows.append(row)
        req_frames.append(df)
    if not run_rows:
        return pd.DataFrame(), pd.DataFrame()
    return pd.DataFrame(run_rows), pd.concat(req_frames, ignore_index=True)


def aggregate(runs: pd.DataFrame) -> pd.DataFrame:
    metrics = [c for c in runs.columns if c not in ("version", "users", "run")]
    g = runs.groupby(["version", "users"])
    agg = g[metrics].agg(["mean", lambda x: sd(x)])
    agg.columns = [f"{m}_{'mean' if s == 'mean' else 'sd'}" for m, s in agg.columns]
    agg["n_runs"] = g.size()
    return agg.reset_index().sort_values(["users", "version"])


def overhead(runs: pd.DataFrame, metric: str) -> pd.DataFrame:
    """(Vx - V0) / V0 in %, per user level. SD: each run of Vx against the mean of V0."""
    rows = []
    for users, grp in runs.groupby("users"):
        base = grp.loc[grp["version"] == "V0", metric].mean()
        if pd.isna(base) or base == 0:
            continue
        for v in VERSIONS[1:]:
            vals = grp.loc[grp["version"] == v, metric]
            if vals.empty:
                continue
            per_run = 100 * (vals - base) / base
            rows.append({"users": users, "version": v,
                         "abs_ms": vals.mean() - base,
                         "overhead_pct": 100 * (vals.mean() - base) / base,
                         "overhead_sd": sd(per_run)})
    return pd.DataFrame(rows)


def errorbar_lines(ax, agg, metric, versions, ylabel):
    for v in versions:
        d = agg[agg["version"] == v].sort_values("users")
        if d.empty:
            continue
        ax.errorbar(d["users"], d[f"{metric}_mean"], yerr=d[f"{metric}_sd"], color=COLOR[v], marker=MARKER[v],
                    linestyle=LINESTYLE[v], linewidth=2, markersize=8, markeredgecolor="white",
                    markeredgewidth=1.5, capsize=4, elinewidth=1.2, label=VERSION_LABEL[v])
    ax.set_xticks(sorted(agg["users"].unique()))
    ax.set_xlabel("Concurrent users")
    ax.set_ylabel(ylabel)
    ax.set_ylim(bottom=0)


def grouped_bars(ax, data: pd.DataFrame, value: str, err: str | None, versions, users_levels, fmt="{:.1f}",
                 labels=True):
    n = len(versions)
    width = 0.8 / n
    x = np.arange(len(users_levels))
    for i, v in enumerate(versions):
        vals, errs = [], []
        for u in users_levels:
            d = data[(data["version"] == v) & (data["users"] == u)]
            vals.append(d[value].iloc[0] if not d.empty else np.nan)
            errs.append(d[err].iloc[0] if (err and not d.empty) else 0)
        pos = x - 0.4 + width * (i + 0.5)
        bars = ax.bar(pos, vals, width * 0.9, yerr=errs if err else None, color=COLOR[v], hatch=HATCH[v],
                      edgecolor="white", linewidth=0.8, capsize=3, error_kw={"elinewidth": 1, "ecolor": INK2},
                      label=VERSION_LABEL[v])
        if labels:
            for b, val, e in zip(bars, vals, errs):
                if not pd.isna(val):
                    y = val + (e or 0) if val >= 0 else val - (e or 0)
                    ax.annotate(fmt.format(val), (b.get_x() + b.get_width() / 2, y),
                                xytext=(0, 3 if val >= 0 else -10), textcoords="offset points",
                                ha="center", fontsize=7.5, color=INK2)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{u} users" for u in users_levels])
    ax.grid(axis="x", visible=False)


def analyze_load(load_dir: Path, fig_dir: Path, tab_dir: Path, figures: list, tables: dict, notes: list):
    runs, reqs = load_runs(load_dir)
    if runs.empty:
        print(f"no load-test results in {load_dir}")
        return None
    runs.sort_values(["users", "version", "run"]).to_csv(tab_dir / "load_runs_raw.csv", index=False)
    agg = aggregate(runs)
    versions = [v for v in VERSIONS if v in set(runs["version"])]
    users_levels = sorted(runs["users"].unique())
    n_runs = int(agg["n_runs"].min())
    sd_note = f"mean ± SD over {n_runs} run(s)" if n_runs > 1 else "single run (no SD)"

    # ---------- Table: load summary
    t = pd.DataFrame({
        "Version": agg["version"], "Users": agg["users"], "Runs": agg["n_runs"],
        "Server mean (ms)": [pm(a, b, 2) for a, b in zip(agg["server_mean_ms_mean"], agg["server_mean_ms_sd"])],
        "Server p95 (ms)": [pm(a, b, 2) for a, b in zip(agg["server_p95_ms_mean"], agg["server_p95_ms_sd"])],
        "E2E mean (ms)": [pm(a, b, 1) for a, b in zip(agg["e2e_mean_ms_mean"], agg["e2e_mean_ms_sd"])],
        "E2E p50 (ms)": [pm(a, b, 1) for a, b in zip(agg["e2e_p50_ms_mean"], agg["e2e_p50_ms_sd"])],
        "E2E p95 (ms)": [pm(a, b, 1) for a, b in zip(agg["e2e_p95_ms_mean"], agg["e2e_p95_ms_sd"])],
        "Throughput (req/s)": [pm(a, b, 1) for a, b in zip(agg["throughput_rps_mean"], agg["throughput_rps_sd"])],
        "5xx/timeout (%)": [pm(a, b, 2) for a, b in zip(agg["error_rate_pct_mean"], agg["error_rate_pct_sd"])],
        "401/403 (count)": agg["status_401_403_mean"].round(1),
    })
    write_table(t, tab_dir, "table_load_summary", tables, f"Load test summary ({sd_note})")

    # ---------- Table: RBAC overhead (server-side, main) + e2e p95
    ov_s = overhead(runs, "server_mean_ms")
    ov_e = overhead(runs, "e2e_p95_ms")
    if not ov_s.empty:
        t = ov_s.merge(ov_e, on=["users", "version"], suffixes=("_srv", "_e2e"))
        t = pd.DataFrame({
            "Users": t["users"], "Version": t["version"],
            "Server time vs V0 (ms)": t["abs_ms_srv"].map(lambda v: f"{v:+.3f}"),
            "RBAC overhead, server time (%)": [f"{a:+.1f} ± {b:.1f}" for a, b in zip(t["overhead_pct_srv"], t["overhead_sd_srv"])],
            "E2E p95 vs V0 (%)": [f"{a:+.1f} ± {b:.1f}" for a, b in zip(t["overhead_pct_e2e"], t["overhead_sd_e2e"])],
        })
        write_table(t, tab_dir, "table_rbac_overhead", tables,
                    "RBAC overhead relative to V0 (server-side processing time = main comparison)")

    # ---------- Table: per endpoint server time
    ok = reqs[reqs["status"].between(200, 299)]
    per_run_ep = ok.groupby(["version", "users", "run", "name"])["server_ms"].mean().reset_index()
    ep = per_run_ep.groupby(["version", "users", "name"])["server_ms"].agg(["mean", sd]).reset_index()
    t = ep.pivot_table(index=["users", "name"], columns="version", values="mean").reset_index()
    t["name"] = pd.Categorical(t["name"], ENDPOINT_ORDER, ordered=True)
    t = t.sort_values(["users", "name"])
    t = t.rename(columns={"users": "Users", "name": "Endpoint"})
    for v in versions:
        t[v] = t[v].map(lambda x: f"{x:.2f}")
    write_table(t, tab_dir, "table_endpoint_server_time", tables, "Mean server-side time per endpoint (ms)")

    # ---------- Table: resources
    if "cpu_api_pct_mean" in agg:
        t = pd.DataFrame({
            "Version": agg["version"], "Users": agg["users"],
            "API CPU (%)": [pm(a, b, 1) for a, b in zip(agg["cpu_api_pct_mean"], agg["cpu_api_pct_sd"])],
            "DB CPU (%)": [pm(a, b, 1) for a, b in zip(agg["cpu_db_pct_mean"], agg["cpu_db_pct_sd"])],
            "API memory (MB)": [pm(a, b, 1) for a, b in zip(agg["mem_api_mb_mean"], agg["mem_api_mb_sd"])],
            "DB memory (MB)": [pm(a, b, 1) for a, b in zip(agg["mem_db_mb_mean"], agg["mem_db_mb_sd"])],
        })
        write_table(t, tab_dir, "table_resources", tables,
                    "CPU and memory use (docker stats; 100 % = one full vCPU)")

    # ---------- Table: NFR checks
    rows = []
    if 50 in users_levels and "V0" in versions:
        base = agg[(agg["version"] == "V0") & (agg["users"] == 50)]["e2e_p95_ms_mean"].iloc[0]
        for v in ("V2", "V3"):
            d = agg[(agg["version"] == v) & (agg["users"] == 50)]
            if not d.empty:
                inc = 100 * (d["e2e_p95_ms_mean"].iloc[0] - base) / base
                rows.append({"Requirement": "NFR3", "Check": f"{v} p95 vs V0 at 50 users ≤ +10 %",
                             "Measured": f"{inc:+.1f} %", "Result": "PASS" if inc <= 10 else "FAIL"})
        for v in versions:
            d = agg[(agg["version"] == v) & (agg["users"] == 50)]
            if not d.empty:
                p = d["read_e2e_p95_ms_mean"].iloc[0]
                rows.append({"Requirement": "NFR4", "Check": f"{v} read p95 at 50 users < 300 ms",
                             "Measured": f"{p:.1f} ms", "Result": "PASS" if p < 300 else "FAIL"})
    worst = runs["error_rate_pct"].max()
    rows.append({"Requirement": "NFR5", "Check": "5xx/timeout rate < 1 % in every load test",
                 "Measured": f"max {worst:.3f} %", "Result": "PASS" if worst < 1 else "FAIL"})
    write_table(pd.DataFrame(rows), tab_dir, "table_nfr_check", tables,
                "Non-functional requirements (end-to-end latency, as defined in the proposal)")

    # ---------- Figure 1: server time vs users (main result)
    fig, ax = plt.subplots(figsize=(6.4, 4))
    errorbar_lines(ax, agg, "server_mean_ms", versions, "Mean server processing time (ms)")
    ax.set_title("Server-side processing time per request", loc="left", pad=34)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=8.5)
    ax.text(0, -0.2, f"X-Process-Time-Ms header, successful requests, warm-up excluded; {sd_note}; error bars = SD.",
            transform=ax.transAxes, fontsize=8, color=INK2)
    save(fig, fig_dir, "fig01_server_time_vs_users", figures)

    # ---------- Figure 2: RBAC overhead (server time)
    if not ov_s.empty:
        fig, ax = plt.subplots(figsize=(6.4, 4))
        grouped_bars(ax, ov_s, "overhead_pct", "overhead_sd" if n_runs > 1 else None,
                     [v for v in versions if v != "V0"], users_levels, fmt="{:+.1f}%")
        ax.axhline(0, color=AXIS, linewidth=1)
        ax.set_ylabel("RBAC overhead vs V0 (%)")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:+.0f}%"))
        ax.set_title("RBAC overhead on server processing time", loc="left", pad=22)
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, fontsize=8.5)
        ax.text(0, -0.17, "(server time of Vx − server time of V0) / server time of V0.",
                transform=ax.transAxes, fontsize=8, color=INK2)
        save(fig, fig_dir, "fig02_rbac_overhead", figures)

    # ---------- Figure 3: end-to-end latency (mean and p95)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=False)
    errorbar_lines(axes[0], agg, "e2e_mean_ms", versions, "Mean end-to-end latency (ms)")
    axes[0].set_title("Mean", loc="left")
    errorbar_lines(axes[1], agg, "e2e_p95_ms", versions, "p95 end-to-end latency (ms)")
    axes[1].set_title("95th percentile", loc="left")
    fig.legend(handles=legend_handles(versions), loc="upper center", ncol=len(versions), bbox_to_anchor=(0.5, 1.04))
    fig.suptitle("End-to-end latency measured by Locust (includes the network)", x=0.01, ha="left", y=1.1,
                 fontsize=11)
    save(fig, fig_dir, "fig03_e2e_latency_vs_users", figures)

    # ---------- Figure 4: server time vs rest of the end-to-end time
    fig, axes = plt.subplots(1, len(users_levels), figsize=(4.2 * len(users_levels), 3.2), sharex=True,
                             gridspec_kw={"wspace": 0.35})
    axes = np.atleast_1d(axes)
    for ax, u in zip(axes, users_levels):
        d = agg[agg["users"] == u].set_index("version").reindex(versions)
        y = np.arange(len(versions))[::-1]
        srv, e2e = d["server_mean_ms_mean"].values, d["e2e_mean_ms_mean"].values
        rest = np.maximum(e2e - srv, 0)
        ax.barh(y, srv, height=0.6, color="#257de0", edgecolor="white", label="Server processing (API)")
        ax.barh(y, rest, left=srv, height=0.6, color="#cfcfcf", edgecolor="white",
                label="Network, TLS, proxy and client")
        for yi, s, e in zip(y, srv, e2e):
            share = 100 * s / e if e else np.nan
            ax.annotate(f"{e:.1f} ms\nserver {share:.0f}%", (e, yi), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=7.5, color=INK2)
        ax.set_yticks(y)
        ax.set_yticklabels(versions)
        ax.set_title(f"{u} users", loc="left")
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Mean time per request (ms)")
        ax.set_xlim(0, np.nanmax(agg["e2e_mean_ms_mean"]) * 1.45)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.08))
    fig.suptitle("Where the end-to-end time goes", x=0.01, ha="left", y=1.15, fontsize=11)
    save(fig, fig_dir, "fig04_server_vs_e2e", figures)

    # ---------- Figure 5: throughput
    tp = agg.rename(columns={"throughput_rps_mean": "v", "throughput_rps_sd": "e"})
    fig, ax = plt.subplots(figsize=(6.4, 4))
    grouped_bars(ax, tp, "v", "e" if n_runs > 1 else None, versions, users_levels, fmt="{:.0f}")
    ax.set_ylabel("Throughput (requests/s)")
    ax.set_title("Throughput per version", loc="left", pad=34)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=8.5)
    save(fig, fig_dir, "fig05_throughput", figures)

    # ---------- Figure 6: resources
    if "cpu_api_pct_mean" in agg:
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        d = agg.rename(columns={"cpu_api_pct_mean": "v", "cpu_api_pct_sd": "e"})
        grouped_bars(axes[0], d, "v", "e" if n_runs > 1 else None, versions, users_levels, fmt="{:.1f}")
        axes[0].set_ylabel("API container CPU (%)")
        axes[0].set_title("API CPU use", loc="left")
        d = agg.rename(columns={"cpu_db_pct_mean": "v", "cpu_db_pct_sd": "e"})
        grouped_bars(axes[1], d, "v", "e" if n_runs > 1 else None, versions, users_levels, fmt="{:.1f}")
        axes[1].set_ylabel("PostgreSQL container CPU (%)")
        axes[1].set_title("Database CPU use", loc="left")
        h, lab = axes[0].get_legend_handles_labels()
        fig.legend(h, lab, loc="upper center", ncol=len(versions), bbox_to_anchor=(0.5, 1.06))
        fig.text(0.01, -0.03, "docker stats; 100 % = one full vCPU. Memory is in table_resources.",
                 fontsize=8, color=INK2)
        save(fig, fig_dir, "fig06_cpu_use", figures)

    # ---------- Figure 7: per-endpoint server time at the highest load
    u_max = max(users_levels)
    d = ep[ep["users"] == u_max].copy()
    d["users"] = d["name"]
    fig, ax = plt.subplots(figsize=(8, 4))
    names = [n for n in ENDPOINT_ORDER if n in set(d["name"])]
    grouped_bars(ax, d.rename(columns={"mean": "v", "sd": "e"}), "v", "e" if n_runs > 1 else None,
                 versions, names, fmt="{:.1f}")
    ax.set_xticklabels([ENDPOINT_SHORT[n] + "\n" + n.split(" ", 1)[0] + " " + n.split(" ", 1)[1].replace("/documents", "/docs")
                        for n in names], fontsize=8)
    ax.set_ylabel("Mean server processing time (ms)")
    ax.set_title(f"Server time per endpoint at {u_max} users", loc="left", pad=22)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=4, fontsize=8)
    save(fig, fig_dir, "fig07_endpoint_server_time", figures)

    # ---------- Figure 8: distribution of server time (box plot, 5th-95th whiskers)
    fig, axes = plt.subplots(1, len(users_levels), figsize=(3.6 * len(users_levels), 3.6), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, u in zip(axes, users_levels):
        data = [ok[(ok["version"] == v) & (ok["users"] == u)]["server_ms"].dropna().values for v in versions]
        bp = ax.boxplot(data, whis=(5, 95), showfliers=False, patch_artist=True, widths=0.55,
                        medianprops={"color": INK, "linewidth": 1.5})
        for patch, v in zip(bp["boxes"], versions):
            patch.set_facecolor(COLOR[v])
            patch.set_edgecolor("white")
            patch.set_hatch(HATCH[v])
        ax.set_xticks(range(1, len(versions) + 1))
        ax.set_xticklabels(versions)
        ax.set_title(f"{u} users", loc="left")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Server processing time (ms)")
    fig.suptitle("Distribution of server processing time (box = IQR, line = median, whiskers = p5–p95)",
                 x=0.01, ha="left", y=1.02, fontsize=11)
    save(fig, fig_dir, "fig08_server_time_distribution", figures)

    if n_runs < 3:
        notes.append(f"Load tests: only {n_runs} run(s) per setting — the proposal plans 3 (pilot data?).")
    return runs, agg, ov_s


# =============================================================== revocation


def analyze_revocation(rev_dir: Path, fig_dir: Path, tab_dir: Path, figures: list, tables: dict):
    path = rev_dir / "revocation_results.csv"
    if not path.exists():
        print(f"no revocation results in {rev_dir}")
        return None
    r = pd.read_csv(path)
    r = r.drop_duplicates(subset=["version", "run"], keep="last")
    g = r.groupby("version")
    s = pd.DataFrame({
        "runs": g.size(),
        "delay_mean": g["revocation_delay_s"].mean(), "delay_sd": g["revocation_delay_s"].agg(sd),
        "allowed_mean": g["allowed_requests_after_change"].mean(),
        "allowed_sd": g["allowed_requests_after_change"].agg(sd),
        "status": g["denied_status"].agg(lambda x: "/".join(sorted({str(int(v)) for v in x.dropna()}))),
        "lifetime": g["token_lifetime_s"].max(),
    }).reindex([v for v in VERSIONS if v in set(r["version"])])
    t = pd.DataFrame({
        "Version": s.index, "Runs": s["runs"].values,
        "Token lifetime (s)": s["lifetime"].values,
        "Revocation delay (s)": [pm(a, b, 3) for a, b in zip(s["delay_mean"], s["delay_sd"])],
        "Requests still allowed after role change": [pm(a, b, 1) for a, b in zip(s["allowed_mean"], s["allowed_sd"])],
        "First denial status": s["status"].values,
    })
    write_table(t, tab_dir, "table_revocation_delay", tables, "Revocation delay (ST8, Section 5.4)")

    fig, ax = plt.subplots(figsize=(6.4, 4))
    vs = list(s.index)
    x = np.arange(len(vs))
    vals = np.maximum(s["delay_mean"].values, 1e-3)
    ax.bar(x, vals, 0.55, yerr=s["delay_sd"].values if s["runs"].min() > 1 else None, capsize=4,
           color=[COLOR[v] for v in vs], hatch=None, edgecolor="white", error_kw={"ecolor": INK2})
    for bar, v, val, st in zip(ax.patches, vs, s["delay_mean"].values, s["status"].values):
        label = f"{val:.3f} s" if val < 10 else f"{val:.0f} s ({val / 60:.1f} min)"
        ax.annotate(f"{label}\nfirst denial: {st}", (bar.get_x() + bar.get_width() / 2, max(val, 1e-3)),
                    xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8, color=INK2)
    ax.set_yscale("log")
    ax.set_ylim(1e-3, max(vals) * 20)
    ax.set_xticks(x)
    ax.set_xticklabels([VERSION_LABEL[v] for v in vs], fontsize=8.5)
    ax.set_ylabel("Revocation delay (s, log scale)")
    ax.set_title("Time until a lowered role takes effect", loc="left")
    ax.grid(axis="x", visible=False)
    ax.text(0, -0.2, f"Old token used once per second after the role change; token lifetime "
            f"{int(s['lifetime'].max())} s; mean ± SD over {int(s['runs'].min())} run(s).",
            transform=ax.transAxes, fontsize=8, color=INK2)
    save(fig, fig_dir, "fig09_revocation_delay", figures)
    return s


def tradeoff(ov_s: pd.DataFrame | None, rev: pd.DataFrame | None, fig_dir: Path, tab_dir: Path,
             figures: list, tables: dict):
    if ov_s is None or ov_s.empty or rev is None:
        return
    users = 50 if 50 in set(ov_s["users"]) else max(ov_s["users"])
    rows = []
    for v in ("V1", "V2", "V3"):
        o = ov_s[(ov_s["users"] == users) & (ov_s["version"] == v)]
        if o.empty or v not in rev.index:
            continue
        rows.append({"Version": v, "RBAC overhead at %d users (%%)" % users: f"{o['overhead_pct'].iloc[0]:+.1f}",
                     "Extra server time (ms)": f"{o['abs_ms'].iloc[0]:+.3f}",
                     "Revocation delay (s)": f"{rev.loc[v, 'delay_mean']:.3f}",
                     "_x": o["overhead_pct"].iloc[0], "_y": rev.loc[v, "delay_mean"]})
    if not rows:
        return
    t = pd.DataFrame(rows)
    write_table(t.drop(columns=["_x", "_y"]), tab_dir, "table_tradeoff", tables,
                "Security vs performance: RBAC overhead and revocation delay side by side")

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for _, row in t.iterrows():
        v = row["Version"]
        ax.scatter(row["_x"], max(row["_y"], 1e-3), s=110, color=COLOR[v], marker=MARKER[v],
                   edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(VERSION_LABEL[v], (row["_x"], max(row["_y"], 1e-3)), xytext=(8, 6),
                    textcoords="offset points", fontsize=9, color=INK)
    ax.set_yscale("log")
    ymax = max(t["_y"].max(), 1)
    ax.set_ylim(1e-3, ymax * 30)
    xs = t["_x"]
    pad = max(1.0, (xs.max() - xs.min()) * 0.4)
    ax.set_xlim(min(0, xs.min()) - pad, xs.max() + pad * 2)
    ax.axvline(0, color=AXIS, linewidth=1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:+.0f}%"))
    ax.set_xlabel(f"RBAC overhead on server time at {users} users (lower = faster)")
    ax.set_ylabel("Revocation delay (s, log scale; lower = safer)")
    ax.set_title("Security vs performance trade-off", loc="left")
    ax.text(0.02, 0.04, "best corner: low overhead and low delay", transform=ax.transAxes, fontsize=8, color=INK2)
    save(fig, fig_dir, "fig10_tradeoff", figures)


# =============================================================== security


def analyze_security(sec_dir: Path, fig_dir: Path, tab_dir: Path, figures: list, tables: dict):
    files = sorted(sec_dir.glob("security_V*.json"))
    if not files:
        print(f"no security results in {sec_dir}")
        return
    rows = []
    for f in files:
        rows += json.loads(f.read_text(encoding="utf-8"))
    df = pd.DataFrame(rows)
    order = list(dict.fromkeys(df["id"]))
    versions = [v for v in VERSIONS if v in set(df["version"])]
    names = df.drop_duplicates("id").set_index("id")["test"]

    def cell(row):
        exp = row["expected"].replace("2xx", "2xx (not blocked)")
        return f"{row['actual']} ({'pass' if row['passed'] else 'FAIL'}; expected {exp})"

    t = pd.DataFrame({"ID": order, "Test": [names[i] for i in order]})
    for v in versions:
        d = df[df["version"] == v].set_index("id")
        t[v] = [cell(d.loc[i]) if i in d.index else "–" for i in order]
    write_table(t, tab_dir, "table_security_tests", tables,
                "Security tests: actual status code per version (expected in brackets)")

    # matrix figure
    nv = len(versions)
    label_w = 5.2
    fig, ax = plt.subplots(figsize=(0.72 * (label_w + 2.0 * nv), 0.40 * len(order) + 1.3))
    ax.set_xlim(-label_w, 2.0 * nv)
    ax.set_ylim(len(order), -0.9)
    ax.axis("off")
    by_design = False
    for j, v in enumerate(versions):
        x0 = 2.0 * j
        ax.text(x0 + 1.0, -0.45, VERSION_LABEL[v].replace(" · ", "\n"), ha="center", va="center",
                fontsize=8, fontweight="bold")
        d = df[df["version"] == v].set_index("id")
        for i, tid in enumerate(order):
            if tid not in d.index:
                continue
            r = d.loc[tid]
            blocked = r["actual"] in (401, 403)
            attack = not tid.startswith("F")
            if not r["passed"]:
                fill, ink, text = "#fbe3e3", CRITICAL, f"✗ {r['actual']} (expected {r['expected']})"
            elif attack and not blocked:          # expected by design: V0 without RBAC, V2 stale role
                fill, ink, text = "#efefef", INK2, f"{r['actual']} not blocked*"
                by_design = True
            else:
                fill, ink = "#e6f6e8", "#006c10"
                text = f"✓ {r['actual']} " + ("blocked" if blocked else "allowed")
            ax.add_patch(plt.Rectangle((x0 + 0.06, i + 0.08), 1.88, 0.84, color=fill, ec="white"))
            ax.text(x0 + 1.0, i + 0.5, text, ha="center", va="center", fontsize=8, color=ink)
    for i, tid in enumerate(order):
        ax.text(-0.1, i + 0.5, f"{tid}  {names[tid]}", ha="right", va="center", fontsize=8.5)
    ax.set_title("Security test results per version", loc="left", fontsize=11)
    foot = "✓ = expected result.  Green = correct status code.  Red = wrong result."
    if by_design:
        foot += ("\n* Expected by design: V0 has no access control (performance baseline); "
                 "V2 keeps the old role until the token expires (ST8).")
    ax.text(-label_w, len(order) + 0.25, foot, ha="left", va="top", fontsize=7.5, color=INK2)
    save(fig, fig_dir, "fig11_security_matrix", figures)


# =============================================================== main


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", default="azure")
    p.add_argument("--load-dir", type=Path)
    p.add_argument("--revocation-dir", type=Path)
    p.add_argument("--security-dir", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()

    load_dir = a.load_dir or ROOT / "results" / "load" / a.label
    rev_dir = a.revocation_dir or ROOT / "results" / "revocation" / a.label
    sec_dir = a.security_dir or ROOT / "results" / "security" / a.label
    out = a.out or ROOT / "results" / "report" / a.label
    fig_dir, tab_dir = out / "figures", out / "tables"
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)

    figures: list = []
    tables: dict = {}
    notes: list = []
    load = analyze_load(load_dir, fig_dir, tab_dir, figures, tables, notes) if load_dir.exists() else None
    rev = analyze_revocation(rev_dir, fig_dir, tab_dir, figures, tables) if rev_dir.exists() else None
    tradeoff(load[2] if load else None, rev, fig_dir, tab_dir, figures, tables)
    if sec_dir.exists():
        analyze_security(sec_dir, fig_dir, tab_dir, figures, tables)

    lines = [f"# Results summary: {a.label}", ""]
    if notes:
        lines += ["> " + n for n in notes] + [""]
    lines += ["## Figures (PNG 300 dpi + SVG)", ""] + [f"- `figures/{f}.png`" for f in figures] + [""]
    lines += ["## Tables (also as CSV)", ""]
    for name, (title, md) in tables.items():
        lines += [f"### {title}", f"`tables/{name}.csv`", "", md, ""]
    (out / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(figures)} figures, {len(tables)} tables -> {out}")


if __name__ == "__main__":
    main()
