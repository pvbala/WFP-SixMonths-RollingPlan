import streamlit as st

import database as db
import master_data as md
from common import bootstrap, plan_banner

sys_cfg, plan, L = bootstrap("Function 1: Demand Entry")
SL_ON = sys_cfg.service_line_enabled
GR_ON = sys_cfg.grade_enabled
ST_ON = sys_cfg.secondary_technology_enabled

st.header("Function 1: Demand entry & WFP generation")
plan_banner(plan)

# Keys for every entry-step widget, so a successful save can fully reset the
# form (previously only the service-line list was cleared, leaving stale
# Technology/Grade/Demand Count values behind and showing a false "Mismatch"
# for the next, still-empty entry).
FORM_KEYS = ["f1_customer", "f1_location", "f1_start_date",
             "f1_primary_tech", "f1_secondary_tech", "f1_grade", "f1_demand_count"]


def reset_form():
    for key in FORM_KEYS:
        if key in st.session_state:
            del st.session_state[key]
    st.session_state.sl_rows = []
    st.session_state.sl_edit_index = None


if plan is None or not (plan.start_date and plan.end_date):
    st.warning("Set up an active Workforce Plan (with a Start/End Date window) in Application Configuration first.")
else:
    customer = st.selectbox(L["customer"], [""] + md.get_customers(), key="f1_customer")
    if customer:
        info = md.get_customer_info(customer)
        c1, c2 = st.columns(2)
        c1.text_input(L["requirement_iou"], value=info["iou"], disabled=True)
        c2.text_input(L["requirement_sub_iou"], value=info["sub_iou"], disabled=True)

        loc_col, date_col = st.columns(2)
        location = loc_col.selectbox(L["location"], [""] + md.get_locations(), key="f1_location")
        start_date = date_col.date_input(
            L["start_date"], value=None, format="YYYY-MM-DD",
            min_value=plan.start_date, max_value=plan.end_date, key="f1_start_date",
        )

        if location and start_date:
            st.text_input(L["country"], value=md.get_country(location), disabled=True)

            cols = st.columns(4 if (ST_ON and GR_ON) else (3 if (ST_ON or GR_ON) else 2))
            idx = 0
            primary_tech = cols[idx].selectbox(L["primary_technology"], [""] + md.PRIMARY_TECHNOLOGIES, key="f1_primary_tech"); idx += 1
            secondary_tech = ""
            if ST_ON:
                secondary_tech = cols[idx].selectbox(
                    L["secondary_technology"] + " (optional)", [""] + md.SECONDARY_TECHNOLOGIES, key="f1_secondary_tech"); idx += 1
            grade = ""
            if GR_ON:
                grade = cols[idx].selectbox(L["grade"], [""] + md.GRADES, key="f1_grade"); idx += 1
            demand_count = cols[idx].number_input(L["demand_count"], min_value=0, value=0, step=1, key="f1_demand_count")

            # Secondary Technology is optional even when enabled — not required for readiness.
            ready_step3 = primary_tech and (grade or not GR_ON) and demand_count > 0

            if ready_step3:
                if SL_ON:
                    st.subheader(L["service_line"] + "s")
                    if "sl_rows" not in st.session_state:
                        st.session_state.sl_rows = []
                    if "sl_edit_index" not in st.session_state:
                        st.session_state.sl_edit_index = None

                    sl_col, cnt_col, btn_col = st.columns([2, 1, 1])
                    new_sl = sl_col.selectbox(L["service_line"], [""] + md.SERVICE_LINES, key="new_sl")
                    new_cnt = cnt_col.number_input("Requirement count", min_value=0, value=0, step=1, key="new_cnt")
                    if btn_col.button("Add " + L["service_line"].lower()):
                        existing_sls = [r["sl"] for r in st.session_state.sl_rows]
                        if not new_sl or new_cnt <= 0:
                            pass
                        elif new_sl in existing_sls:
                            st.error(f"{new_sl} has already been added — duplicate {L['service_line'].lower()}s "
                                     "are not allowed. Edit the existing entry instead.")
                        else:
                            st.session_state.sl_rows.append({"sl": new_sl, "cnt": new_cnt})
                            st.rerun()

                    total_entered = sum(r["cnt"] for r in st.session_state.sl_rows)
                    for i, r in enumerate(st.session_state.sl_rows):
                        if st.session_state.sl_edit_index == i:
                            ec1, ec2, ec3, ec4 = st.columns([2, 1, 1, 1])
                            edit_sl = ec1.selectbox(
                                L["service_line"], md.SERVICE_LINES,
                                index=md.SERVICE_LINES.index(r["sl"]) if r["sl"] in md.SERVICE_LINES else 0,
                                key=f"edit_sl_{i}",
                            )
                            edit_cnt = ec2.number_input("Requirement count", min_value=0, value=r["cnt"], key=f"edit_cnt_{i}")
                            if ec3.button("Save", key=f"save_edit_{i}"):
                                other_sls = [row["sl"] for j, row in enumerate(st.session_state.sl_rows) if j != i]
                                if edit_sl in other_sls:
                                    st.error(f"{edit_sl} is already used by another row — duplicate "
                                             f"{L['service_line'].lower()}s are not allowed.")
                                else:
                                    st.session_state.sl_rows[i] = {"sl": edit_sl, "cnt": edit_cnt}
                                    st.session_state.sl_edit_index = None
                                    st.rerun()
                            if ec4.button("Cancel", key=f"cancel_edit_{i}"):
                                st.session_state.sl_edit_index = None
                                st.rerun()
                        else:
                            rc1, rc2, rc3, rc4 = st.columns([2, 1, 1, 1])
                            rc1.write(r["sl"])
                            rc2.write(r["cnt"])
                            if rc3.button("Edit", key=f"edit_{i}"):
                                st.session_state.sl_edit_index = i
                                st.rerun()
                            if rc4.button("Remove", key=f"rm_{i}"):
                                st.session_state.sl_rows.pop(i)
                                st.rerun()

                    match = total_entered == demand_count
                    st.metric(f"Total entered vs {L['demand_count'].lower()}", f"{total_entered} / {demand_count}",
                              delta="Match" if match else "Mismatch",
                              delta_color="normal" if match else "inverse")

                    if st.button("Save demand", type="primary", disabled=not match or not st.session_state.sl_rows):
                        rows = []
                        for r in st.session_state.sl_rows:
                            rows.append(dict(
                                plan_id=plan.id,
                                customer=customer, location=location, start_date=start_date,
                                primary_technology=primary_tech,
                                secondary_technology=secondary_tech if (ST_ON and secondary_tech) else None,
                                service_line=r["sl"], grade=grade if GR_ON else None,
                                row_type=db.ROW_TYPE_DEMAND,
                                country=md.get_country(location),
                                requirement_iou=info["iou"], requirement_sub_iou=info["sub_iou"],
                                demand_count=r["cnt"],
                            ))
                        created, updated = db.save_demand_rows(rows)
                        msg = []
                        if created: msg.append(f"{created} new row(s) created")
                        if updated: msg.append(f"{updated} existing row(s) updated (duplicate key — edited instead of duplicated)")
                        reset_form()
                        st.success(("; ".join(msg) if msg else "Saved.") + " The form has been reset for the next entry.")
                        st.rerun()
                else:
                    st.info(f"{L['service_line']} is disabled — this {L['demand_count'].lower()} will be saved as a single row.")
                    if st.button("Save demand", type="primary"):
                        created, updated = db.save_demand_rows([dict(
                            plan_id=plan.id,
                            customer=customer, location=location, start_date=start_date,
                            primary_technology=primary_tech,
                            secondary_technology=secondary_tech if (ST_ON and secondary_tech) else None,
                            service_line=None, grade=grade if GR_ON else None,
                            row_type=db.ROW_TYPE_DEMAND,
                            country=md.get_country(location),
                            requirement_iou=info["iou"], requirement_sub_iou=info["sub_iou"],
                            demand_count=demand_count,
                        )])
                        if created:
                            msg = "Saved 1 new demand row."
                        else:
                            msg = "Duplicate key detected — existing row's " + L["demand_count"] + " was updated instead of creating a new row."
                        reset_form()
                        st.success(msg + " The form has been reset for the next entry.")
                        st.rerun()
