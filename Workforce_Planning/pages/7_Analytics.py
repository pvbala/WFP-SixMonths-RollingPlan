import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import database as db
from common import bootstrap, plan_banner

sys_cfg, plan, L = bootstrap("Function 5: Analytics")

st.header("Function 5: Analytics")
plan_banner(plan)
st.caption("Scoped to the active Workforce Plan only.")

CHANNELS = ["ep", "ba", "internal", "trainee"]

if plan is None:
    st.warning("No active Workforce Plan. Set one up in Application Configuration first.")
else:
    rows = db.all_rows(plan.id)
    if not rows:
        st.info("No data yet in this plan. Enter demand, supply, or rampdown/attrition first.")
    else:
        df = pd.DataFrame([{
            "customer": r.customer,
            "primary_technology": r.primary_technology,
            "ep": r.ep,
            "ba": r.ba,
            "internal": r.internal,
            "trainee": r.trainee,
            "gross_demand": r.gross_demand,
            "total_supply": r.total_supply,
        } for r in rows])

        tab1, tab2, tab3 = st.tabs([
            "Sourcing Mix by Technology",
            "Customer Concentration (Pareto)",
            "Customer × Technology Heatmap",
        ])

        # ---------------------------------------------------- Metric 1
        with tab1:
            st.subheader("Sourcing mix by technology")
            st.caption(
                f"% of Total Supply from each channel ({L['ep']}, {L['ba']}, {L['internal']}, "
                f"{L['trainee']}), per {L['primary_technology']}."
            )
            grp = df.groupby("primary_technology")[CHANNELS].sum().reset_index()
            grp["total"] = grp[CHANNELS].sum(axis=1)
            safe_total = grp["total"].replace(0, 1)
            for ch in CHANNELS:
                grp[ch + "_pct"] = grp[ch] / safe_total * 100

            channel_label_map = {f"{ch}_pct": L[ch] for ch in CHANNELS}
            melt = grp.melt(
                id_vars="primary_technology",
                value_vars=[f"{ch}_pct" for ch in CHANNELS],
                var_name="channel", value_name="pct",
            )
            melt["channel"] = melt["channel"].map(channel_label_map)

            fig1 = px.bar(
                melt, x="primary_technology", y="pct", color="channel", barmode="stack",
                labels={"primary_technology": L["primary_technology"], "pct": "% of Total Supply", "channel": "Sourcing Channel"},
            )
            fig1.update_yaxes(range=[0, 100])
            st.plotly_chart(fig1, use_container_width=True)

            with st.expander("Underlying data"):
                st.dataframe(grp.drop(columns=["total"]), use_container_width=True)

        # ---------------------------------------------------- Metric 2
        with tab2:
            st.subheader("Customer concentration (Pareto)")
            st.caption(f"Total {L['gross_demand']} per {L['customer']}, ranked descending, with cumulative %.")

            cust = (df.groupby("customer")["gross_demand"].sum()
                    .reset_index().sort_values("gross_demand", ascending=False).reset_index(drop=True))
            total_demand = max(cust["gross_demand"].sum(), 1)
            cust["cumulative_pct"] = cust["gross_demand"].cumsum() / total_demand * 100

            fig2 = go.Figure()
            fig2.add_bar(x=cust["customer"], y=cust["gross_demand"], name=L["gross_demand"])
            fig2.add_scatter(
                x=cust["customer"], y=cust["cumulative_pct"], name="Cumulative %",
                yaxis="y2", mode="lines+markers",
            )
            fig2.update_layout(
                xaxis=dict(title=L["customer"]),
                yaxis=dict(title=L["gross_demand"]),
                yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 100]),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            st.plotly_chart(fig2, use_container_width=True)

            with st.expander("Underlying data"):
                st.dataframe(cust, use_container_width=True)

        # ---------------------------------------------------- Metric 3
        with tab3:
            st.subheader("Customer × technology demand heatmap")
            st.caption(f"{L['gross_demand']} for each {L['customer']}–{L['primary_technology']} combination.")

            heat = df.groupby(["customer", "primary_technology"])["gross_demand"].sum().reset_index()
            pivot = heat.pivot(index="customer", columns="primary_technology", values="gross_demand").fillna(0)

            fig3 = px.imshow(
                pivot,
                labels=dict(x=L["primary_technology"], y=L["customer"], color=L["gross_demand"]),
                color_continuous_scale="Blues", text_auto=True, aspect="auto",
            )
            st.plotly_chart(fig3, use_container_width=True)

            with st.expander("Underlying data"):
                st.dataframe(pivot, use_container_width=True)