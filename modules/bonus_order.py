# -*- coding: utf-8 -*-
"""Year-wise Ad-hoc Bonus Order module integrated into the existing Streamlit app."""
import os, json, math, io, uuid
from datetime import date
import streamlit as st

BONUS_MAX_EMOLUMENTS = 7000
BONUS_DAYS = 30
MONTH_DAYS = 31

def _round_rupee(x):
    return int(math.floor(float(x) + 0.5))

def calculate_bonus(months):
    gross = _round_rupee(BONUS_MAX_EMOLUMENTS * BONUS_DAYS / MONTH_DAYS * int(months) / 12)
    gpf = _round_rupee(gross * 0.25)
    cash = gross - gpf
    return gross, gpf, cash

def _employee_master(ns):
    """Read the signed-in user's Employee Master Data records."""
    try:
        root = ns["get_current_user_data_dir"]()
        definitions_path = os.path.join(root, "master_definitions.json")
        if not os.path.exists(definitions_path):
            return []
        with open(definitions_path, "r", encoding="utf-8") as f:
            definitions = json.load(f)
        master = next((m for m in definitions if str(m.get("master_name","")).strip().casefold()=="employee master data"), None)
        if not master:
            return []
        records_path = os.path.join(root, "master_records", master["master_id"] + ".json")
        if not os.path.exists(records_path):
            return []
        with open(records_path, "r", encoding="utf-8") as f:
            records = json.load(f)
        fields = {str(x.get("field_name","")).strip().casefold(): x.get("field_id") for x in master.get("fields",[])}
        def norm_level(raw):
            raw = str(raw or "").strip().upper().replace("PAY LEVEL", "").replace("LEVEL", "").replace(" ", "")
            raw = raw.replace("L", "")
            try:
                n = int(raw)
                return f"L-{n}" if 1 <= n <= 12 else ""
            except (TypeError, ValueError):
                return ""
        def eligible_designation(text):
            t = str(text or "").casefold().replace(".", " ").strip()
            excluded = ("lecturer", "principal", "vice principal", "vice-principal", "व्याख्याता", "प्रधानाचार्य", "उप प्रधानाचार्य", "उपप्रधानाचार्य")
            return not any(x in t for x in excluded)
        def fixed_payment(rec):
            # Exclude fixed-pay / probationer-trainee records wherever the master schema stores them.
            for field_name, fid in fields.items():
                if any(token in field_name for token in ("fixed", "payment", "probation", "trainee", "मानदेय", "निश्चित वेतन", "परिवीक्षा")):
                    value = str(rec.get(fid, "") or "").strip().casefold()
                    if value and value not in ("no", "नहीं", "false", "0", "regular", "स्थायी"):
                        return True
            for key, value in rec.items():
                if isinstance(key, str) and any(token in key.casefold() for token in ("fixed_pay", "fixed payment", "probationer", "trainee")):
                    v = str(value or "").strip().casefold()
                    if v and v not in ("no", "नहीं", "false", "0", "regular", "स्थायी"):
                        return True
            return False
        def val(rec, name):
            fid=fields.get(name.casefold())
            return rec.get(fid,"") if fid else ""
        result=[]
        for r in records:
            name=str(val(r,"Employee Name") or "").strip()
            if not name: continue
            level=norm_level(val(r,"Pay Level"))
            designation=str(val(r,"Designation") or "").strip()
            if not level or not eligible_designation(designation) or fixed_payment(r):
                continue
            result.append({"id":str(r.get("_record_id") or uuid.uuid4()),"name":name,
                "designation":designation,"pay_level":level,
                "employee_id":str(val(r,"Employee ID") or ""),
                "basic_pay":str(val(r,"Basic Pay") or ""),
                "name_hindi":str(val(r,"Employee Name (Hindi)") or _name_in_hindi(name)),
                "designation_hindi":str(val(r,"Designation (Hindi)") or _designation_in_hindi(designation)),
                "record":r})
        return result
    except Exception:
        return []

def _load(ns):
    path=os.path.join(ns["get_current_user_data_dir"](),"bonus_order_data.json")
    data=ns["load_json_data"](path, {"office_data":{},"years":{}})
    if not isinstance(data,dict): data={"office_data":{},"years":{}}
    data.setdefault("office_data",{}); data.setdefault("years",{})
    return path,data

def _save(ns,path,data):
    ns["save_json_data"](path,data)

def _ensure_year(data,year):
    data["years"].setdefault(year,{"employees":[],"order_no":"","order_date":date.today().isoformat(),"office":""})
    return data["years"][year]

def _roman_to_devanagari(text):
    """Best-effort phonetic transliteration so unknown English labels do not remain Latin."""
    text = str(text or "").strip()
    if not text: return ""
    words=[]
    cons={"kh":"ख","gh":"घ","ch":"च","chh":"छ","jh":"झ","th":"थ","dh":"ध","ph":"फ","bh":"भ","sh":"श","shh":"ष","gn":"ज्ञ","tr":"त्र","dr":"द्र","k":"क","g":"ग","c":"क","j":"ज","t":"त","d":"द","n":"न","p":"प","b":"ब","m":"म","y":"य","r":"र","l":"ल","v":"व","w":"व","s":"स","h":"ह","f":"फ","z":"ज","q":"क","x":"क्स"}
    vowels={"aa":"आ","a":"अ","ee":"ई","i":"इ","oo":"ऊ","u":"उ","ai":"ऐ","ei":"ऐ","au":"औ","ou":"औ","o":"ओ","e":"ए"}
    mat={"आ":"ा","इ":"ि","ई":"ी","उ":"ु","ऊ":"ू","ए":"े","ऐ":"ै","ओ":"ो","औ":"ौ","अ":""}
    text=text.casefold()
    for word in text.split():
        out=""; i=0
        while i<len(word):
            match=next((k for k in sorted(cons,key=len,reverse=True) if word.startswith(k,i)),None)
            if match:
                out+=cons[match]; i+=len(match)
                vm=next((k for k in sorted(vowels,key=len,reverse=True) if word.startswith(k,i)),None)
                if vm: out+=mat.get(vowels[vm],""); i+=len(vm)
                else: out+="्"
            else:
                vm=next((k for k in sorted(vowels,key=len,reverse=True) if word.startswith(k,i)),None)
                if vm: out+=vowels[vm]; i+=len(vm)
                else: out+=word[i]; i+=1
        if out.endswith("्"): out=out[:-1]
        words.append(out)
    return " ".join(words)

def _designation_in_hindi(value):
    known = {"senior teacher":"वरिष्ठ अध्यापक", "teacher":"अध्यापक", "lecturer":"व्याख्याता",
             "principal":"प्रधानाचार्य", "vice principal":"उप प्रधानाचार्य", "head teacher":"प्रधानाध्यापक", "lecturer":"व्याख्याता", "clerk":"लिपिक",
             "lab assistant":"प्रयोगशाला सहायक", "peon":"चपरासी", "varishth prabodhak":"वरिष्ठ प्रबोधक", "varisth prabodhak":"वरिष्ठ प्रबोधक", "varishtha prabodhak":"वरिष्ठ प्रबोधक", "senior teacher":"वरिष्ठ अध्यापक", "physical teacher":"शारीरिक शिक्षक", "physical education teacher":"शारीरिक शिक्षक", "junior assistant":"कनिष्ठ सहायक", "assistant administrative officer":"सहायक प्रशासनिक अधिकारी", "basic computer instructor":"बेसिक कम्प्यूटर अनुदेशक"}
    return known.get(str(value or "").strip().casefold(), _roman_to_devanagari(str(value or "").strip()))

def _name_in_hindi(name):
    """Convert common English employee-name spellings to Hindi; unknown names stay editable in UI."""
    from unicodedata import normalize
    known = {
        "alok kumar singh":"आलोक कुमार सिंह", "bhagwan sahai jat":"भगवान सहाय जाट",
        "naresh kumar kumawat":"नरेश कुमार कुमावत", "renu bansal":"रेणु बंसल",
        "sunita":"सुनीता", "kana ram chaudhary":"काना राम चौधरी",
        "rajendra kulhari":"राजेन्द्र कुल्हारी", "rajendra kumar kulhari":"राजेन्द्र कुमार कुल्हारी", "naresh kumar kumawat":"नरेश कुमार कुमावत", "vijay prakash sharma":"विजय प्रकाश शर्मा",
        "rakesh kumar meena":"राकेश कुमार मीणा", "rahul kumar":"राहुल कुमार",
        "amit yadav":"अमित यादव", "mukesh yadav":"मुकेश यादव",
        "ashutosh sharma":"आशुतोष शर्मा", "yudhishthir raj sharma":"युधिष्ठिर राज शर्मा",
        "kiran kumari":"किरण कुमारी", "sanjeev kumar":"संजीव कुमार",
        "pramila yadav":"प्रमिला यादव", "krishna rani":"कृष्णा रानी", "ladu ram":"लादू राम"
    }
    key = normalize('NFKC', str(name or '')).strip().casefold()
    if key in known:
        return known[key]
    # Best-effort fallback transliteration; editable Hindi field remains available.
    digraphs = {"kh":"ख", "gh":"घ", "ch":"च", "jh":"झ", "th":"थ", "dh":"ध", "ph":"फ", "bh":"भ", "sh":"श", "aa":"आ", "ee":"ई", "oo":"ऊ", "ai":"ऐ", "au":"औ", "ng":"ंग"}
    letters = {"a":"अ", "b":"ब", "c":"क", "d":"द", "e":"ए", "f":"फ", "g":"ग", "h":"ह", "i":"इ", "j":"ज", "k":"क", "l":"ल", "m":"म", "n":"न", "o":"ओ", "p":"प", "q":"क", "r":"र", "s":"स", "t":"त", "u":"उ", "v":"व", "w":"व", "x":"क्स", "y":"य", "z":"ज"}
    out=[]; i=0
    while i < len(key):
        if key[i].isspace(): out.append(" "); i+=1; continue
        pair=key[i:i+2]
        if pair in digraphs: out.append(digraphs[pair]); i+=2; continue
        out.append(letters.get(key[i], key[i])); i+=1
    return "".join(out)

def _render_order_html(office, year, order_no, order_date, employees, panchayat="", treasury=""):
    from html import escape
    rows=[]; total_g=total_gpf=total_cash=0
    for i,e in enumerate(employees,1):
        gross,gpf,cash=calculate_bonus(e["months"])
        total_g += gross; total_gpf += gpf; total_cash += cash
        vals=[i,escape(str(e.get("name_hindi") or _name_in_hindi(e.get("name","")))),
              escape(str(e.get("designation_hindi") or e.get("designation",""))),
              escape(str(e.get("pay_level",""))),e["months"],f"{gross:,}",f"{gpf:,}",f"{cash:,}"]
        rows.append("<tr>"+"".join(f"<td>{v}</td>" for v in vals)+"</tr>")
    date_text=order_date.strftime("%d-%m-%Y")
    return f'''<!doctype html><html lang="hi"><head><meta charset="utf-8"><title>आदेश</title><style>
    @page {{size:A4 portrait;margin:0}}
    body {{padding:15mm 13mm;font-family:"Noto Sans Devanagari","Mangal",sans-serif;color:#111;font-size:11pt}}
    .head {{text-align:center}} .office {{font-weight:900;margin-top:8px;font-size:14pt}}
    .meta {{display:flex;justify-content:space-between;margin:18px 0 12px}} h3 {{text-align:center;text-decoration:underline;margin:8px 0 14px}}
    p {{text-align:justify;line-height:1.55}} table {{width:100%;border-collapse:collapse;margin-top:14px;font-size:9.5pt}}
    th,td {{border:1px solid #222;padding:5px 3px;text-align:center}} td:nth-child(2),td:nth-child(3) {{text-align:left}} .totals {{margin-top:12px;font-weight:bold}}
    .signrow {{display:flex;justify-content:flex-end;margin-top:12px}} .sign {{text-align:center;width:42%;font-weight:bold;line-height:1.6}}
    .copyhead {{margin-top:12px;font-weight:bold}} .copies {{line-height:1.5}} .developer {{margin-top:14px;text-align:center;font-size:8.5pt}}
    .toolbar {{text-align:center;margin-bottom:12px}} @media print {{.toolbar {{display:none!important}} body {{padding:15mm 13mm}} @page {{margin:0}}}}
    </style></head><body><div class="toolbar"><button onclick="window.print()">Print / Save as PDF</button></div>
    <div class="head"><div>राजस्थान सरकार</div><div class="office">कार्यालय: {escape(str(office))}</div></div>
    <div class="meta"><span>क्रमांक:- {escape(str(order_no))}</span><span>दिनांक:- {date_text}</span></div><h3>कार्यालय आदेश</h3>
    <p>राज्य सरकार वित्त विभाग के आदेश क्रमांक F.6(5)FD(Rules)/2009 जयपुर दिनांक: 30.10.2026 की अनुपालना में इस संस्था में कार्यरत निम्नलिखित अराजपत्रित कर्मचारियों को जो 01.04.{escape(str(year).split("-")[0])} को राजकीय सेवा में निरंतर कार्यरत थे तथा Rajasthan Civil Services (Revised Pay) Rules 2017 में पे-लेवल L-12 या इससे कम में अथवा Rajasthan Civil Services (Revised Pay) Rules 2008 में ग्रेड-पे 4800 या इससे कम में वेतन आहरित कर रहे थे, इनको वित्तीय वर्ष {escape(str(year))} हेतु तदर्थ बोनस राज्य सरकार द्वारा निर्धारित शर्तों के अंतर्गत स्वीकृत किया जाता है।</p>
    <table><thead><tr><th>क्र.</th><th>नाम</th><th>पद</th><th>पे-लेवल</th><th>माह</th><th>कुल बोनस (₹)</th><th>GPF (₹)</th><th>नकद (₹)</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
    <div class="totals">कुल बोनस: ₹{total_g:,} &nbsp; GPF: ₹{total_gpf:,} &nbsp; नकद: ₹{total_cash:,}</div>
    <div class="signrow"><div class="sign">{("प्राचार्य" if "विद्यालय" in str(office) or "स्कूल" in str(office) else "आहरण एवं वितरण अधिकारी")}<br>{escape(str(office))}<br>हस्ताक्षर एवं कार्यालय की मुहर</div></div>
    <div class="meta"><span>क्रमांक:- {escape(str(order_no))}</span><span>दिनांक:- {date_text}</span></div>
    <div class="copyhead">प्रतिलिपि सूचनार्थ एवं आवश्यक कार्यवाही हेतु प्रेषित:</div>
    <div class="copies">1. श्रीमान उप कोषाधिकारी, {escape(str(treasury or "____________"))}<br>2. संबंधित कर्मचारी<br>3. लेखा शाखा<br>4. रक्षित पत्रावली</div>
    <div class="signrow"><div class="sign">{("प्राचार्य" if "विद्यालय" in str(office) or "स्कूल" in str(office) else "आहरण एवं वितरण अधिकारी")}<br>{escape(str(office))}<br>हस्ताक्षर एवं कार्यालय की मुहर</div></div>
    <div class="developer">Software Developer: Alok Kumar Singh | ALOKJOBNER@GMAIL.COM</div></body></html>'''

def _save_employee_hindi(ns, employee_id, name_hindi, designation_hindi):
    try:
        root=ns["get_current_user_data_dir"]()
        dp=os.path.join(root,"master_definitions.json")
        defs=json.load(open(dp,encoding="utf-8"))
        master=next((m for m in defs if str(m.get("master_name","" )).strip().casefold()=="employee master data"),None)
        if not master:return False
        fmap={str(f.get("field_name"," ")).strip().casefold():f.get("field_id") for f in master.get("fields",[])}
        rid=master.get("master_id"); rp=os.path.join(root,"master_records",rid+".json")
        records=json.load(open(rp,encoding="utf-8"))
        for r in records:
            if str(r.get("_record_id"))==str(employee_id):
                if fmap.get("employee name (hindi)"):r[fmap["employee name (hindi)"]]=name_hindi
                if fmap.get("designation (hindi)"):r[fmap["designation (hindi)"]]=designation_hindi
                r["_updated_at"]=date.today().isoformat()
                json.dump(records,open(rp,"w",encoding="utf-8"),ensure_ascii=False,indent=2);return True
    except Exception: pass
    return False

def render(ns):
    st.markdown("""
    <div style="background:linear-gradient(135deg,#06162b,#123e68);padding:16px 20px;border:1px solid #5dade2;border-radius:10px;margin-bottom:12px">
    <h2 style="color:#f4d03f;margin:0">🎁 बोनस आदेश जनरेटर</h2>
    <p style="color:#d5dbdb;margin:5px 0 0">वित्तीय वर्ष-वार कर्मचारी मास्टर, स्वचालित बोनस गणना एवं PDF आदेश</p></div>
    """,unsafe_allow_html=True)
    st.markdown("""<style>
    [data-testid="stMetricValue"] {color:#ffffff !important;font-weight:800 !important;opacity:1 !important;}
    [data-testid="stMetricLabel"] {color:#f4d03f !important;font-weight:700 !important;}
    [data-testid="stMetricDelta"] {color:#ffffff !important;}
    </style>""", unsafe_allow_html=True)
    if st.button("⬅ मुख्य डैशबोर्ड पर वापस जाएँ",key="bonus_back_dashboard",use_container_width=False):
        st.query_params["page"]="dashboard"; st.rerun()
    path,data=_load(ns)
    years=[f"{y}-{str(y+1)[-2:]}" for y in range(2020,2041)]
    selected_year=st.selectbox("वित्तीय वर्ष",years,index=years.index("2025-26") if "2025-26" in years else 0,key="bonus_year_select")
    rec=_ensure_year(data,selected_year)
    c1,c2=st.columns([2,1])
    with c1:
        office=st.text_input("कार्यालय का नाम",value=rec.get("office") or data["office_data"].get("office",""),key="bonus_office")
        panchayat=st.text_input("पंचायत समिति का नाम",value=rec.get("panchayat",""),key="bonus_panchayat")
        treasury=st.text_input("उपकोष कार्यालय का नाम",value=rec.get("treasury",""),key="bonus_treasury")
    with c2:
        order_no=st.text_input("कार्यालय आदेश क्रमांक",value=rec.get("order_no",""),key="bonus_order_no")
    date_val=rec.get("order_date") or date.today().isoformat()
    try: date_val=date.fromisoformat(date_val)
    except Exception: date_val=date.today()
    order_date=st.date_input("आदेश दिनांक (कैलेंडर से चुनें)",value=date_val,key="bonus_order_date")
    rec.update({"office":office,"panchayat":panchayat,"treasury":treasury,"order_no":order_no,"order_date":order_date.isoformat()})
    data["office_data"]["office"]=office
    st.markdown("---")
    st.subheader("कर्मचारी मास्टर डेटा")
    master_employees=_employee_master(ns)
    if master_employees:
        options={x["id"]:f'{x["name"]} | {x["designation"]} | {x["pay_level"]}' for x in master_employees}
        existing={e.get("master_id") for e in rec["employees"]}
        selected_ids=st.multiselect(
            "मास्टर डेटा से कर्मचारी चुनें",
            options=list(options.keys()),
            default=[],
            format_func=lambda employee_id: options.get(employee_id, str(employee_id)),
            key=f"bonus_master_multiselect_{selected_year}",
            placeholder="कर्मचारी खोजें, स्क्रॉल करें और चुनें...",
        )
        if st.button("✓ चयनित कर्मचारियों को जोड़ें",key=f"bonus_add_selected_{selected_year}"):
            added=0
            for x in master_employees:
                if x["id"] in selected_ids and x["id"] not in existing:
                    rec["employees"].append({"id":str(uuid.uuid4()),"master_id":x["id"],"name":x["name"],"name_hindi":x.get("name_hindi") or _name_in_hindi(x["name"]),"designation":x["designation"],"designation_hindi":x.get("designation_hindi") or _designation_in_hindi(x["designation"]),"pay_level":x["pay_level"] if x["pay_level"] in [f"L-{i}" for i in range(13)] else "L-12","months":12})
                    existing.add(x["id"]); added+=1
            if added:
                _save(ns,path,data); st.rerun()
            else: st.info("नए कर्मचारी चुनकर जोड़ें।")
    else:
        st.info("Employee Master Data में कोई कर्मचारी उपलब्ध नहीं है। नीचे से कर्मचारी मैन्युअल जोड़ सकते हैं।")
    with st.expander("＋ नया कर्मचारी मैन्युअल जोड़ें",expanded=False):
        with st.form("bonus_add_employee_form"):
            n=st.text_input("कर्मचारी का नाम")
            d=st.text_input("पदनाम")
            lev=st.selectbox("पे लेवल",[f"L-{i}" for i in range(13)],index=12)
            months=st.selectbox("बोनस माह",list(range(1,13)),index=11)
            if st.form_submit_button("कर्मचारी जोड़ें"):
                if not n.strip() or not d.strip(): st.error("नाम और पदनाम आवश्यक हैं।")
                else:
                    rec["employees"].append({"id":str(uuid.uuid4()),"name":n.strip(),"name_hindi":_name_in_hindi(n.strip()),"designation":d.strip(),"designation_hindi":_designation_in_hindi(d.strip()),"pay_level":lev,"months":months})
                    _save(ns,path,data); st.rerun()
    st.markdown("---")
    st.subheader(f"बोनस पात्र कर्मचारी — {selected_year}")
    if not rec["employees"]:
        st.info("कर्मचारी जोड़ने के बाद यहाँ बोनस गणना दिखाई देगी।")
    else:
        for idx,e in enumerate(list(rec["employees"])):
            with st.container(border=True):
                a,b,c,dcol=st.columns([3,2,1,1])
                with a:
                    e["name"]=st.text_input("कर्मचारी का नाम (मास्टर डेटा)",value=e.get("name",""),key=f"bonus_name_{selected_year}_{e['id']}")
                    e["name_hindi"]=st.text_input("नाम हिंदी में (आदेश में यही छपेगा)",value=e.get("name_hindi") or _name_in_hindi(e.get("name","")),key=f"bonus_name_hindi_{selected_year}_{e['id']}")
                    e["designation"]=st.text_input("पदनाम (मास्टर डेटा)",value=e.get("designation",""),key=f"bonus_des_{selected_year}_{e['id']}")
                    e["designation_hindi"]=st.text_input("पदनाम हिंदी में",value=e.get("designation_hindi") or _designation_in_hindi(e.get("designation","")),key=f"bonus_des_hi_{selected_year}_{e['id']}")
                    if e.get("master_id"):
                        _save_employee_hindi(ns, e.get("master_id"), e["name_hindi"], e["designation_hindi"])
                with b:
                    e["pay_level"]=st.selectbox("पे लेवल",[f"L-{i}" for i in range(13)],index=int(str(e.get("pay_level","L-12")).split("-")[-1]),key=f"bonus_level_{selected_year}_{e['id']}")
                    e["months"]=st.selectbox("बोनस माह",list(range(1,13)),index=max(0,min(11,int(e.get("months",12))-1)),key=f"bonus_months_{selected_year}_{e['id']}")
                g,gp,ca=calculate_bonus(e["months"])
                with c:
                    st.metric("कुल बोनस",f"₹{g:,}")
                    st.metric("GPF 25%",f"₹{gp:,}")
                with dcol:
                    st.metric("नकद",f"₹{ca:,}")
                    if st.button("🗑 हटाएँ",key=f"bonus_del_{selected_year}_{e['id']}"):
                        rec["employees"]=[x for x in rec["employees"] if x["id"]!=e["id"]]
                        _save(ns,path,data); st.rerun()
        # PDF-like preview table and bulk removal controls
        import pandas as pd
        preview=[]
        for i,e in enumerate(rec["employees"],1):
            gross,gpf,cash=calculate_bonus(e["months"])
            preview.append({"क्रम":i,"कर्मचारी का नाम":e.get("name_hindi") or _name_in_hindi(e.get("name","")),"पदनाम":e.get("designation_hindi") or _designation_in_hindi(e.get("designation","")),"पे लेवल":e.get("pay_level"),"माह":e.get("months"),"कुल बोनस":gross,"GPF":gpf,"नकद":cash})
        st.dataframe(pd.DataFrame(preview),use_container_width=True,hide_index=True)
        with st.expander("चयनित कर्मचारी हटाएँ"):
            remove_ids=[]
            for e in rec["employees"]:
                if st.checkbox(f'{e.get("name_hindi") or e.get("name")} हटाने हेतु चुनें',key=f'bonus_remove_{selected_year}_{e["id"]}'):
                    remove_ids.append(e["id"])
            if st.button("चयनित कर्मचारियों को एक साथ हटाएँ",key=f"bonus_bulk_remove_{selected_year}"):
                rec["employees"]=[e for e in rec["employees"] if e["id"] not in remove_ids];_save(ns,path,data);st.rerun()
        if st.button("सभी कर्मचारी हटाएँ",key=f"bonus_remove_all_{selected_year}"):
            rec["employees"]=[];_save(ns,path,data);st.rerun()
        _save(ns,path,data)
        total=sum(calculate_bonus(e["months"])[0] for e in rec["employees"])
        total_gpf=sum(calculate_bonus(e["months"])[1] for e in rec["employees"])
        total_cash=sum(calculate_bonus(e["months"])[2] for e in rec["employees"])
        st.markdown(f"**कुल कर्मचारी:** {len(rec['employees'])} &nbsp; | &nbsp; **कुल बोनस:** ₹{total:,} &nbsp; | &nbsp; **GPF:** ₹{total_gpf:,} &nbsp; | &nbsp; **नकद:** ₹{total_cash:,}")
    st.markdown("---")
    col1,col2=st.columns(2)
    with col1:
        if st.button("💾 वित्तीय वर्ष का डेटा सहेजें",key="bonus_save_year",use_container_width=True):
            _save(ns,path,data); st.success("वित्तीय वर्ष का डेटा सहेज दिया गया।")
    with col2:
        if st.button("📄 PDF बोनस आदेश जनरेट करें",key="bonus_generate_pdf",use_container_width=True):
            if not office.strip(): st.error("कार्यालय का नाम भरें।")
            elif not order_no.strip(): st.error("आदेश क्रमांक भरें।")
            elif not rec["employees"]: st.error("कम से कम एक कर्मचारी जोड़ें।")
            else:
                try:
                    import streamlit.components.v1 as components
                    import json as _json
                    order_html = _render_order_html(office, selected_year, order_no, order_date, rec["employees"], panchayat, treasury)
                    safe_html = _json.dumps(order_html, ensure_ascii=False)
                    components.html(f"""
                    <div style="font-family:inherit;padding:8px 0">
                      <button type="button" onclick="openBonusOrder()" style="background:#2e86c1;color:white;border:1px solid #5dade2;border-radius:6px;padding:10px 18px;font-size:16px;font-weight:600;cursor:pointer">
                        📄 आदेश Chrome में खोलें / Print करें
                      </button>
                      <div style="color:#444;font-size:13px;margin-top:6px">प्रिंट में Chrome का समय/शीर्षक हटाने हेतु More settings → Headers and footers अनचेक करें।</div>
                    </div>
                    <script>
                    function openBonusOrder() {{
                      const orderHtml = {safe_html};
                      const w = window.open("", "_blank");
                      if (!w) {{
                        alert("Chrome में Pop-up अनुमति दें और फिर बटन दबाएँ।");
                        return;
                      }}
                      w.document.open();
                      w.document.write(orderHtml);
                      w.document.close();
                      w.focus();
                    }}
                    </script>
                    """, height=75)
                except Exception as exc: st.error(f"आदेश तैयार करने में त्रुटि: {exc}")
