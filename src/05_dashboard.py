"""
05 - Render the two report pages from the Olist warehouse.

Same numbers as the SQL results; the Power BI equivalent is in powerbi/
(see powerbi/README.md for the visual layout).
Output: report/olist_report.pdf, report/page1_delivery.png, report/page2_satisfaction.png
"""
import pathlib
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.duckdb"
OUT = ROOT / "report"
OUT.mkdir(exist_ok=True)

NAVY, TEAL, AMBER, RED, GREY, LIGHT = "#12263A", "#1F7A8C", "#D98324", "#B3392B", "#6B7280", "#EEF2F5"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5DC",
                     "axes.labelcolor": NAVY, "text.color": NAVY, "xtick.color": GREY,
                     "ytick.color": GREY, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "figure.facecolor": "white"})


def q(con, sql):
    return con.execute(sql).df()


def kpi(ax, value, label, sub=""):
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.02, 0.06), 0.96, 0.88, boxstyle="round,pad=0.02,rounding_size=0.06",
                                linewidth=0, facecolor=LIGHT, transform=ax.transAxes))
    ax.text(0.5, 0.58, value, ha="center", va="center", fontsize=21, fontweight="bold", transform=ax.transAxes)
    ax.text(0.5, 0.27, label, ha="center", va="center", fontsize=9.5, color=GREY, transform=ax.transAxes)
    if sub:
        ax.text(0.5, 0.12, sub, ha="center", va="center", fontsize=8, color=TEAL, transform=ax.transAxes)


def header(fig, title, subtitle, right):
    fig.text(0.035, 0.955, title, fontsize=19, fontweight="bold")
    fig.text(0.035, 0.925, subtitle, fontsize=10, color=GREY)
    fig.text(0.965, 0.955, right, fontsize=9, color=GREY, ha="right")
    fig.lines.append(plt.Line2D([0.035, 0.965], [0.912, 0.912], color="#CBD5DC", lw=0.8,
                                transform=fig.transFigure))


def page1(con):
    fig = plt.figure(figsize=(16.5, 11.7))
    header(fig, "Delivery performance",
           "99,441 orders placed on Olist between September 2016 and October 2018",
           "Olist Brazilian e-commerce | Kaggle / olistbr")
    k = q(con, """
        SELECT count(*) AS orders, sum(payment_value) AS revenue,
               avg(delivery_days) FILTER (WHERE delivery_days IS NOT NULL) AS days,
               avg(late_flag) FILTER (WHERE late_flag IS NOT NULL) * 100 AS late,
               avg(review_score) AS review
        FROM warehouse.v_orders""").iloc[0]
    cards = [(f"{k.orders/1000:.1f}k", "orders", "Sep 2016 - Oct 2018"),
             (f"R${k.revenue/1e6:.1f}m", "order value", f"avg R${k.revenue/k.orders:,.0f}"),
             (f"{k.days:.1f}", "average delivery days", "purchase to doorstep"),
             (f"{k.late:.1f}%", "late deliveries", "delivered after the promise"),
             (f"{k.review:.2f}/5", "average review", "99,224 reviews")]
    for i, (v, l, s) in enumerate(cards):
        kpi(fig.add_axes([0.035 + i * 0.188, 0.80, 0.172, 0.09]), v, l, s)

    m = q(con, """SELECT year_month, count(*) AS orders,
                         avg(late_flag) FILTER (WHERE late_flag IS NOT NULL) * 100 AS late
                  FROM warehouse.v_orders WHERE order_status NOT IN ('canceled','unavailable')
                  GROUP BY 1 ORDER BY 1""")
    m = m[m.year_month >= "2017-01"]
    ax = fig.add_axes([0.06, 0.52, 0.40, 0.22])
    ax.bar(m.year_month, m.orders / 1000, color=TEAL, width=0.7)
    ax.set_title("Orders per month (thousands)")
    ax.set_xticks(m.year_month[::2])
    ax.tick_params(axis="x", rotation=45, labelsize=7.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E5EAEE", lw=0.7); ax.set_axisbelow(True)

    ax = fig.add_axes([0.55, 0.52, 0.40, 0.22])
    ax.plot(m.year_month, m.late, color=RED, marker="o", lw=2)
    ax.set_title("Late delivery rate by month (%)")
    ax.set_xticks(m.year_month[::2])
    ax.tick_params(axis="x", rotation=45, labelsize=7.5)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E5EAEE", lw=0.7); ax.set_axisbelow(True)
    ax.annotate("Nov 2017:\nBlack Friday volume", xy=("2017-11", float(m.loc[m.year_month == "2017-11", "late"].iloc[0])),
                xytext=(-70, 18), textcoords="offset points", fontsize=8, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))

    h = q(con, """SELECT delivery_days, count(*) AS orders FROM warehouse.v_orders
                  WHERE delivery_days BETWEEN 0 AND 60 GROUP BY 1 ORDER BY 1""")
    ax = fig.add_axes([0.06, 0.20, 0.40, 0.22])
    ax.bar(h.delivery_days, h.orders, color=TEAL, width=0.9)
    ax.axvline(12.5, color=NAVY, lw=1.2, ls="--")
    ax.text(13.5, h.orders.max() * 0.85, "mean 12.5 days", fontsize=8, color=NAVY)
    ax.set_title("Delivered orders by days from purchase")
    ax.set_xlabel("days")
    ax.spines[["top", "right"]].set_visible(False)

    st = q(con, """SELECT customer_state, count(*) AS orders,
                          avg(late_flag) * 100 AS late
                   FROM warehouse.v_orders GROUP BY 1 HAVING count(*) >= 500
                   ORDER BY late DESC LIMIT 10""")
    ax = fig.add_axes([0.55, 0.20, 0.18, 0.22])
    ax.barh(st.customer_state[::-1], st.late[::-1], color=RED)
    ax.set_title("Late rate by state (%)")
    ax.tick_params(labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)

    reg = q(con, """SELECT customer_region, avg(estimate_days) AS promised,
                           avg(delivery_days) AS actual
                    FROM warehouse.v_orders WHERE delivery_days IS NOT NULL GROUP BY 1 ORDER BY actual DESC""")
    ax = fig.add_axes([0.80, 0.20, 0.15, 0.22])
    y = range(len(reg))
    ax.barh([i + 0.2 for i in y], reg.promised, height=0.38, color="#9DB4C0", label="promised")
    ax.barh([i - 0.2 for i in y], reg.actual, height=0.38, color=TEAL, label="actual")
    ax.set_yticks(list(y), [r[:9] for r in reg.customer_region], fontsize=7.5)
    ax.set_title("Promised vs actual days")
    ax.legend(frameon=False, fontsize=6.5, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)

    fig.text(0.035, 0.035,
             "Late = delivered after the estimated date shown at checkout. 96,476 of 99,441 orders were delivered; "
             "the rest are cancelled, unavailable or still in transit.",
             fontsize=8, color=GREY)
    return fig


def page2(con):
    fig = plt.figure(figsize=(16.5, 11.7))
    header(fig, "Delivery is the product",
           "How much of customer satisfaction is explained by the delivery experience",
           "Olist Brazilian e-commerce | Kaggle / olistbr")

    d = q(con, """SELECT CASE WHEN late_flag = 1 THEN 'late' WHEN late_flag = 0 THEN 'on time'
                              ELSE 'not delivered' END AS outcome,
                         avg(review_score) AS review, count(*) AS orders,
                         avg(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0 END) * 100 AS low
                  FROM warehouse.v_orders WHERE review_score IS NOT NULL GROUP BY 1 ORDER BY review DESC""")
    ax = fig.add_axes([0.06, 0.55, 0.24, 0.30])
    bars = ax.bar(d.outcome, d.review, color=[TEAL, AMBER, RED], width=0.6)
    ax.set_ylim(0, 5)
    ax.set_title("Average review by delivery outcome")
    for b, r in zip(bars, d.review):
        ax.text(b.get_x() + b.get_width() / 2, r + 0.1, f"{r:.2f}", ha="center", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)

    dist = q(con, """SELECT review_score, count(*) FILTER (WHERE late_flag = 0) AS on_time,
                             count(*) FILTER (WHERE late_flag = 1) AS late
                      FROM warehouse.v_orders WHERE review_score IS NOT NULL GROUP BY 1 ORDER BY 1""")
    ax = fig.add_axes([0.38, 0.55, 0.24, 0.30])
    ax.bar(dist.review_score, dist.on_time, color=TEAL, label="on time")
    ax.bar(dist.review_score, dist.late, bottom=dist.on_time, color=RED, label="late")
    ax.set_title("Review distribution (orders)")
    ax.set_xlabel("review score")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)

    lane = q(con, """SELECT CASE WHEN i.seller_state = i.customer_state THEN 'same state' ELSE 'cross state' END AS lane,
                            avg(o.delivery_days) AS days, avg(o.late_flag) * 100 AS late, avg(o.review_score) AS review
                     FROM warehouse.v_items i JOIN warehouse.v_orders o USING (order_key)
                     WHERE o.delivery_days IS NOT NULL GROUP BY 1""")
    ax = fig.add_axes([0.70, 0.55, 0.25, 0.30])
    x = range(len(lane))
    ax.bar([i - 0.2 for i in x], lane.days, width=0.38, color=TEAL, label="avg days")
    ax.set_xticks(list(x), lane.lane)
    ax.set_title("Same-state vs cross-state shipping")
    for i, r in lane.iterrows():
        ax.text(i - 0.2, r.days + 0.3, f"{r.days:.1f}d", ha="center", fontsize=8.5)
        ax.text(i + 0.2, 1, f"{r.late:.1f}% late\n{r.review:.2f} review", ha="center", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)

    cat = q(con, """SELECT category_en, sum(i.price) AS revenue, avg(o.review_score) AS review,
                           avg(o.late_flag) * 100 AS late, count(DISTINCT i.order_key) AS orders
                    FROM warehouse.v_items i JOIN warehouse.v_orders o USING (order_key)
                    WHERE category_en <> 'unknown' GROUP BY 1 HAVING count(DISTINCT i.order_key) >= 200
                    ORDER BY revenue DESC LIMIT 10""")
    ax = fig.add_axes([0.06, 0.10, 0.44, 0.34])
    ax.axis("off")
    ax.set_title("Top 10 categories by revenue", loc="left")
    cols = ["category", "orders", "revenue (R$)", "review", "late %"]
    widths = [0.40, 0.14, 0.18, 0.14, 0.14]
    xpos = [0.0]
    for w in widths[:-1]:
        xpos.append(xpos[-1] + w)
    for c, xp in zip(cols, xpos):
        ax.text(xp, 0.95, c, fontsize=8.5, fontweight="bold", transform=ax.transAxes)
    for row, (_, r) in enumerate(cat.iterrows()):
        y = 0.88 - row * 0.082
        vals = [r.category_en.replace("_", " ")[:26], f"{r.orders:,}", f"{r.revenue:,.0f}",
                f"{r.review:.2f}", f"{r.late:.1f}"]
        for v, xp in zip(vals, xpos):
            ax.text(xp, y, v, fontsize=8, transform=ax.transAxes,
                    color=RED if (v == f"{r.review:.2f}" and r.review < 3.95) else NAVY)

    fr = q(con, """SELECT o.customer_region, sum(i.freight_value) / sum(i.price) * 100 AS freight_pct
                   FROM warehouse.v_items i JOIN warehouse.v_orders o USING (order_key)
                   GROUP BY 1 ORDER BY freight_pct""")
    ax = fig.add_axes([0.57, 0.10, 0.38, 0.34])
    ax.barh(fr.customer_region, fr.freight_pct, color=AMBER)
    ax.set_title("Freight as % of item price, by region")
    for i, v in enumerate(fr.freight_pct):
        ax.text(v + 0.2, i, f"{v:.1f}%", va="center", fontsize=8.5)
    ax.spines[["top", "right"]].set_visible(False)

    fig.text(0.035, 0.035,
             "Late orders average 2.57 out of 5 against 4.29 for on-time orders, and 54% of late orders get one or two stars "
             "against 9% of on-time orders. Undelivered orders average 1.75.",
             fontsize=8, color=GREY)
    return fig


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    f1, f2 = page1(con), page2(con)
    f1.savefig(OUT / "page1_delivery.png", dpi=150, bbox_inches="tight")
    f2.savefig(OUT / "page2_satisfaction.png", dpi=150, bbox_inches="tight")
    with PdfPages(OUT / "olist_report.pdf") as pdf:
        for f in (f1, f2):
            pdf.savefig(f, bbox_inches="tight")
    print("wrote report/olist_report.pdf and the two page PNGs")


if __name__ == "__main__":
    main()
