# -*- coding: utf-8 -*-
"""SNA SPARSH workflow. Reads existing user Master Data; keeps CNA and legacy data untouched."""
from pathlib import Path
from datetime import date, datetime
from html import escape
import json, re, io
import pandas as pd
import streamlit as st

AGENCY = {"agency_code":"RJJP00020098","office_id":"8925","parent_agency_code":"RJJP00020098",
          "agency_name":"GOVT. SENIOR SECONDARY SCHOOL ROJADI"}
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
    safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", str(username).strip().lower())
    return Path("output") / "user_data" / safe / "sna_sparsh_data.json"

def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

def _load(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            obj=json.loads(path.read_text(encoding="utf-8"))
            if isinstance(obj,dict):
                obj.setdefault("allocation_rows", SEED_ROWS)
                obj.setdefault("payments", [])
                obj.setdefault("office", {})
                obj.setdefault("agency", AGENCY.copy())
                return obj
        except Exception:
            st.error("SNA SPARSH डेटा फाइल पढ़ने में त्रुटि है। मूल फाइल सुरक्षित रखी गई है; कृपया बैकअप जाँचें।")
            return {"allocation_rows":[], "payments":[], "office":{}, "agency":AGENCY.copy()}
    obj={"schema_version":2,"allocation_rows":SEED_ROWS,"payments":[],"office":{"name":"राजकीय उच्च माध्यमिक विद्यालय, रोजड़ी","district":"जयपुर","financial_year":"2026-27"},"agency":AGENCY.copy()}
    _save(path,obj)
    return obj

def _norm(v):
    return " ".join(str(v or "").strip().casefold().split())

def _master_records(username):
    from master_data_service import get_service
    svc=get_service(username)
    def rows(master_name):
        m=svc.get_master_by_name(master_name)
        if not m or m.get("status","active")!="active": return [], None
        return svc.get_rows(m["master_id"],active_only=True) or [], m
    vr, vm=rows("Vendor Master Data")
    br, bm=rows("Beneficiary Master Data")
    sr, sm=rows("Employee Master Data")
    def first(row,*keys):
        d={_norm(k):v for k,v in row.items() if not str(k).startswith("_")}
        for k in keys:
            if _norm(k) in d: return str(d[_norm(k)] or "").strip()
        return ""
    def maprows(raw,kind):
        out=[]
        for r in raw:
            if kind=="vendor": name=first(r,"Vendor Name","Vendor","वेंडर का नाम","Name")
            elif kind=="beneficiary": name=first(r,"Beneficiary Name","Name","बेनिफिशियरी का नाम")
            else: name=first(r,"Employee Name","Name","कर्मचारी का नाम","Staff Name")
            if not name: continue
            out.append({"name":name,"bank":first(r,"Bank Name","Bank","बैंक"),
                "branch":first(r,"Branch","Branch Name","बैंक शाखा"),
                "account":first(r,"Account Number","Account No","Account","खाता संख्या"),
                "ifsc":first(r,"IFSC","IFSC Code","आईएफएससी"),
                "employee_id":first(r,"Employee ID","Employee Code","कार्मिक आईडी"),
                "designation":first(r,"Designation","पदनाम"),"_record_id":r.get("_record_id","")})
        return out
    return svc, maprows(vr,"vendor"), maprows(br,"beneficiary"), maprows(sr,"staff"), vm,bm,sm

def _add_master_record(svc, master, kind, vals):
    if not master: raise ValueError(f"{kind} Master उपलब्ध नहीं है। पहले Master Data में इसकी संरचना बनाएँ।")
    fields=svc.get_field_definitions(master["master_id"],active_only=True)
    aliases={
      "name":["Vendor Name","Vendor","Beneficiary Name","Name","वेंडर का नाम","बेनिफिशियरी का नाम"],
      "bank":["Bank Name","Bank","बैंक"],"branch":["Branch","Branch Name","बैंक शाखा"],
      "account":["Account Number","Account No","Account","खाता संख्या"],
      "ifsc":["IFSC","IFSC Code","आईएफएससी"],"mobile":["Mobile","Mobile Number","मोबाइल नंबर"],
      "gst":["GSTIN","GSTIN/PAN","PAN"]
    }
    data={}
    for f in fields:
        fn=f.get("field_name","")
        k=next((k for k,als in aliases.items() if _norm(fn) in {_norm(a) for a in als}),None)
        if k and vals.get(k) is not None: data[f["field_id"]]=vals[k]
        elif f.get("required"): data[f["field_id"]]=""
    svc.store.add_record(master["master_id"],data)

def _money(n):
    return f"{float(n or 0):,.2f}"

def _pdf_bytes(office, agency, fy, payment):
    """Create a printable A4 PDF based on the four-page user-supplied standard."""
    try:
        from weasyprint import HTML
    except Exception as e:
        raise RuntimeError("PDF बनाने के लिए WeasyPrint उपलब्ध नहीं है: "+str(e))
    def e(v): return escape(str(v or ""))
    date_text=e(payment.get("bill_date",""))
    recipient=e(payment.get("recipient",""))
    staff=e(payment.get("staff_name",""))
    category=e(payment.get("payment_category",""))
    amount=float(payment.get("amount",0) or 0)
    tds=amount*.02 if amount>30000 else 0
    net=amount-tds
    agency_line=f"Agency Code: {e(agency.get('agency_code'))} | Office ID (DDO): {e(agency.get('office_id'))} | Parent Agency Code: {e(agency.get('parent_agency_code'))}"
    css="""@page{size:A4;margin:15mm 14mm}body{font-family:'Noto Sans Devanagari','Mangal',sans-serif;font-size:10pt;color:#111}h2{text-align:center;font-size:15pt;margin:8px}h3{text-align:center;font-size:12pt;margin:10px}p{line-height:1.55}.agency{text-align:center;font-size:8pt;color:#444}.line{border-bottom:1px dotted #333;display:inline-block;min-width:150px}.tbl{width:100%;border-collapse:collapse;margin:10px 0}.tbl th,.tbl td{border:1px solid #333;padding:6px;vertical-align:top}.tbl th{background:#eee}.sign{margin-top:38px;display:flex;justify-content:space-between}.page{page-break-after:always}.page:last-child{page-break-after:auto}.small{font-size:9pt}"""
    header=f"<p>कार्यालय: {e(office.get('name'))}<br>पता: {e(office.get('address',''))} | ई-मेल / दूरभाष: {e(office.get('contact',''))}</p><p class='agency'>{agency_line}</p><p>क्रमांक: {e(payment.get('order_no'))} <span style='float:right'>दिनांक: {e(payment.get('order_date',date.today().isoformat()))}</span></p>"
    if payment.get("payment_category")=="Vendor":
        page2=header+f"""<h2>कार्यालय आदेश (भुगतान स्वीकृति)</h2><p>योजना / मद {e(payment.get('component'))} (घटक / Activity Code: {e(payment.get('sub_component'))}) के अंतर्गत SNA SPARSH पोर्टल से कुल राशि ₹{_money(amount)} के भुगतान की प्रशासनिक एवं वित्तीय स्वीकृति प्रदान की जाती है।</p>
        <table class='tbl'><tr><th>फर्म / आपूर्तिकर्ता</th><th>बिल संख्या व दिनांक</th><th>सामग्री / कार्य का विवरण</th><th>कुल बिल राशि</th><th>IT TDS @2%</th><th>शुद्ध देय राशि</th></tr><tr><td>{recipient}</td><td>{e(payment.get('bill'))}<br>{date_text}</td><td>{e(payment.get('purpose'))}</td><td>₹{_money(amount)}</td><td>₹{_money(tds)}</td><td>₹{_money(net)}</td></tr><tr><th colspan='3'>महायोग (Total)</th><th>₹{_money(amount)}</th><th>₹{_money(tds)}</th><th>₹{_money(net)}</th></tr></table>
        <p>प्रमाणन: व्यय वित्तीय वर्ष {e(fy)} में उपलब्ध बजट सीमा के अंतर्गत मद {e(payment.get('budget_head'))} से विकलनीय होगा। मूल बिल पर दुकानदार के हस्ताक्षर, क्रय समिति सत्यापन, Pass Order, Stock Entry एवं Paid & Cancel की कार्यवाही पूर्ण है।</p><div class='sign'><span>जांचकर्ता (लेखा शाखा)<br>हस्ताक्षर एवं दिनांक</span><span>आहरण एवं वितरण अधिकारी (DDO)<br>हस्ताक्षर एवं कार्यालय मोहर</span></div>"""
    else:
        page2=""
    page3=header+f"""<h2>समायोजन / 'Paid by Me' भुगतान स्वीकृति आदेश</h2><p>SNA SPARSH भुगतान प्रणाली के अंतर्गत निम्नांकित बिल का भुगतान संबंधित फर्म के अतिरिक्त अन्य कार्मिक अथवा अन्य राजकीय खाते में समायोजन किए जाने अथवा Paid by Me के माध्यम से पुनर्भरण हेतु स्वीकृत किया जाता है।</p>
    <table class='tbl'><tr><th>विवरण</th><th>प्रविष्टि</th></tr><tr><td>भुगतान श्रेणी</td><td>{category}</td></tr><tr><td>मूल फर्म / विभाग</td><td>{recipient}</td></tr><tr><td>बिल संख्या व दिनांक</td><td>{e(payment.get('bill'))} | {date_text}</td></tr><tr><td>कार्य / व्यय का विवरण</td><td>{e(payment.get('purpose'))}</td></tr><tr><td>बिल राशि</td><td>₹{_money(amount)}</td></tr><tr><td>भुगतान प्राप्तकर्ता</td><td>{staff or recipient} | पद: {e(payment.get('designation'))} | Employee ID: {e(payment.get('employee_id'))}</td></tr><tr><td>बैंक खाता विवरण</td><td>{e(payment.get('bank'))}, {e(payment.get('branch'))}<br>खाता संख्या: {e(payment.get('account'))} | IFSC: {e(payment.get('ifsc'))}</td></tr><tr><td>कारण</td><td>{e(payment.get('reason'))}</td></tr></table>
    <p>DDO प्रमाण-पत्र: उक्त व्यय राजकीय हित में वास्तविक रूप से किया गया है तथा मूल बिल पर संबंधित कार्मिक के Paid by Me हस्ताक्षर, क्रय समिति सत्यापन, Stock Entry, Pass Order एवं Paid & Cancel पूर्ण हैं। ₹3,000 की सीमा से संबंधित नियम लागू होंगे।</p><div class='sign'><span>संबंधित कार्मिक के हस्ताक्षर<br>{staff}</span><span>आहरण एवं वितरण अधिकारी (DDO)<br>हस्ताक्षर एवं कार्यालय मोहर</span></div>"""
    page4=header+f"""<h2>टेंडर / कोटेशन स्वीकृति एवं कार्य आदेश (Work Order)</h2><p>प्रेषिती: मैसर्स {recipient}</p><p>विषय: {e(payment.get('purpose'))} की आपूर्ति / कार्य संपादन हेतु स्वीकृति एवं कार्य आदेश।</p><table class='tbl'><tr><th>क्र.सं.</th><th>सामग्री / कार्य का विवरण</th><th>इकाई / मात्रा</th><th>स्वीकृत दर</th><th>कुल राशि</th></tr><tr><td>1</td><td>{e(payment.get('purpose'))}</td><td>1</td><td>₹{_money(amount)}</td><td>₹{_money(amount)}</td></tr></table><p>आपूर्ति गुणवत्ता एवं निर्धारित मानकों के अनुरूप होनी चाहिए। भुगतान क्रय समिति सत्यापन व स्टॉक प्रविष्टि उपरांत SNA SPARSH पोर्टल से किया जाएगा।</p><div class='sign'><span>क्रय समिति अनुमोदन</span><span>आहरण एवं वितरण अधिकारी (DDO)<br>हस्ताक्षर एवं कार्यालय मोहर</span></div>"""
    page1=header+"<h2>SNA SPARSH से भुगतान हेतु आवश्यक दस्तावेज एवं प्रक्रिया</h2><p>अनिवार्य संलग्नक: मूल बिल/Invoice, भुगतान स्वीकृति, टेंडर/कोटेशन होने पर Work Order तथा अन्य कार्मिक/राजकीय खाते में भुगतान होने पर Adjustment Sanction। लागू दस्तावेजों की एकल PDF 4 MB से कम रखें।</p><p>महत्वपूर्ण नियम: मूल बिल पर दुकानदार के हस्ताक्षर, राशि अंकों एवं शब्दों में, क्रय समिति हस्ताक्षर, Pass Order, Stock Entry, Paid & Cancel आवश्यक हैं। Paid by Me बिजली/पानी बिलों हेतु; अपरिहार्य स्थिति में DDO की स्वीकृति से अधिकतम ₹3,000 तक। ₹30,000 से अधिक बिल पर 2% IT TDS लागू।</p><p>अपलोड-पूर्व जाँच: मूल बिल सत्यापन, DDO भुगतान स्वीकृति, आवश्यक Work Order/Adjustment Sanction, TDS जाँच तथा PDF आकार 4 MB से कम।</p>"
    html=f"<html><head><meta charset='utf-8'><style>{css}</style></head><body><section class='page'>{page1}</section><section class='page'>{page2 or header+'<h2>भुगतान विवरण</h2><p>Vendor भुगतान का विवरण पृष्ठ 2 के कार्यालय आदेश में है।</p>'}</section><section class='page'>{page3}</section><section>{page4}</section></body></html>"
    return HTML(string=html,base_url=str(Path.cwd())).write_pdf()

def render(context):
    st.markdown("<div class='main-header' style='padding:14px;margin-bottom:14px'><h2 style='color:#f4d03f;margin:0'>SNA SPARSH भुगतान प्रबंधन पोर्टल</h2></div>",unsafe_allow_html=True)
    if st.button("⬅ मुख्य डैशबोर्ड पर वापस जाएँ",key="back_dashboard_sna_sparsh"):
        st.query_params["page"]="dashboard"; st.rerun()
    username=str(st.session_state.get("logged_username") or "").strip().lower()
    if not username: st.error("लॉगिन उपयोगकर्ता उपलब्ध नहीं है।"); return
    try: svc,vendors,beneficiaries,staff,v_master,b_master,s_master=_master_records(username)
    except Exception as ex: st.error(f"Master Data पढ़ने में समस्या: {ex}"); return
    path=_store_path(username); data=_load(path); rows=data["allocation_rows"]; payments=data["payments"]
    office=data["office"]; agency=data.get("agency",AGENCY.copy())
    with st.expander("१. कार्यालय, Agency Code एवं वित्तीय वर्ष",expanded=True):
        c=st.columns(4)
        office["name"]=c[0].text_input("विद्यालय / कार्यालय",office.get("name",""),key="sp_office")
        office["district"]=c[1].text_input("जिला",office.get("district","जयपुर"),key="sp_district")
        office["financial_year"]=c[2].selectbox("वित्तीय वर्ष",["2026-27","2027-28","2025-26"],index=0,key="sp_fy")
        agency["agency_code"]=c[3].text_input("Agency Code",agency.get("agency_code",AGENCY["agency_code"]),key="sp_agency")
        c2=st.columns(3)
        agency["office_id"]=c2[0].text_input("Office ID (DDO)",agency.get("office_id","8925"),key="sp_officeid")
        agency["parent_agency_code"]=c2[1].text_input("Parent Agency Code",agency.get("parent_agency_code",AGENCY["parent_agency_code"]),key="sp_parent")
        agency["agency_name"]=c2[2].text_input("Agency Name",agency.get("agency_name",AGENCY["agency_name"]),key="sp_agencyname")
        if st.button("कार्यालय एवं Agency विवरण सुरक्षित करें",key="sp_save_office"):
            data.update(office=office,agency=agency); _save(path,data); st.success("विवरण सुरक्षित हुए।")
    st.markdown("### २. Budget Allocation देखना एवं Edit करना")
    if rows:
        df=pd.DataFrame(rows)
        edited=st.data_editor(df,use_container_width=True,hide_index=True,num_rows="fixed",key="sp_budget_editor",
            column_config={"total_limit":st.column_config.NumberColumn("Total Limit ₹",min_value=0),"actual_expenditure":st.column_config.NumberColumn("Actual Expenditure ₹",min_value=0),"block_amount":st.column_config.NumberColumn("Block Amount ₹",min_value=0),"available_limit":st.column_config.NumberColumn("Available Limit ₹",min_value=0)})
        if st.button("बजट संशोधन सुरक्षित करें",key="sp_save_budget"):
            newrows=edited.fillna("").to_dict("records")
            for r in newrows:
                r["available_limit"]=max(0,float(r.get("total_limit",0) or 0)-float(r.get("actual_expenditure",0) or 0)-float(r.get("block_amount",0) or 0))
            data["allocation_rows"]=newrows; _save(path,data); st.success("Budget Allocation अपडेट हुआ।"); st.rerun()
    st.markdown("### ३. Vendor / Beneficiary Master Data")
    party_type=st.radio("भुगतान किसको करना है?",["Vendor","Beneficiary"],horizontal=True,key="sp_party")
    if party_type=="Vendor":
        opts=["-- Vendor चुनें --"]+[x["name"] for x in vendors]
        chosen=st.selectbox("Vendor Master से चयन",opts,key="sp_vendor")
        current=next((x for x in vendors if x["name"]==chosen),{})
    else:
        opts=["-- Beneficiary चुनें --"]+[x["name"] for x in beneficiaries]
        chosen=st.selectbox("Beneficiary Master से चयन",opts,key="sp_beneficiary")
        current=next((x for x in beneficiaries if x["name"]==chosen),{})
    with st.expander("Master में रिकॉर्ड नहीं है? Main Screen से नया जोड़ें"):
        with st.form("sp_add_party"):
            n=st.text_input("नाम"); bank=st.text_input("बैंक का नाम"); branch=st.text_input("शाखा"); account=st.text_input("खाता संख्या"); ifsc=st.text_input("IFSC"); mobile=st.text_input("मोबाइल"); gst=st.text_input("GSTIN / PAN")
            add=st.form_submit_button("संबंधित Master Data में सेव करें")
        if add:
            try:
                _add_master_record(svc,v_master if party_type=="Vendor" else b_master,party_type,{"name":n,"bank":bank,"branch":branch,"account":account,"ifsc":ifsc,"mobile":mobile,"gst":gst})
                st.success(f"{party_type} रिकॉर्ड Master Data में सेव हो गया।"); st.rerun()
            except Exception as ex: st.error(f"रिकॉर्ड सेव नहीं हुआ: {ex}")
    if current:
        st.caption(f"बैंक: {current.get('bank','')} | शाखा: {current.get('branch','')} | खाता: {current.get('account','')} | IFSC: {current.get('ifsc','')}")
    st.markdown("### ४. भुगतान प्रविष्टि")
    level=st.radio("विद्यालय स्तर",["SEC","ELE"],horizontal=True,key="sp_level")
    eligible=[r for r in rows if str(r.get("level","SEC")).upper()==level]
    comps=sorted(set(str(r.get("component","")) for r in eligible if r.get("component")))
    if not comps: st.warning("इस स्तर के लिए Component उपलब्ध नहीं है।"); return
    comp=st.selectbox("Component",comps,key=f"sp_comp_{level}")
    subrows=[r for r in eligible if r.get("component")==comp]
    idx=st.selectbox("Sub-component / Budget Head",range(len(subrows)),format_func=lambda i:f"{subrows[i].get('sub_component')} | BH {subrows[i].get('budget_head')} | उपलब्ध ₹{float(subrows[i].get('available_limit',0) or 0):,.2f}",key=f"sp_sub_{level}_{comp}")
    alloc=subrows[idx]; available=float(alloc.get("available_limit",0) or 0); st.metric("उपलब्ध बजट",f"₹ {available:,.2f}")
    with st.form("sp_payment_form"):
        bill=st.text_input("बिल / Invoice संख्या"); bill_date=st.date_input("बिल दिनांक",value=date.today()); amount=st.number_input("भुगतान राशि ₹",min_value=0.0,step=100.0)
        purpose=st.text_input("कार्य / सामग्री / व्यय का विवरण"); order_no=st.text_input("स्वीकृति आदेश क्रमांक")
        pay_mode=st.radio("भुगतान का प्रकार",["सीधे Vendor / Beneficiary को","Vendor का बिल Paid by Me (कर्मचारी को पुनर्भरण)"],horizontal=False)
        staffname=st.selectbox("Paid by Me करने वाले कर्मचारी",["-- कर्मचारी चुनें --"]+[x["name"] for x in staff],disabled=pay_mode.startswith("सीधे"),key="sp_staff")
        reason=st.text_area("समायोजन / Paid by Me का कारण")
        submit=st.form_submit_button("भुगतान प्रविष्टि सुरक्षित करें")
    if submit:
        if not bill.strip() or not chosen or chosen.startswith("--"): st.error("बिल संख्या तथा Vendor/Beneficiary चयन आवश्यक है।")
        elif amount<=0 or amount>available: st.error(f"राशि शून्य से अधिक और उपलब्ध बजट ₹{available:,.2f} से कम/बराबर होनी चाहिए।")
        elif pay_mode.startswith("Vendor") and (staffname.startswith("--") or not staffname): st.error("Paid by Me हेतु कर्मचारी चुनें।")
        else:
            staffrec=next((x for x in staff if x["name"]==staffname),{}) if pay_mode.startswith("Vendor") else {}
            cat="Paid by Me" if pay_mode.startswith("Vendor") else party_type
            entry={"id":datetime.now().strftime("%Y%m%d%H%M%S%f"),"payment_category":cat,"level":level,"budget_head":alloc.get("budget_head"),"object_head":alloc.get("object_head"),"component":comp,"sub_component":alloc.get("sub_component"),"bill":bill.strip(),"bill_date":bill_date.isoformat(),"amount":float(amount),"recipient":chosen,"purpose":purpose,"order_no":order_no,"staff_name":staffrec.get("name",""),"designation":staffrec.get("designation",""),"employee_id":staffrec.get("employee_id",""),"bank":staffrec.get("bank",""),"branch":staffrec.get("branch",""),"account":staffrec.get("account",""),"ifsc":staffrec.get("ifsc",""),"reason":reason,"created_at":datetime.now().isoformat(timespec="seconds")}
            payments.append(entry); alloc["actual_expenditure"]=float(alloc.get("actual_expenditure",0) or 0)+amount; alloc["available_limit"]=max(0,available-amount); data.update(payments=payments,allocation_rows=rows); _save(path,data); st.success("भुगतान प्रविष्टि सुरक्षित हुई।"); st.rerun()
    st.markdown("### ५. भुगतान सूची एवं मानक PDF")
    for p in payments:
        with st.container(border=True):
            st.write(f"**{p.get('recipient')}** | बिल {p.get('bill')} | ₹{float(p.get('amount',0)):,.2f} | {p.get('payment_category')}")
            try:
                pdf=_pdf_bytes(office,agency,office.get("financial_year","2026-27"),p)
                st.download_button("PDF डाउनलोड करें",pdf,file_name=f"SNA_SPARSHP_{p.get('id')}.pdf",mime="application/pdf",key=f"sp_pdf_{p.get('id')}")
            except Exception as ex: st.error(f"PDF नहीं बन सकी: {ex}")
    if payments:
        out=io.BytesIO()
        with pd.ExcelWriter(out,engine="openpyxl") as writer:
            pd.DataFrame(payments).to_excel(writer,index=False,sheet_name="Payments")
            pd.DataFrame(rows).to_excel(writer,index=False,sheet_name="Budget Allocation")
        st.download_button("Excel रजिस्टर डाउनलोड करें",out.getvalue(),file_name="SNA_SPARSHP_Register.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
