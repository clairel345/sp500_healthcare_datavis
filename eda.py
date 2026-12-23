import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

#aesthetic choices
paints = {
    "orange" : "#F66854",
    "blue" : "#4FA3E0",
    "purple" : "#87486a",
    "white" : "#FFFFFF",
    "gray" : "#8C8C8C",
    "red" : "#A55159",
    "dark_gray" : "#333333",
    "black" : "#141414"
}

companies = pd.read_csv("NSDC_F26_SP500_companies.csv")
monthly = pd.read_csv("NSDC_F26_SP500_stock_monthly.csv")

ts = pd.read_csv(f"NSDC_F26_SP500_market_timeseries.csv",
                 usecols=["date", "series_id", "adj_close"])
ts["date"] = pd.to_datetime(ts["date"])

#looking at data as a whole first
print(companies.shape, monthly.shape)

cs = companies[(companies["gics_sector"] == "Health Care") & (companies["is_primary_share_class"] == 1)].copy()
cs["market_cap_b"] = cs["market_cap_usd"] / 1e9

#how many companies in health care in our s&p 500 dataset
print(len(cs), "companies in Health Care")

#etf fund that tracks health care sector
ETF = cs["sector_etf"].iloc[0]
print("Sector ETF: ", ETF)

main = companies[companies["is_primary_share_class"] == 1]
weights = main.groupby("gics_sector")["market_cap_usd"].sum() / main["market_cap_usd"].sum()

print(f"Healthcare is {weights['Health Care']:.1%} of the S&P 500 by market value "
      f"(rank {int(weights.rank(ascending=False)['Health Care'])} of 11 sectors)")

###################     WHO DRIVES THE SECTOR        ##########################

top = cs.sort_values("cap_share_of_sector", ascending = False).head(10)
top3_share = top["cap_share_of_sector"].head(3).sum()
main = paints["white"]

fig, ax = plt.subplots(figsize=(12, 4.5), facecolor=paints["black"])
ax.set_facecolor(paints["black"])
colors = [paints["orange"]] * 3 + [paints["gray"]] * 7   #top 3 stand out, the rest are neutral
bars = ax.barh(top["symbol"], top["cap_share_of_sector"] * 100, color=colors)
ax.invert_yaxis()
ax.bar_label(bars, fmt="%.1f%%", padding=3, color=main)
ax.set_xlabel("Share of sector market value (%)", color=main)
ax.set_ylabel("Company", color=main)   #both axes labeled
ax.set_title(f"Health care: top 3 companies = {top3_share:.0%} of the sector", color=main, fontsize=16)
ax.tick_params(colors=main)
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)   #cleaner look
plt.tight_layout()
plt.show()



#What we see: The top companies in the healthcare sector are moderately equal in market value.

###################     WHO PROTECTS THE SECTOR        ##########################

prices = ts[ts["series_id"].isin([ETF, "SPY"])].pivot(index="date", columns="series_id", values="adj_close")
prices = prices.dropna()                          # start on the first day BOTH exist

# rebase so both start at 100
growth = 100 * prices / prices.iloc[0]

fig = px.line(growth, labels={"value": "Value of $100", "date": "", "series_id": ""},
              title=f"Growth of $100: {ETF} (Health Care) vs. SPY (S&P 500)", 
              color_discrete_map={ETF: "#48156c", "SPY": "#A75CB6"},
              template="plotly",
              )

fig.update_layout(plot_bgcolor="#dcdffb", paper_bgcolor="#fbf6ff")
fig.update_traces(line=dict(dash="dash"), selector=dict(name="SPY"))

fig.show()

print(growth.iloc[-1].round(0))



###################     WHO IS HOLDING IT UP        ##########################

spy = ts[ts["series_id"] == "SPY"].set_index("date")["adj_close"]
year_ago = spy[:spy.index[-1] - pd.DateOffset(years=1)].iloc[-1]
spy_1y = spy.iloc[-1] / year_ago - 1

#created new columns of weight and contribution
d = cs.dropna(subset=["ret_1y", "market_cap_b", "gics_sub_industry"]).copy()
d["weight"] = d["market_cap_b"] / d["market_cap_b"].sum()
d["contrib"] = d["weight"] * d["ret_1y"]

#created new dataset for subindustries, one row = one subindustry
sub = d.groupby("gics_sub_industry", as_index=False).agg(
    weight=("weight", "sum"),
    contrib=("contrib", "sum"),
    n_companies=("symbol", "count"),
)

# weighted-average return
sub["ret_1y"] = sub["contrib"] / sub["weight"]
sub["abs_contrib"] = sub["contrib"].abs()

#3 groups: above the dashed line / positive but below it / negative (took from the sector's return)
beat, lag, drag = "Higher Return than S&P 500", "Positive, but below the S&P 500", "Negatively impacted sector return"
sub["role"] = sub["ret_1y"].map(lambda r: beat if r > spy_1y else (lag if r >= 0 else drag))
n_beat = (sub["ret_1y"] > spy_1y).sum()

main = paints["white"]

fig = px.scatter(sub, x="weight", y="ret_1y", size="abs_contrib", color="role",
                 hover_name="gics_sub_industry", text="gics_sub_industry", size_max=100,
                 hover_data={"n_companies": True, "contrib": ":.1%", "abs_contrib": False, "role": False},
                 labels={"weight": "Healthcare market value", "ret_1y": "Return over the last 12 months", "role": ""},
                 color_discrete_map={beat: paints["orange"], lag: paints["blue"], drag: paints["purple"]},
                 category_orders={"role": [beat, lag, drag]},   #legend order
                 title=f"{n_beat} of {len(sub)} Health Care Sub-Industries Surpassed the S&P 500 Over the Last 12 Months")
fig.add_hline(y=spy_1y, line_dash="dash", line_color=paints["gray"], annotation_text=f"S&P 500, last 12 months: {spy_1y:.0%}",
              annotation_position="top right", annotation_font_color=main)
fig.add_hline(y=0, line_color=paints["gray"], line_width=1)
fig.add_annotation(text="Bubble size = how much each sub-industry added to (or took from) the sector's return", xref="paper", yref="paper",
                   x=0, y=-0.2, showarrow=False, font=dict(color=paints["gray"], size=12))
fig.update_traces(textposition="top center", textfont_size=11, textfont_color=main,
                  marker=dict(opacity=0.6, sizemin=14, line=dict(width=0)))
fig.update_xaxes(tickformat=".0%", gridcolor=paints["dark_gray"])
fig.update_yaxes(tickformat=".0%", gridcolor=paints["dark_gray"])
fig.update_layout(plot_bgcolor=paints["black"], paper_bgcolor=paints["black"], title_font_size=22,
                  font_color=main, title_font_color=main, legend_font_color=main,
                  legend=dict(orientation="h", x=0, y=1.08))
fig.show()


###############     SPECIAL INSIGHT     ######################

#rolling 12-month volatility: Biotechnology vs rest of health care
m = monthly[(monthly["gics_sector"] == "Health Care") & (monthly["month_complete"] == 1) & (monthly["is_primary_share_class"] == 1)]
m = m.merge(companies[["symbol", "gics_sub_industry"]], on="symbol")
m["group"] = m["gics_sub_industry"].map(lambda s: "Biotechnology" if s == "Biotechnology" else "Other Health Care Sub-Industries")

#one equal-weighted return per group per month, then 12-month rolling std, annualized
port = m.groupby(["month", "group"])["monthly_return"].mean().unstack()
vol = port.rolling(12).std().dropna() * 12**0.5
vol.index = pd.to_datetime(vol.index)

main = paints["white"]

fig = px.line(vol, line_shape="linear",
              labels={"value": "Volatility (higher = more risk)", "month": "Year", "group": ""},
              color_discrete_map={"Biotechnology": paints["orange"], "Other Health Care Sub-Industries": paints["red"]},
              title="Biotechnology Volatility Spiked During Covid While Other Healthcare Industries Decreased In Volatility")
fig.update_traces(line=dict(width=4), selector=dict(name="Biotechnology"))                                  #thick solid = the focus
fig.update_traces(line=dict(width=2, dash="dot"), selector=dict(name="Other Health Care Sub-Industries"))   #thin dotted = comparison
fig.add_vrect(x0="2020-02-01", x1="2021-12-31", fillcolor="#9c989e", opacity=0.12, line_width=0,
              annotation_text="Coronavirus Time Period", annotation_font_color=main)                                   #label readable on black
fig.update_xaxes(range=["2018-01-01", "2024-01-01"], gridcolor="#333333")
fig.update_yaxes(tickformat=".0%", gridcolor="#333333")                                                     #dim grid = less clutter
fig.update_layout(plot_bgcolor=paints["black"], paper_bgcolor=paints["black"], title_font_size=22,
                  font_color=main, title_font_color=main, legend_font_color=main,
                  legend=dict(x=0.01, y=0.99, xanchor="left", yanchor="top"))                               #legend inside plot, out of the way
fig.show()
