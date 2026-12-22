# -*- coding: utf-8 -*-
"""SNA SPARSH payment workflow. Uses a separate per-user JSON store; does not mutate Master Data."""
from pathlib import Path
from datetime import date, datetime
import json, io
import pandas as pd
import streamlit as st

# Transcribed only from the user's uploaded Budget Head Wise Details screenshots and
# Fund Allocation Report. Rows with zero limits remain visible but cannot accept payment.
SEED_ROWS = [
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Composite School Grant","sub_component":"Annual Grant (Up to Highest Class X or XII)","total_limit":52500,"actual_expenditure":0,"block_amount":0,"available_limit":52500,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Composite School Grant","sub_component":"Annual Grant (Up to Highest Class X or XII)","total_limit":37500,"actual_expenditure":0,"block_amount":0,"available_limit":37500,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"RTE Entitlements","sub_component":"Community Mobilization","total_limit":11040,"actual_expenditure":0,"block_amount":0,"available_limit":11040,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Special Project for Equity","sub_component":"Project - Girls Empowerment (Secondary)","total_limit":8500,"actual_expenditure":0,"block_amount":0,"available_limit":8500,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Kasturba Gandhi Balika Vidyalaya (KGBV)","sub_component":"Special Projects for Equity (Elementary)","total_limit":7500,"actual_expenditure":0,"block_amount":0,"available_limit":7500,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Provision for Children with Special Needs (CWSN) - Recurring","sub_component":"Inclusive Education (Student Oriented Components) (upto Highest Class X or XII)","total_limit":4200,"actual_expenditure":0,"block_amount":2100,"available_limit":2100,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Quality Components (Elementary)","sub_component":"Funds for Quality (LEP, Innovation, Guidance etc.(Elementary)","total_limit":3000,"actual_expenditure":0,"block_amount":0,"available_limit":3000,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Media and Community Mobilization","sub_component":"Community Mobilization (Secondary)","total_limit":2760,"actual_expenditure":0,"block_amount":0,"available_limit":2760,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Quality Components (Secondary and Sr. Secondary)","sub_component":"Funds for Quality (LEP, Innovation, Guidance etc.(Secondary)","total_limit":2000,"actual_expenditure":0,"block_amount":0,"available_limit":2000,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Access & Retention","sub_component":"Opening of New/ Upgraded Schools","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"ICT and Digital Initiatives","sub_component":"Recurring Component (ICT and Digital Initiatives upto Highest Class XII)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Kasturba Gandhi Balika Vidyalaya (KGBVs)","sub_component":"KGBVs - Type- IV (NR) (New) (Classes IX – XII)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"Introduction of Vocational Education at Secondary & Higher Secondary","sub_component":"Recurring support VE - Existing","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130101","object_head":"12","component":"SAMAGRA SHIKSHA","sub_component":"PM-JANMAN","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Quality Interventions Secondary","sub_component":"Training for In-service Teacher and Head Teachers SEC","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Financial Support for Teachers Secondary","sub_component":"Financial Support for Teachers (HMs/Teachers) Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Gender and Equity Secondary","sub_component":"KGBV Hostel Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Gender and Equity Secondary","sub_component":"Rani Laxmibai Atma Raksha Prashikshan Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Inclusive Education Secondary","sub_component":"Provision for Children with Special Needs (CWSN) Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Introduction of Vocational Education at Secondary & Higher Secondary","sub_component":"Recurring support VE - Existing","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Access & Retention","sub_component":"Netaji Subhas Chandra Avasiya Vidyalay SEC","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130102","object_head":"12","component":"Access & Retention","sub_component":"Transport and Escort Facilities (SEC)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Quality Interventions Secondary","sub_component":"Funds for Quality (LEP, Innovation, Guidance etc) SEC","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Quality Interventions Secondary","sub_component":"Training for In-service Teacher and Head Teachers SEC","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Financial Support for Teachers Secondary","sub_component":"Financial Support for Teachers (HMs/Teachers) Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Gender and Equity Secondary","sub_component":"Kasturba Gandhi Balika Vidyalaya (KGBVs) SEC","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Inclusive Education Secondary","sub_component":"Provision for Children with Special Needs (CWSN) Secondary","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Introduction of Vocational Education at Secondary & Higher Secondary","sub_component":"Recurring support VE - New","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"SEC","budget_head":"2202021130103","object_head":"12","component":"Introduction of Vocational Education at Secondary & Higher Secondary","sub_component":"Recurring support VE - Existing","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Inclusive Education ELEMENTARY","sub_component":"Provision for Children with Special Needs (CWSN) ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"RTE Entitlements","sub_component":"Reimbursement towards expenditure incurred for 25 percent of Admission under 12 (1) (c) RTE Act","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"RTE Entitlements","sub_component":"Support to SCPCR","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Program Management","sub_component":"Program Management (MMMER)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Financial Support for Teachers","sub_component":"Financial Support for Teachers (HMs/Teachers)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Special Training for age appropriate admission of Out-of-School Children (OoSC) at Elementary Level","sub_component":"Special Training for OoSC - Non-Residential (Fresh)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Special Training for age appropriate admission of Out-of-School Children (OoSC) at Elementary Level","sub_component":"Special Training for OoSC - Residential (Fresh)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Special Training for age appropriate admission of Out-of-School Children (OoSC) at Elementary Level","sub_component":"Intervention for Migrant Children/ Seasonal Hostel - (Residential)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"ICT and Digital Initiatives (Elementary)","sub_component":"Recurring Components (ICT and Digital Initiative upto Highest Class VIII)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Support at pre-school level","sub_component":"Pre-Primary (Recurring)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Academic support through BRC/URC/CRC","sub_component":"Provision for BRCs/URCs","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Kasturba Gandhi Balika Vidyalaya (KGBV)","sub_component":"KGBV- Type-I (NR) (New) (Classes VI-VIII)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"TEACHER EDUCATION","sub_component":"Program and Activities and Specific Projects for Research activities (DIETs)","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Quality Interventions ELEMENTARY","sub_component":"Early Childhood Care and Education (ECCE) ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Access and Retention ELEMENTARY","sub_component":"Netaji Subhas Chandra Avasiya Vidyalay ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Access and Retention ELEMENTARY","sub_component":"Transport and Escort Facilities ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Quality Interventions ELEMENTARY","sub_component":"Academic support through BRC/URC/CRC ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Quality Interventions ELEMENTARY","sub_component":"ICT and Digital Initiatives ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Quality Interventions ELEMENTARY","sub_component":"Foundational Literacy and Numeracy-FS ELEMENTARY","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Gender and Equity ELEMENTARY","sub_component":"Kasturba Gandhi Balika Vidyalaya (KGBVs) ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
 {"level":"ELE","budget_head":"2202021130101","object_head":"12","component":"Gender and Equity ELEMENTARY","sub_component":"Special Project for Equity ELE","total_limit":0,"actual_expenditure":0,"block_amount":0,"available_limit":0,"validity":"31-03-2027"},
]

def _store_path(username):
    return Path("output") / "user_data" / str(username).strip().lower() / "sna_sparsh_data.json"

def _load(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            d=json.loads(path.read_text(encoding="utf-8"))
            if isinstance(d,dict): return d
        except Exception: pass
    d={"schema_version":1,"allocation_rows":SEED_ROWS,"payments":[],"office":{"name":"राजकीय उच्च माध्यमिक विद्यालय, रोजड़ी","district":"जयपुर","financial_year":"2026-27"}}
    _save(path,d)
    return d

def _save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(path)

def render(context):
    st.markdown("""<div class='main-header' style='padding:14px;margin-bottom:14px'><h2 style='color:#f4d03f;margin:0'>SNA SPARSH भुगतान प्रबंधन पोर्टल</h2><p style='color:#aed6f1;margin:4px 0 0'>Budget Head • Component • Sub-component • Available Limit • Payment Sanction</p></div>""",unsafe_allow_html=True)
    if st.button("⬅ मुख्य डैशबोर्ड पर वापस जाएँ",key="back_dashboard_sna_sparsh"):
        st.query_params["page"]="dashboard"; st.rerun()
    username=str(st.session_state.get("logged_username") or "").strip().lower()
    if not username:
        st.error("लॉगिन उपयोगकर्ता उपलब्ध नहीं है।"); return
    path=_store_path(username); data=_load(path)
    rows=data.get("allocation_rows",[]); payments=data.get("payments",[])
    office=data.get("office",{})
    st.info("यह SNA SPARSH का अलग डेटा-स्टोर है। पुराने Master Data, SNA रिकॉर्ड और CNA/NSS रिकॉर्ड में कोई परिवर्तन नहीं किया जाता।")
    with st.expander("१. कार्यालय एवं वित्तीय वर्ष",expanded=True):
        a,b,c=st.columns(3)
        with a: office["name"]=st.text_input("विद्यालय / कार्यालय",office.get("name",""),key="sparsh_office")
        with b: office["district"]=st.text_input("जिला",office.get("district","जयपुर"),key="sparsh_district")
        with c: office["financial_year"]=st.selectbox("वित्तीय वर्ष",["2026-27","2027-28","2025-26"],index=0,key="sparsh_fy")
        data["office"]=office
        if st.button("कार्यालय विवरण सुरक्षित करें",key="sparsh_save_office"):_save(path,data); st.success("सुरक्षित हो गया।")
    with st.expander("२. फंड एलोकेशन एवं उपलब्ध सीमा देखें / संशोधित करें", expanded=False):
        if rows:
            df=pd.DataFrame(rows)
            show=df[["level","budget_head","object_head","component","sub_component","total_limit","actual_expenditure","block_amount","available_limit","validity"]].rename(columns={"level":"स्तर","budget_head":"Budget Head","object_head":"Object Head","component":"Component","sub_component":"Sub-component","total_limit":"Total Limit ₹","actual_expenditure":"Actual Expenditure ₹","block_amount":"Block Amount ₹","available_limit":"Available Limit ₹","validity":"Validity"})
            st.dataframe(show,use_container_width=True,hide_index=True)

        # Allocation editor: edits only this user's SNA SPARSH JSON store.
        # Allocation editor is inside the collapsed allocation menu.
            if rows:
                alloc_labels = [
                    f"{i+1}. {r.get('component','')} / {r.get('sub_component','')} | BH {r.get('budget_head','')} | वर्तमान ₹{float(r.get('total_limit',0) or 0):,.2f}"
                    for i, r in enumerate(rows)
                ]
                edit_idx = st.selectbox("जिस Component की राशि बदलनी है", range(len(rows)),
                                        format_func=lambda i: alloc_labels[i], key="sparsh_edit_alloc_idx")
                target = rows[edit_idx]
                e1, e2, e3 = st.columns(3)
                with e1:
                    new_total = st.number_input("संशोधित कुल आवंटन राशि (₹)",
                        min_value=0.0, max_value=100000000.0,
                        value=float(target.get("total_limit", 0) or 0), step=500.0,
                        key=f"sparsh_edit_total_{edit_idx}")
                with e2:
                    new_block = st.number_input("ब्लॉक / आरक्षित राशि (₹)",
                        min_value=0.0, max_value=100000000.0,
                        value=float(target.get("block_amount", 0) or 0), step=100.0,
                        key=f"sparsh_edit_block_{edit_idx}")
                with e3:
                    st.metric("पहले का वास्तविक व्यय", f"₹{float(target.get('actual_expenditure',0) or 0):,.2f}")
                spent_now = float(target.get("actual_expenditure", 0) or 0)
                if new_total < spent_now + new_block:
                    st.error("कुल आवंटन, व्यय और ब्लॉक राशि के योग से कम नहीं हो सकता।")
                else:
                    if st.button("आवंटन संशोधन सुरक्षित करें", key=f"sparsh_save_alloc_{edit_idx}"):
                        old_total = float(target.get("total_limit", 0) or 0)
                        old_block = float(target.get("block_amount", 0) or 0)
                        target["total_limit"] = round(float(new_total), 2)
                        target["block_amount"] = round(float(new_block), 2)
                        target["available_limit"] = round(float(new_total) - spent_now - float(new_block), 2)
                        history = target.setdefault("revision_history", [])
                        history.append({
                            "date": datetime.now().isoformat(timespec="seconds"),
                            "old_total_limit": old_total, "new_total_limit": float(new_total),
                            "old_block_amount": old_block, "new_block_amount": float(new_block),
                            "operator": username
                        })
                        data["allocation_rows"] = rows
                        _save(path, data)
                        st.success("फंड एलोकेशन संशोधित हो गया। उपलब्ध शेष राशि पुनः गणना कर दी गई है।")
                        st.rerun()
            else:
                st.info("कोई आवंटन रिकॉर्ड उपलब्ध नहीं है।")
        if rows:
            st.markdown("#### Component-wise वित्तीय स्थिति")
            summary_rows = []
            for r in rows:
                total = float(r.get("total_limit", 0) or 0)
                spent = float(r.get("actual_expenditure", 0) or 0)
                blocked = float(r.get("block_amount", 0) or 0)
                balance = max(0.0, total - spent - blocked)
                r["available_limit"] = balance
                summary_rows.append({
                    "Component": r.get("component", ""),
                    "Sub-component": r.get("sub_component", ""),
                    "कुल आवंटन ₹": total, "व्यय ₹": spent,
                    "ब्लॉक राशि ₹": blocked, "शेष राशि ₹": balance
                })
            st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

        with st.expander("आवंटन डेटा CSV से अपडेट करें",expanded=False):
            st.caption("CSV में level,budget_head,object_head,component,sub_component,total_limit,actual_expenditure,block_amount,available_limit,validity कॉलम रखें। अपडेट केवल SNA SPARSH की अलग फाइल में होगा।")
            up=st.file_uploader("Allocation CSV",type=["csv"],key="sparsh_alloc_csv")
            if up is not None:
                try:
                    imported=pd.read_csv(up).fillna("")
                    required={"level","budget_head","object_head","component","sub_component","total_limit","actual_expenditure","block_amount","available_limit"}
                    if not required.issubset(set(imported.columns)): st.error("CSV में आवश्यक कॉलम नहीं हैं।")
                    elif st.button("CSV आवंटन लागू करें",key="sparsh_apply_csv"):
                        data["allocation_rows"]=imported.to_dict(orient="records"); _save(path,data); st.success("आवंटन डेटा अपडेट हुआ।"); st.rerun()
                except Exception as e: st.error(f"CSV पढ़ने में त्रुटि: {e}")

    st.markdown("### ३. नया भुगतान दर्ज करें")
    levels=["SEC","ELE"]
    level=st.radio("विद्यालय स्तर",levels,horizontal=True,format_func=lambda x:"Secondary" if x=="SEC" else "Elementary",key="sparsh_level")
    eligible=[r for r in rows if str(r.get("level","SEC")).upper()==level]
    comps=sorted(set(str(r.get("component","")) for r in eligible if r.get("component")))
    if not comps: st.warning("इस स्तर के लिए Component उपलब्ध नहीं है।")
    else:
        comp=st.selectbox("Component",comps,key=f"sparsh_comp_{level}")
        subrows=[r for r in eligible if r.get("component")==comp]
        subs=[f"{r.get('sub_component','')} | BH {r.get('budget_head','')} | उपलब्ध ₹{float(r.get('available_limit',0) or 0):,.2f}" for r in subrows]
        sel=st.selectbox("Sub-component / Budget Head",range(len(subrows)),format_func=lambda i:subs[i],key=f"sparsh_sub_{level}_{comp}")
        alloc=subrows[sel]
        available=float(alloc.get("available_limit",0) or 0)
        st.metric("वर्तमान उपलब्ध सीमा",f"₹ {available:,.2f}")

        # Read-only integration with the existing masters. No master schema/data is changed.
        svc=None; employee_rows=[]; vendor_rows=[]; beneficiary_rows=[]
        try:
            from master_data_service import get_service
            svc=get_service(username)
            employee_rows=svc.employee_catalog()
            vendor_rows=svc.get_rows_for_purpose("vendor", active_only=True)
            beneficiary_rows=svc.get_rows_for_purpose("beneficiary", active_only=True)
        except Exception as ex:
            st.warning(f"मास्टर डेटा लोड करने में समस्या: {ex}")

        def _pick(row, aliases):
            norm=lambda x: ''.join(ch.lower() for ch in str(x) if ch.isalnum())
            wanted={norm(a) for a in aliases}
            for k,v in (row or {}).items():
                if norm(k) in wanted and str(v or '').strip(): return v
            return ""
        def _bank(row, purpose=None):
            if purpose and svc:
                try:
                    b=svc.bank_details_for_purpose(purpose,row)
                    # Branch is read through aliases from the same existing record.
                    b['branch']=_pick(row,["Bank Branch","Branch Name","Branch","बैंक शाखा","शाखा"])
                    return b
                except Exception: pass
            return {"bank":_pick(row,["Bank Name","Bank","बैंक का नाम","बैंक"]),
                    "branch":_pick(row,["Bank Branch","Branch Name","Branch","बैंक शाखा","शाखा"]),
                    "account":_pick(row,["Account Number","Account No","Bank Account","खाता संख्या","खाता नंबर"]),
                    "ifsc":_pick(row,["IFSC","IFSC Code","आईएफएससी कोड"])}
        def _entity_name(row):
            return _pick(row,["Vendor Name","Beneficiary Name","Name","Firm Name","Party Name","Supplier Name","नाम","फर्म का नाम","वेंडर का नाम","लाभार्थी का नाम"]) or str(row.get("_record_id","रिकॉर्ड"))

        payee_type=st.radio("भुगतान का प्रकार",["Vendor को सीधे भुगतान","Beneficiary को सीधे भुगतान","Paid by Me"],
                            horizontal=True,key="sparsh_payee_type")
        selected_employee={}; selected_payee={}; bank={}
        # Keep master selection outside st.form so Streamlit can rerun immediately on selection.
        if payee_type=="Paid by Me":
            if employee_rows:
                emp_labels=[f"{e.get('employee_name','')} | ID: {e.get('employee_id','')} | {e.get('designation','')}" for e in employee_rows]
                emp_idx=st.selectbox("कर्मचारी / शिक्षक चुनें",options=list(range(len(employee_rows))),
                    format_func=lambda i:emp_labels[i],key="sparsh_paid_by_me_employee",label_visibility="visible")
                selected_employee=employee_rows[emp_idx]
                bank={"bank":selected_employee.get("bank_name",""),"branch":selected_employee.get("bank_branch",""),
                      "account":selected_employee.get("account",""),"ifsc":selected_employee.get("ifsc","")}
                with st.container(border=True):
                    st.markdown("**Employee Master से प्राप्त बैंक एवं कर्मचारी विवरण**")
                    a1,a2=st.columns(2); a3,a4=st.columns(2); a5,a6=st.columns(2)
                    a1.text_input("कर्मचारी नाम",str(selected_employee.get("employee_name","")),disabled=True,key="sparsh_emp_name_view")
                    a2.text_input("Employee ID",str(selected_employee.get("employee_id","")),disabled=True,key="sparsh_emp_id_view")
                    a3.text_input("पदनाम",str(selected_employee.get("designation","")),disabled=True,key="sparsh_emp_desig_view")
                    a4.text_input("बैंक का नाम",str(bank.get("bank","")),disabled=True,key="sparsh_emp_bank_view")
                    a5.text_input("बैंक शाखा",str(bank.get("branch","")),disabled=True,key="sparsh_emp_branch_view")
                    a6.text_input("खाता संख्या / IFSC",f"{bank.get('account','')} / {bank.get('ifsc','')}",disabled=True,key="sparsh_emp_ac_ifsc_view")
            else:
                st.error("Employee Master में सक्रिय कर्मचारी रिकॉर्ड नहीं मिले। Master Data में कर्मचारी रिकॉर्ड जाँचें।")
        else:
            purpose_key="vendor" if payee_type.startswith("Vendor") else "beneficiary"
            master_rows=vendor_rows if purpose_key=="vendor" else beneficiary_rows
            if master_rows:
                labels=[_entity_name(r) for r in master_rows]
                payee_idx=st.selectbox("Vendor चुनें" if purpose_key=="vendor" else "Beneficiary चुनें",
                    options=list(range(len(master_rows))),format_func=lambda i:labels[i],key=f"sparsh_{purpose_key}_select")
                selected_payee=master_rows[payee_idx]
                bank=_bank(selected_payee,purpose_key)
                with st.container(border=True):
                    st.markdown("**मास्टर रिकॉर्ड से प्राप्त बैंक विवरण**")
                    b1,b2=st.columns(2); b3,b4=st.columns(2)
                    b1.text_input("बैंक का नाम",str(bank.get("bank","")),disabled=True,key=f"sparsh_{purpose_key}_bank_view")
                    b2.text_input("बैंक शाखा",str(bank.get("branch","")),disabled=True,key=f"sparsh_{purpose_key}_branch_view")
                    b3.text_input("खाता संख्या",str(bank.get("account","")),disabled=True,key=f"sparsh_{purpose_key}_account_view")
                    b4.text_input("IFSC कोड",str(bank.get("ifsc","")),disabled=True,key=f"sparsh_{purpose_key}_ifsc_view")
            else:
                st.warning(f"मौजूदा {('Vendor' if purpose_key=='vendor' else 'Beneficiary')} Master में सक्रिय रिकॉर्ड नहीं मिला। भुगतान स्क्रीन से नया मास्टर रिकॉर्ड जोड़ने की सुविधा इस build में उपलब्ध नहीं है।")

        # Compact two-column rows reduce vertical scrolling. Selection controls remain outside form.
        with st.form("sparsh_payment_form", clear_on_submit=False):
            st.markdown("**बिल एवं भुगतान विवरण**")
            c1,c2=st.columns(2)
            with c1:
                bill=st.text_input("बिल / वाउचर संख्या")
                bill_date=st.date_input("बिल दिनांक",value=date.today())
                amount=st.number_input("भुगतान राशि ₹",min_value=0.0,max_value=10000000.0,step=100.0)
            with c2:
                vendor_default=_entity_name(selected_payee) if selected_payee else (selected_employee.get("employee_name","") if payee_type=="Paid by Me" else "")
                vendor=st.text_input("Vendor / लाभार्थी / भुगतान प्राप्तकर्ता",value=vendor_default)
                purpose=st.text_input("भुगतान का विवरण / प्रयोजन")
                order_no=st.text_input("स्वीकृति आदेश क्रमांक")
            submitted=st.form_submit_button("भुगतान प्रविष्टि सुरक्षित करें",use_container_width=True)
        if submitted:
            if payee_type=="Paid by Me" and not selected_employee:
                st.error("Paid by Me के लिए Employee Master से कर्मचारी चुनना आवश्यक है।")
            elif payee_type!="Paid by Me" and not selected_payee:
                st.error("Vendor / Beneficiary Master से प्राप्तकर्ता चुनना आवश्यक है।")
            elif not bill.strip() or not vendor.strip() or not purpose.strip(): st.error("बिल संख्या, प्राप्तकर्ता और प्रयोजन भरना आवश्यक है।")
            elif amount<=0: st.error("भुगतान राशि शून्य से अधिक होनी चाहिए।")
            elif amount>available: st.error(f"अपर्याप्त बजट! उपलब्ध ₹{available:,.2f} है; भुगतान राशि इससे अधिक नहीं हो सकती।")
            else:
                entry={"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"level":level,"budget_head":alloc.get("budget_head"),"object_head":alloc.get("object_head"),"component":comp,"sub_component":alloc.get("sub_component"),"bill":bill.strip(),"bill_date":bill_date.isoformat(),"amount":round(float(amount),2),"vendor":vendor.strip(),"purpose":purpose.strip(),"order_no":order_no.strip(),
                    "payment_type":payee_type,"payee_master_record_id":selected_payee.get("_record_id","") if selected_payee else "",
                    "payee_bank_name":bank.get("bank", ""),"payee_bank_branch":bank.get("branch", ""),"payee_account":bank.get("account", ""),"payee_ifsc":bank.get("ifsc", ""),
                    "staff_name":selected_employee.get("employee_name","") if payee_type=="Paid by Me" else "",
                    "staff_employee_id":selected_employee.get("employee_id","") if payee_type=="Paid by Me" else "",
                    "staff_designation":selected_employee.get("designation","") if payee_type=="Paid by Me" else "",
                    "staff_bank_name":bank.get("bank","") if payee_type=="Paid by Me" else "",
                    "staff_bank_branch":bank.get("branch","") if payee_type=="Paid by Me" else "",
                    "staff_account":bank.get("account","") if payee_type=="Paid by Me" else "",
                    "staff_ifsc":bank.get("ifsc","") if payee_type=="Paid by Me" else "",
                    "created_at":datetime.now().isoformat(timespec="seconds")}
                payments.append(entry)
                alloc["actual_expenditure"]=float(alloc.get("actual_expenditure",0) or 0)+float(amount)
                alloc["available_limit"]=max(0.0,float(alloc.get("total_limit",0) or 0)-float(alloc.get("actual_expenditure",0) or 0)-float(alloc.get("block_amount",0) or 0))
                data["payments"]=payments; data["allocation_rows"]=rows; _save(path,data)
                st.success("भुगतान प्रविष्टि सुरक्षित हुई और उपलब्ध सीमा अपडेट हो गई।"); st.rerun()

    st.markdown("### ४. दर्ज भुगतान एवं रिपोर्ट")
    if payments:
        pdfdf=pd.DataFrame(payments)
        # PDF-2/payment sanction register includes every transaction, including Paid by Me rows.
        view_cols=["bill","bill_date","payment_type","vendor","payee_bank_name","payee_account","payee_ifsc","purpose","amount","order_no"]
        cols=[c for c in view_cols if c in pdfdf.columns]
        st.dataframe(pdfdf[cols].rename(columns={"bill":"Bill/Voucher","bill_date":"Date","payment_type":"Payment Type","vendor":"Payee","payee_bank_name":"Bank","payee_account":"Account","payee_ifsc":"IFSC","purpose":"Purpose","amount":"Amount ₹","order_no":"Order No."}),use_container_width=True,hide_index=True)
        out=io.BytesIO()
        with pd.ExcelWriter(out,engine="openpyxl") as writer:
            # Same transaction population as PDF-2: no Paid by Me row is excluded.
            pdfdf.to_excel(writer,index=False,sheet_name="PDF-2 Payment Sanction")
            paid_df=pdfdf[pdfdf.get("payment_type",pd.Series(index=pdfdf.index,dtype=str)).eq("Paid by Me")]
            if not paid_df.empty:
                for n,(_,rec) in enumerate(paid_df.iterrows(),start=1):
                    pd.DataFrame([rec]).to_excel(writer,index=False,sheet_name=f"Paid by Me {n}"[:31])
            direct_df=pdfdf[~pdfdf.get("payment_type",pd.Series(index=pdfdf.index,dtype=str)).eq("Paid by Me")]
            direct_df.to_excel(writer,index=False,sheet_name="Direct Vendor Beneficiary")
            pd.DataFrame(rows).to_excel(writer,index=False,sheet_name="Budget Allocation")
        st.download_button("📊 PDF-2 एवं Paid by Me के अनुरूप Excel डाउनलोड करें",out.getvalue(),file_name="SNA_SPARSHP_Payment_Register.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.info("PDF-2 की सूची में सभी भुगतान प्रविष्टियाँ सम्मिलित हैं। प्रत्येक Paid by Me प्रविष्टि Excel में अलग शीट पर भी दी गई है। इस अपडेट में आधिकारिक PDF-2/PDF-3 टेम्पलेट पर PDF फाइल बनाना अभी शामिल नहीं है।")
    else: st.info("अभी कोई भुगतान प्रविष्टि दर्ज नहीं है।")
    st.caption("ध्यान दें: इमेज में जिन आवंटन प्रविष्टियों की सीमा 0 दिखाई गई थी, उन्हें 0 ही रखा गया है। वास्तविक अपडेटेड आवंटन CSV से आयात करें।")
