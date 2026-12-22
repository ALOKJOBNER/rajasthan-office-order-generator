# -*- coding: utf-8 -*-
"""SNA SPARSH payment workflow. Uses a separate per-user JSON store; does not mutate Master Data."""
from pathlib import Path
from datetime import date, datetime
import json, io, re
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
    safe_user = re.sub(r"[^a-zA-Z0-9_.-]", "_", str(username).strip().lower())
    return Path("output") / "user_data" / safe_user / "sna_sparsh_data.json"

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
    st.markdown("### २. बजट आवंटन एवं उपलब्ध सीमा")
    if rows:
        df=pd.DataFrame(rows)
        show=df[["level","budget_head","object_head","component","sub_component","total_limit","actual_expenditure","block_amount","available_limit","validity"]].rename(columns={"level":"स्तर","budget_head":"Budget Head","object_head":"Object Head","component":"Component","sub_component":"Sub-component","total_limit":"Total Limit ₹","actual_expenditure":"Actual Expenditure ₹","block_amount":"Block Amount ₹","available_limit":"Available Limit ₹","validity":"Validity"})
        st.dataframe(show,use_container_width=True,hide_index=True)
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
        with st.form("sparsh_payment_form"):
            x1,x2,x3=st.columns(3)
            with x1: bill=st.text_input("बिल / वाउचर संख्या")
            with x2: bill_date=st.date_input("बिल दिनांक",value=date.today())
            with x3: amount=st.number_input("भुगतान राशि ₹",min_value=0.0,max_value=10000000.0,step=100.0)
            x4,x5=st.columns(2)
            with x4: vendor=st.text_input("Vendor / लाभार्थी का नाम")
            with x5: purpose=st.text_input("भुगतान का विवरण / प्रयोजन")
            order_no=st.text_input("स्वीकृति आदेश क्रमांक")
            submitted=st.form_submit_button("भुगतान प्रविष्टि सुरक्षित करें",use_container_width=True)
        if submitted:
            if not bill.strip() or not vendor.strip() or not purpose.strip(): st.error("बिल संख्या, प्राप्तकर्ता और प्रयोजन भरना आवश्यक है।")
            elif amount<=0: st.error("भुगतान राशि शून्य से अधिक होनी चाहिए।")
            elif amount>available: st.error(f"अपर्याप्त बजट! उपलब्ध ₹{available:,.2f} है; भुगतान राशि इससे अधिक नहीं हो सकती।")
            else:
                entry={"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"level":level,"budget_head":alloc.get("budget_head"),"object_head":alloc.get("object_head"),"component":comp,"sub_component":alloc.get("sub_component"),"bill":bill.strip(),"bill_date":bill_date.isoformat(),"amount":round(float(amount),2),"vendor":vendor.strip(),"purpose":purpose.strip(),"order_no":order_no.strip(),"created_at":datetime.now().isoformat(timespec="seconds")}
                payments.append(entry); alloc["actual_expenditure"]=float(alloc.get("actual_expenditure",0) or 0)+float(amount); alloc["available_limit"]=max(0.0,available-float(amount)); data["payments"]=payments; data["allocation_rows"]=rows; _save(path,data); st.success("भुगतान प्रविष्टि सुरक्षित हुई और उपलब्ध सीमा अपडेट हो गई।"); st.rerun()
    st.markdown("### ४. दर्ज भुगतान एवं रिपोर्ट")
    if payments:
        pdfdf=pd.DataFrame(payments)
        cols=[c for c in ["bill","bill_date","level","budget_head","component","sub_component","vendor","purpose","amount","order_no"] if c in pdfdf.columns]
        st.dataframe(pdfdf[cols],use_container_width=True,hide_index=True)
        out=io.BytesIO()
        with pd.ExcelWriter(out,engine="openpyxl") as writer:
            pd.DataFrame(payments).to_excel(writer,index=False,sheet_name="SNA SPARSH Payments")
            pd.DataFrame(rows).to_excel(writer,index=False,sheet_name="Budget Allocation")
        st.download_button("📊 भुगतान एवं आवंटन Excel डाउनलोड करें",out.getvalue(),file_name="SNA_SPARSHP_Payment_Register.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else: st.info("अभी कोई भुगतान प्रविष्टि दर्ज नहीं है।")
    st.caption("ध्यान दें: इमेज में जिन आवंटन प्रविष्टियों की सीमा 0 दिखाई गई थी, उन्हें 0 ही रखा गया है। वास्तविक अपडेटेड आवंटन CSV से आयात करें।")
