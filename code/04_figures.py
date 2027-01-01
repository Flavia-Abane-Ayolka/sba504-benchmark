"""Step 4. Draw the figures from the published tables. Add --final to remove the DRAFT tag."""
import sys, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
import config as C
FINAL = "--final" in sys.argv; T = C.OUT/"tables"; F = C.REP/"figures"; F.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.titlesize": 11,
 "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220, "font.family": "DejaVu Sans", "text.parse_math": False})
PF = C.REP/"paper"; PF.mkdir(exist_ok=True)      # vector copies for the two-column PDF
BLUE, ORANGE, GREY = "#1F5FA8", "#C4570A", "#6B6B6B"
def done(fig, name):
    if not FINAL: fig.text(0.995, 0.995, "DRAFT", ha="right", va="top", color="#B00020", fontsize=10, weight="bold")
    fig.savefig(F/f"{name}.png", bbox_inches="tight", facecolor="white")
    if name in ("fig3_size_stage", "fig5_competing_outcomes") and FINAL: fig.savefig(PF/f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    plt.close(fig)
r = lambda n: pd.read_csv(T/f"{n}.csv")

# Figure 1: curves by approval period
c = r("survival_curves"); c = c[(c.program == "504") & (c.event == "charged off")]
fig, ax = plt.subplots(figsize=(7, 4.3))
sty = {"FY2001-2004": ("#3B7DD8", "--"), "FY2005-2008": (ORANGE, "-"), "FY2009-2012": ("#1B7F5C", "-."), "FY2013-2016": ("#7A4FB5", ":"),
       "FY2017-2020": ("#444444", "-")}
for k, (col, ls) in sty.items():
    g = c[c.cohort == k]
    if g.empty: continue
    ax.plot(g.years, g.incidence_pct, color=col, ls=ls, lw=2.4 if k == "FY2005-2008" else 1.8, label=k.replace("-", " to "))
    ax.fill_between(g.years, g.ci_low, g.ci_high, color=col, alpha=.15, lw=0)
ax.set(xlabel="Years since first disbursement", ylabel="Loans charged off (%)", xlim=(0, None), ylim=(0, None)); ax.grid(axis="y", color="#E5E5E5"); ax.set_axisbelow(True)
ax.legend(frameon=False, title="Approved in", loc="upper left", bbox_to_anchor=(1.01, 1), alignment="left"); done(fig, "fig1_curves_by_cohort")

# Figure 2: sector, 10 years
t = r("chargeoff_by_sector"); t = t[(t.horizon_years == 10) & t.rate_pct.notna()].sort_values("rate_pct")
fig, ax = plt.subplots(figsize=(7, 5.2)); y = range(len(t)); few = t.note.eq("few events").to_numpy()
ax.hlines(y, t.ci_low, t.ci_high, color=BLUE, lw=1.6)
ax.scatter(t.rate_pct, y, s=34, color=["white" if f else BLUE for f in few], edgecolor=BLUE, zorder=3, linewidth=1.4)
allr = r("chargeoff_overall"); a10 = float(allr[allr.horizon_years == 10].rate_pct.iloc[0]); ax.axvline(a10, color=GREY, lw=1, ls="--", zorder=0)
ax.text(a10+.2, len(t)-.35, f"All sectors {a10:.1f}%", color=GREY, fontsize=9, va="bottom")
ax.set_yticks(list(y), [f"{s} ({int(n):,})" for s, n in zip(t.sector_name, t.loans)]); ax.set_ylim(-.6, len(t)+.3); ax.set_xlim(0, None)
ax.set_xlabel("Charged off within 10 years of funding (%), with 95% interval"); ax.grid(axis="x", color="#E5E5E5"); ax.set_axisbelow(True); done(fig, "fig2_sector")

# Figure 3: size and stage
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.2), sharex=False, layout="constrained")
for ax, tb, key, order, ttl in [(axs[0], "chargeoff_by_cohort_size", "size_class", C.SIZE_LABELS, "By 504 loan size (2025 dollars)"), (axs[1], "chargeoff_by_cohort_stage", "stage", ["Existing", "Startup or new"], "By business stage")]:
    t = r(tb); t = t[(t.horizon_years == 10) & t[key].isin(order)]
    for (co, col, m, off) in [("FY2001-2004", "#3B7DD8", "o", -.14), ("FY2005-2008", ORANGE, "s", .14)]:
        g = t[t.cohort == co].set_index(key).reindex(order); yy = [i+off for i in range(len(order))]
        ax.hlines(yy, g.ci_low, g.ci_high, color=col, lw=1.6); ax.scatter(g.rate_pct, yy, color=col, marker=m, s=34, zorder=3, label="Approved "+co.replace("-", " to "))
    ax.set_yticks(range(len(order)), order); ax.set_ylim(-.6, len(order)-.4); ax.set_xlim(0, None); ax.set_title(ttl); ax.grid(axis="x", color="#E5E5E5"); ax.set_axisbelow(True); ax.set_xlabel("Charged off within 10 years (%)")
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, frameon=False, ncols=2, loc="outside lower center"); done(fig, "fig3_size_stage")

# Figure 4: 504 vs matched 7(a)
t = r("comparison_standardized"); t = t[t.cohort != "All"].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(7, 3.1)); y = list(range(len(t)))[::-1]
ax.hlines(y, t[["p504", "p7a"]].min(axis=1), t[["p504", "p7a"]].max(axis=1), color="#BBBBBB", lw=2)
ax.scatter(t.p504, y, color=BLUE, s=48, zorder=3, label="504"); ax.scatter(t.p7a, y, color=ORANGE, marker="s", s=44, zorder=3, label="Matched 7(a) term loans")
ax.set_yticks(y, [f"{c.replace('-', ' to ')}, {h} years" for c, h in zip(t.cohort, t.horizon)]); ax.set_xlim(0, None); ax.set_ylim(-.6, len(t)-.4)
ax.set_xlabel("Charged off (%), 7(a) reweighted to the 504 mix"); ax.grid(axis="x", color="#E5E5E5"); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="lower right"); done(fig, "fig4_vs_7a")
# Figure 5: the two ways a loan ends
c = r("survival_curves"); c = c[c.program == "504"]
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.1), layout="constrained", sharex=True, sharey=True)
for ax, co in zip(axs, ["FY2005-2008", "FY2009-2012"]):
    g = c[c.cohort == co]; a = g[g.event == "charged off"].set_index("years").incidence_pct; b = g[g.event == "paid in full"].set_index("years").incidence_pct
    x = a.index.intersection(b.index); a, b = a[x], b[x]
    ax.fill_between(x, 0, a, color=ORANGE, alpha=.85, lw=0, label="Charged off"); ax.fill_between(x, a, 100-b, color="#E3E3E3", lw=0, label="Still active")
    ax.fill_between(x, 100-b, 100, color=BLUE, alpha=.75, lw=0, label="Paid in full"); ax.set_title("Approved "+co.replace("-", " to ")); ax.set(xlabel="Years since first disbursement", ylim=(0, 100), xlim=(0, x.max()))
axs[0].set_ylabel("Share of loans (%)"); h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, frameon=False, ncols=3, loc="outside lower center"); done(fig, "fig5_competing_outcomes")
# One-column copies of Figures 1 and 3 for the two-column PDF
if FINAL:
    plt.rcParams.update({"font.size": 7.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5})
    save = lambda fig, name: (fig.savefig(PF/f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None}), plt.close(fig))
    c = r("survival_curves"); c = c[(c.program == "504") & (c.event == "charged off")]; fig, ax = plt.subplots(figsize=(3.4, 2.9), layout="constrained")
    for k, (col, ls) in sty.items():
        g = c[c.cohort == k]
        ax.plot(g.years, g.incidence_pct, color=col, ls=ls, lw=1.9 if k == "FY2005-2008" else 1.4, label=k.replace("-", " to ")); ax.fill_between(g.years, g.ci_low, g.ci_high, color=col, alpha=.15, lw=0)
    ax.set(xlabel="Years since first disbursement", ylabel="Loans charged off (%)", xlim=(0, None), ylim=(0, None)); ax.grid(axis="y", color="#E5E5E5"); ax.set_axisbelow(True)
    fig.legend(frameon=False, ncols=2, loc="outside lower center"); save(fig, "fig1_curves_by_cohort")
    t = r("chargeoff_by_sector"); t = t[(t.horizon_years == 10) & t.rate_pct.notna()].sort_values("rate_pct"); y = range(len(t)); few = t.note.eq("few events").to_numpy()
    fig, ax = plt.subplots(figsize=(3.4, 4.1), layout="constrained"); ax.hlines(y, t.ci_low, t.ci_high, color=BLUE, lw=1.3)
    ax.scatter(t.rate_pct, y, s=18, color=["white" if f else BLUE for f in few], edgecolor=BLUE, zorder=3, linewidth=1.1); ax.axvline(a10, color=GREY, lw=.8, ls="--", zorder=0)
    ax.text(a10+.7, len(t)-.35, f"All sectors {a10:.1f}%", color=GREY, fontsize=7.5, va="bottom")
    short = {"Accommodation (excl. food services)": "Accommodation", "Health care and social assistance": "Health care, social assist.", "Administrative and waste services": "Administrative and waste", "Arts, entertainment and recreation": "Arts and recreation", "Manufacturing (excl. food)": "Manufacturing", "Wholesale (excl. grocery)": "Wholesale", "Transportation and warehousing": "Transport, warehousing"}
    ax.set_yticks(list(y), [f"{short.get(a, a)} ({int(n):,})" for a, n in zip(t.sector_name, t.loans)]); ax.set_ylim(-.6, len(t)+.5); ax.set_xlim(0, None)
    ax.set_xlabel("Charged off within 10 years (%)"); ax.grid(axis="x", color="#E5E5E5"); ax.set_axisbelow(True); save(fig, "fig2_sector")
print("figures written")
