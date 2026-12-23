# -*- coding: utf-8 -*-
"""SNA SPARSH-only payment workflow. CNA and shared Master Data are not modified."""
from pathlib import Path
from datetime import date, datetime
import json, io, html
import pandas as pd
import streamlit as st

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
]


def _store_path(username):
    return Path("output") / "user_data" / str(username).strip().lower() / "sna_sparsh_data.json"


def _load(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data=json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data,dict):
                data.setdefault("office", {})
                data.setdefault("allocation_rows", SEED_ROWS)
                data.setdefault("payments", [])
                data.setdefault("component_master", [])
                return data
        except Exception:
            pass
    data={"schema_version":2,"allocation_rows":SEED_ROWS,"payments":[],
          "component_master":[],"office":{"name":"राजकीय उच्च माध्यमिक विद्यालय, रोजड़ी","agency_code":"RJJP00020098","financial_year":"2026-27"}}
    _save(path,data)
    return data


def _save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(path)


def _num(value):
    try: return round(float(value or 0),2)
    except (TypeError,ValueError): return 0.0


def _balance(row):
    return round(_num(row.get("total_limit"))-_num(row.get("block_amount"))-_num(row.get("actual_expenditure")),2)


def _master_rows(service, master_name):
    master=service.get_master_by_name(master_name)
    if not master or master.get("status","active")!="active": return []
    return service.get_rows(master["master_id"],active_only=True)


def _value(row,*aliases):
    norm=lambda x:" ".join(str(x or "").strip().lower().replace("_"," ").split())
    lookup={norm(k):v for k,v in (row or {}).items()}
    for alias in aliases:
        if norm(alias) in lookup and str(lookup[norm(alias)] or "").strip():
            return lookup[norm(alias)]
    return ""


def _catalog(rows, kind):
    result=[]
    for row in rows:
        if kind=="school":
            name=_value(row,"School Name","विद्यालय का नाम","School")
        elif kind=="vendor":
            name=_value(row,"Vendor Name","Firm Name","Supplier Name","वेंडर का नाम","फर्म का नाम")
        elif kind=="beneficiary":
            name=_value(row,"Beneficiary Name","Name","लाभार्थी का नाम","बेनिफिशियरी का नाम")
        else:
            name=_value(row,"Employee Name","कर्मचारी का नाम","Staff Name")
        if not name: continue
        result.append({
            "name":str(name), "record_id":row.get("_record_id",""),
            "bank":_value(row,"Bank Name","Bank","बैंक का नाम","बैंक"),
            "branch":_value(row,"Bank Branch","Branch","Branch Name","बैंक शाखा","शाखा"),
            "account":_value(row,"Account Number","Account No","Bank Account Number","खाता संख्या","खाता नंबर"),
            "ifsc":_value(row,"IFSC","IFSC Code","आईएफएससी","आईएफएससी कोड"),
            "employee_id":_value(row,"Employee ID","Employee Code","कार्मिक आईडी"),
            "designation":_value(row,"Designation","पदनाम","पद"),
        })
    return result


def _bank_box(title, record, key):
    with st.container(border=True):
        st.caption(title)
        a,b=st.columns(2)
        a.text_input("बैंक",str(record.get("bank", "") or "उपलब्ध नहीं"),disabled=True,key=f"{key}_bank")
        b.text_input("शाखा",str(record.get("branch", "") or "उपलब्ध नहीं"),disabled=True,key=f"{key}_branch")
        c,d=st.columns(2)
        c.text_input("खाता संख्या",str(record.get("account", "") or "उपलब्ध नहीं"),disabled=True,key=f"{key}_account")
        d.text_input("IFSC",str(record.get("ifsc", "") or "उपलब्ध नहीं"),disabled=True,key=f"{key}_ifsc")


def render(context):
    st.markdown("<div class='main-header' style='padding:14px;margin-bottom:14px'><h2 style='color:#f4d03f;margin:0'>SNA SPARSH भुगतान प्रबंधन पोर्टल</h2><p style='color:#aed6f1;margin:4px 0 0'>कार्यालय • Fund Allocation • Component/Sub-Component • Payment Sanction</p></div>",unsafe_allow_html=True)
    if st.button("⬅ मुख्य डैशबोर्ड पर वापस जाएँ",key="back_dashboard_sna_sparsh"):
        st.query_params["page"]="dashboard"; st.rerun()
    username=str(st.session_state.get("logged_username") or "").strip().lower()
    if not username:
        st.error("लॉगिन उपयोगकर्ता उपलब्ध नहीं है।"); return
    path=_store_path(username); data=_load(path)
    rows=data["allocation_rows"]; payments=data["payments"]; office=data["office"]
    try:
        from master_data_service import get_service
        service=get_service(username)
        schools=_catalog(_master_rows(service,"School Master Data"),"school")
        vendors=_catalog(_master_rows(service,"Vendor Master Data"),"vendor")
        beneficiaries=_catalog(_master_rows(service,"Beneficiary Master Data"),"beneficiary")
        employees=_catalog(_master_rows(service,"Employee Master Data"),"employee")
    except Exception as exc:
        st.error(f"Master Data पढ़ने में समस्या: {exc}"); return

    with st.expander("१. कार्यालय एवं वित्तीय वर्ष",expanded=True):
        c1,c2,c3=st.columns([2,2,1])
        office["name"]=c1.text_input("मुख्य कार्यालय / Head Office का नाम *",office.get("name",""),key="sna_office_name")
        office["agency_code"]=c2.text_input("Agency Code *",office.get("agency_code","RJJP00020098"),key="sna_agency_code")
        office["financial_year"]=c3.selectbox("वित्तीय वर्ष",["2026-27","2027-28","2025-26"],index=["2026-27","2027-28","2025-26"].index(office.get("financial_year","2026-27")) if office.get("financial_year") in ["2026-27","2027-28","2025-26"] else 0,key="sna_fy")
        if st.button("कार्यालय विवरण सुरक्षित करें",key="sna_save_office"):
            if not office["name"].strip() or not office["agency_code"].strip(): st.error("कार्यालय का नाम और Agency Code अनिवार्य हैं।")
            else: data["office"]=office; _save(path,data); st.success("कार्यालय विवरण सुरक्षित हुआ।")

    with st.expander("२. Fund Allocation / बजट आवंटन",expanded=False):
        if rows:
            view=[]
            for r in rows:
                r["available_limit"]=_balance(r)
                view.append({"स्तर":r.get("level"),"Budget Head":r.get("budget_head"),"Object Head":r.get("object_head"),"Component":r.get("component"),"Sub-Component":r.get("sub_component"),"कुल आवंटन ₹":_num(r.get("total_limit")),"Blocked ₹":_num(r.get("block_amount")),"Actual Expenditure ₹":_num(r.get("actual_expenditure")),"Available Balance ₹":r["available_limit"]})
            st.dataframe(pd.DataFrame(view),use_container_width=True,hide_index=True)
            labels=[f"{i+1}. {r.get('component','')} / {r.get('sub_component','')} | BH {r.get('budget_head','')}" for i,r in enumerate(rows)]
            idx=st.selectbox("आवंटन रिकॉर्ड चुनें",range(len(rows)),format_func=lambda i:labels[i],key="sna_alloc_edit_idx")
            target=rows[idx]
            e1,e2,e3=st.columns(3)
            total=e1.number_input("संशोधित कुल आवंटन ₹",min_value=0.0,value=_num(target.get("total_limit")),step=500.0,key=f"sna_total_{idx}")
            blocked=e2.number_input("Blocked / Reserved राशि ₹",min_value=0.0,value=_num(target.get("block_amount")),step=100.0,key=f"sna_block_{idx}")
            spent=e3.number_input("Actual Expenditure ₹",min_value=0.0,value=_num(target.get("actual_expenditure")),step=100.0,key=f"sna_spent_{idx}")
            st.metric("संशोधन के बाद उपलब्ध राशि",f"₹ {_balance({'total_limit':total,'block_amount':blocked,'actual_expenditure':spent}):,.2f}")
            if st.button("चयनित आवंटन संशोधन सुरक्षित करें",key="sna_save_alloc"):
                old={k:_num(target.get(k)) for k in ("total_limit","block_amount","actual_expenditure")}
                target.update(total_limit=total,block_amount=blocked,actual_expenditure=spent,available_limit=_balance({"total_limit":total,"block_amount":blocked,"actual_expenditure":spent}))
                target.setdefault("revision_history",[]).append({"date":datetime.now().isoformat(timespec="seconds"),"old":old,"new":{"total_limit":total,"block_amount":blocked,"actual_expenditure":spent},"operator":username})
                data["allocation_rows"]=rows; _save(path,data); st.success("Fund Allocation अपडेट हो गया।"); st.rerun()
        else: st.info("कोई आवंटन रिकॉर्ड उपलब्ध नहीं है।")

    with st.expander("३. SNA Component / Sub-Component Master",expanded=False):
        cm=data.setdefault("component_master",[])
        with st.form("sna_component_master_form"):
            a,b,c=st.columns([1,2,2])
            level=a.selectbox("विद्यालय स्तर",["SEC","ELE"],format_func=lambda x:"Secondary" if x=="SEC" else "Elementary")
            component=b.text_input("मुख्य Component")
            sub=b.text_input("Sub-Component")
            budget=c.text_input("Budget Head")
            obj=c.text_input("Object Head",value="12")
            add=st.form_submit_button("Component / Sub-Component जोड़ें")
        if add:
            if not component.strip() or not sub.strip(): st.error("Component और Sub-Component दोनों आवश्यक हैं।")
            elif any(x.get("level")==level and x.get("component","").casefold()==component.strip().casefold() and x.get("sub_component","").casefold()==sub.strip().casefold() for x in cm): st.warning("यह जोड़ी पहले से मौजूद है।")
            else:
                cm.append({"level":level,"component":component.strip(),"sub_component":sub.strip(),"budget_head":budget.strip(),"object_head":obj.strip()}); data["component_master"]=cm; _save(path,data); st.success("SNA Component Master में रिकॉर्ड जुड़ गया।"); st.rerun()
        if cm:
            st.dataframe(pd.DataFrame(cm),use_container_width=True,hide_index=True)
            remove_idx=st.selectbox("हटाने के लिए रिकॉर्ड चुनें",range(len(cm)),format_func=lambda i:f"{cm[i]['component']} / {cm[i]['sub_component']}",key="sna_cm_remove")
            if st.button("चयनित Component जोड़ी हटाएँ",key="sna_cm_delete"):
                cm.pop(remove_idx); data["component_master"]=cm; _save(path,data); st.rerun()

    st.markdown("### ४. नया भुगतान दर्ज करें")
    if not schools: st.warning("School Master Data में विद्यालय नहीं हैं। पहले मौजूदा Master Data में विद्यालय जोड़ें।")
    if not rows: st.warning("Fund Allocation उपलब्ध नहीं है।")
    if schools and rows:
        level=st.radio("विद्यालय स्तर",["SEC","ELE"],horizontal=True,format_func=lambda x:"Secondary" if x=="SEC" else "Elementary",key="sna_school_level")
        school_opts=[s for s in schools]
        school_idx=st.selectbox("विद्यालय चुनें *",range(len(school_opts)),format_func=lambda i:school_opts[i]["name"],key="sna_school_select")
        school=school_opts[school_idx]
        eligible=[r for r in rows if str(r.get("level","SEC")).upper()==level]
        if not eligible: st.warning("चयनित स्तर के लिए आवंटन उपलब्ध नहीं है।")
        else:
            components=sorted(set(r.get("component","") for r in eligible if r.get("component")))
            master_components=sorted(set(x.get("component","") for x in data.get("component_master",[]) if x.get("level")==level and x.get("component")))
            options=sorted(set(components+master_components))
            comp=st.selectbox("Component",options,key=f"sna_pay_component_{level}")
            subrows=[r for r in eligible if r.get("component")==comp]
            submaster=[x for x in data.get("component_master",[]) if x.get("level")==level and x.get("component")==comp]
            sublabels=[f"{r.get('sub_component','')} | BH {r.get('budget_head','')} | उपलब्ध ₹{_balance(r):,.2f}" for r in subrows]
            if subrows:
                subidx=st.selectbox("Sub-Component",range(len(subrows)),format_func=lambda i:sublabels[i],key=f"sna_pay_sub_{level}_{comp}")
                allocation=subrows[subidx]
                st.metric("उपलब्ध बजट",f"₹ {_balance(allocation):,.2f}")
            else:
                allocation={"component":comp,"sub_component":submaster[0].get("sub_component","") if submaster else "","budget_head":submaster[0].get("budget_head","") if submaster else "","object_head":submaster[0].get("object_head","12") if submaster else "12","level":level,"total_limit":0,"actual_expenditure":0,"block_amount":0}
                if submaster:
                    subname=st.selectbox("Sub-Component",[x.get("sub_component","") for x in submaster],key=f"sna_new_sub_{level}_{comp}")
                    allocation["sub_component"]=subname
                st.info("इस Component के लिए Fund Allocation रिकॉर्ड उपलब्ध नहीं है; भुगतान तभी दर्ज होगा जब आवंटन उपलब्ध हो।")
            paytype=st.radio("भुगतान का प्रकार",["Vendor को सीधे भुगतान","Vendor Paid by Me","Beneficiary को सीधे भुगतान"],horizontal=True,key="sna_payment_type")
            payee={}
            if paytype in ("Vendor को सीधे भुगतान","Vendor Paid by Me"):
                catalog=vendors
                if not catalog: st.error("Vendor Master Data में रिकॉर्ड उपलब्ध नहीं हैं।")
                else:
                    vi=st.selectbox("Vendor / Firm चुनें",range(len(catalog)),format_func=lambda i:catalog[i]["name"],key="sna_vendor_select")
                    payee=catalog[vi]
                    if paytype=="Vendor को सीधे भुगतान": _bank_box("Vendor के बैंक विवरण (Master Data)",payee,"sna_vendor_bank")
            elif beneficiaries:
                bi=st.selectbox("Beneficiary चुनें",range(len(beneficiaries)),format_func=lambda i:beneficiaries[i]["name"],key="sna_beneficiary_select")
                payee=beneficiaries[bi]; _bank_box("Beneficiary के बैंक विवरण (Master Data)",payee,"sna_benef_bank")
            else: st.error("Beneficiary Master Data में रिकॉर्ड उपलब्ध नहीं हैं।")
            employee={}
            if paytype=="Vendor Paid by Me":
                if employees:
                    ei=st.selectbox("भुगतान प्राप्त करने वाला कर्मचारी चुनें",range(len(employees)),format_func=lambda i:f"{employees[i]['name']} | {employees[i].get('employee_id','')}",key="sna_employee_select")
                    employee=employees[ei]; _bank_box("कर्मचारी के बैंक विवरण (Master Data)",employee,"sna_employee_bank")
                else: st.error("Employee Master Data में कर्मचारी उपलब्ध नहीं हैं।")
            with st.form("sna_payment_entry_form"):
                f1,f2,f3=st.columns(3)
                bill=f1.text_input("बिल / इनवॉइस संख्या *")
                bill_date=f2.date_input("बिल दिनांक",value=date.today())
                amount=f3.number_input("बिल राशि ₹",min_value=0.0,step=100.0)
                g1,g2,g3=st.columns(3)
                purpose=g1.text_input("कार्य / सामग्री का विवरण")
                sanction_no=g2.text_input("स्वीकृति आदेश क्रमांक")
                sanction_date=g3.date_input("स्वीकृति आदेश दिनांक",value=date.today())
                tds_auto=round(amount*0.02,2) if amount>30000 else 0.0
                tds=st.number_input("IT TDS ₹ (बिल > ₹30,000 पर 2% प्रस्तावित)",min_value=0.0,value=tds_auto,step=10.0)
                submitted=st.form_submit_button("भुगतान प्रविष्टि सुरक्षित करें",use_container_width=True)
            if submitted:
                avail=_balance(allocation)
                if not payee: st.error("Vendor / Beneficiary चुनना आवश्यक है।")
                elif paytype=="Vendor Paid by Me" and not employee: st.error("Paid by Me के लिए कर्मचारी चुनना आवश्यक है।")
                elif not bill.strip(): st.error("बिल संख्या आवश्यक है।")
                elif amount<=0: st.error("राशि शून्य से अधिक होनी चाहिए।")
                elif amount>avail: st.error(f"अपर्याप्त उपलब्ध राशि। उपलब्ध ₹{avail:,.2f} है।")
                else:
                    entry={"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"school":school["name"],"level":level,"budget_head":allocation.get("budget_head",""),"object_head":allocation.get("object_head",""),"component":comp,"sub_component":allocation.get("sub_component",""),"bill":bill.strip(),"bill_date":bill_date.isoformat(),"amount":_num(amount),"tds":_num(tds),"net_payable":round(_num(amount)-_num(tds),2),"vendor":payee["name"],"vendor_bank":payee.get("bank",""),"vendor_branch":payee.get("branch",""),"vendor_account":payee.get("account",""),"vendor_ifsc":payee.get("ifsc",""),"purpose":purpose.strip(),"sanction_no":sanction_no.strip(),"sanction_date":sanction_date.isoformat(),"payment_type":paytype,"employee":employee.get("name","") if employee else "","employee_bank":employee.get("bank","") if employee else "","employee_branch":employee.get("branch","") if employee else "","employee_account":employee.get("account","") if employee else "","employee_ifsc":employee.get("ifsc","") if employee else "","created_at":datetime.now().isoformat(timespec="seconds")}
                    payments.append(entry)
                    for r in rows:
                        if r is allocation:
                            r["actual_expenditure"]=_num(r.get("actual_expenditure"))+_num(amount); r["available_limit"]=_balance(r); break
                    data.update(payments=payments,allocation_rows=rows); _save(path,data); st.success("भुगतान प्रविष्टि सुरक्षित हुई।"); st.rerun()

    st.markdown("### ५. दर्ज भुगतान / संशोधन / रिपोर्ट")
    if payments:
        display=[]
        for i,pay in enumerate(payments):
            display.append({"चयन":False,"क्रम":i+1,"विद्यालय":pay.get("school",""),"प्रकार":pay.get("payment_type",""),"Vendor/लाभार्थी":pay.get("vendor",""),"बिल संख्या":pay.get("bill",""),"बिल दिनांक":pay.get("bill_date",""),"राशि ₹":pay.get("amount",0),"स्वीकृति आदेश":pay.get("sanction_no","")})
        st.dataframe(pd.DataFrame(display).drop(columns=["चयन"]),use_container_width=True,hide_index=True)
        ids=[p.get("id") for p in payments]
        edit_id=st.selectbox("संशोधन / हटाने के लिए भुगतान चुनें",ids,format_func=lambda x:next((f"{p.get('school','')} | {p.get('vendor','')} | {p.get('bill','')}" for p in payments if p.get('id')==x),x),key="sna_edit_payment_id")
        selected=next((p for p in payments if p.get("id")==edit_id),{})
        with st.expander("चयनित भुगतान का विवरण",expanded=False):
            st.json(selected)
            if st.button("चयनित भुगतान हटाएँ",key="sna_delete_payment"):
                if selected:
                    payments[:]=[p for p in payments if p.get("id")!=edit_id]
                    for r in rows:
                        if r.get("component")==selected.get("component") and r.get("sub_component")==selected.get("sub_component") and r.get("level")==selected.get("level"):
                            r["actual_expenditure"]=max(0,_num(r.get("actual_expenditure"))-_num(selected.get("amount"))); r["available_limit"]=_balance(r); break
                    data.update(payments=payments,allocation_rows=rows); _save(path,data); st.success("भुगतान हटाया गया और आवंटन व्यय समायोजित किया गया।"); st.rerun()
        xbuf=io.BytesIO()
        with pd.ExcelWriter(xbuf,engine="openpyxl") as writer:
            pd.DataFrame(payments).to_excel(writer,index=False,sheet_name="Payment Sanction")
            pd.DataFrame(rows).to_excel(writer,index=False,sheet_name="Fund Allocation")
            paid=[p for p in payments if p.get("payment_type")=="Vendor Paid by Me"]
            if paid: pd.DataFrame(paid).to_excel(writer,index=False,sheet_name="Paid by Me Adjustment")
        st.download_button("Excel भुगतान रिपोर्ट डाउनलोड करें",xbuf.getvalue(),file_name="SNA_SPARSHP_Payment_Report.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.caption("यह समीक्षा संस्करण Excel रिपोर्ट देता है। आधिकारिक PDF-2/3/4 के मूल नमूने से सटीक मिलान अगली समीक्षा में अलग से पूरा किया जाना है।")
    else:
        st.info("अभी कोई भुगतान प्रविष्टि दर्ज नहीं है।")
