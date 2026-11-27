import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import json
import re
import os
import webbrowser
import sys
from datetime import datetime
import math
import threading

try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:
    Image = ImageDraw = ImageTk = None

from seating_engine import build_all_shifts, validate_config, parse_roll_spec
from exporters import export_shift_excel, export_combined_html

DEFAULT_CONFIG = {
    "school":"राजकीय उच्च माध्यमिक विद्यालय रोजड़ी","block":"सांभरलेक","district":"जयपुर","state":"राजस्थान",
    "exam_name":"राज्य स्तरीय समान अर्द्धवार्षिक परीक्षा","exam_type":"अर्द्धवार्षिक परीक्षा",
    "year":"2026","session":"2026-27","creator":"आलोक कुमार सिंह","creator_designation":"वरिष्ठ अध्यापक",
    "max_per_room":23,"rows":6,"columns":4,"class_order":"12,10,8,7,6",
    "shifts":[{"name":"द्वितीय पारी","start":"13:15","end":"16:30"}],
    "classes":[
        {"class_name":"6","faculty":"","rolls":"601-619"},
        {"class_name":"7","faculty":"","rolls":"701-713"},
        {"class_name":"8","faculty":"","rolls":"801-819"},
        {"class_name":"10","faculty":"","rolls":"1001-1022"},
        {"class_name":"12","faculty":"","rolls":"1201-1242"}
    ]
}

def _group_line(g):
    return f"{g['class_name']}|{g.get('faculty','')}|{g['rolls']}"

def _shift_line(s):
    return f"{s['name']}|{s['start']}|{s['end']}"

class SeatingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("स्वचालित परीक्षा बैठक व्यवस्था जनरेटर")
        self.geometry("1280x900")
        self.minsize(950,700)
        self.configure(bg="#EAF1FB")
        # Windows पर ऐप सामान्य title bar के साथ maximize होकर खुलेगा,
        # इसलिए Minimize / Maximize / Close के native बटन उपलब्ध रहेंगे।
        try:
            self.state("zoomed")
        except tk.TclError:
            self.after(150, self._maximize_window)
        self.vars={}
        self._ray_angle = 0
        self._build()
        self._load(DEFAULT_CONFIG)
        # GUI पूरी तरह तैयार होने के बाद स्वागत संदेश स्वतः चलाएँ।
        self._welcome_audio_thread = None
        self._welcome_audio_busy = False
        self.after(1800, self._play_welcome_message)

    def _welcome_text(self):
        return (
            "नमस्कार! परीक्षा बैठक व्यवस्था जनरेटर में आपका हार्दिक स्वागत है। "
            "यह सॉफ्टवेयर आलोक कुमार सिंह, वरिष्ठ अध्यापक, राजकीय उच्च माध्यमिक विद्यालय रोजड़ी द्वारा तैयार किया गया है। "
            "कृपया विद्यालय और परीक्षा का विवरण, परीक्षा की पारी, कक्षों की क्षमता तथा विद्यार्थियों की कक्षा और रोल नंबर श्रृंखला भरें। "
            "इसके बाद बैठक व्यवस्था तैयार करें और समेकित तथा कक्षवार रिपोर्ट प्राप्त करें। "
            "आपका धन्यवाद और परीक्षा आयोजन के लिए शुभकामनाएँ।"
        )

    def _play_welcome_message(self):
        """Windows SAPI5 को COM-initialized worker thread में चलाएँ।"""
        if self._welcome_audio_busy:
            return
        self._welcome_audio_busy = True
        self.status.set("स्वागत संदेश चलाया जा रहा है...")

        def speak():
            engine = None
            com_initialized = False
            error_text = None
            try:
                # SAPI5 COM को worker thread में स्पष्ट रूप से initialize करना जरूरी है।
                try:
                    import pythoncom
                    pythoncom.CoInitialize()
                    com_initialized = True
                except ImportError:
                    pass
                import pyttsx3
                engine = pyttsx3.init(driverName="sapi5")
                engine.setProperty("rate", 150)
                engine.setProperty("volume", 1.0)
                # पहले हिंदी वॉइस खोजें; न मिले तो Windows की डिफॉल्ट आवाज लें।
                voices = engine.getProperty("voices") or []
                hindi_voice = next((v for v in voices if any(
                    key in (str(getattr(v, "id", "")) + " " + str(getattr(v, "name", ""))).lower()
                    for key in ("hindi", "hi-in", "heera", "kalpana")
                )), None)
                if hindi_voice:
                    engine.setProperty("voice", hindi_voice.id)
                engine.say(self._welcome_text())
                engine.runAndWait()
            except Exception as exc:
                error_text = f"स्वागत ऑडियो नहीं चल पाया: {type(exc).__name__}: {exc}"
                try:
                    log_path = Path(__file__).resolve().parent / "welcome_audio_error.log"
                    with log_path.open("a", encoding="utf-8") as log:
                        log.write(datetime.now().isoformat() + "  " + error_text + "\n")
                except Exception:
                    pass
            finally:
                if engine is not None:
                    try:
                        engine.stop()
                    except Exception:
                        pass
                if com_initialized:
                    try:
                        import pythoncom
                        pythoncom.CoUninitialize()
                    except Exception:
                        pass
                def finish_on_ui():
                    self._welcome_audio_busy = False
                    if error_text:
                        self.status.set(error_text + " (विवरण welcome_audio_error.log में)")
                    else:
                        self.status.set("स्वागत संदेश पूरा हुआ।")
                try:
                    self.after(0, finish_on_ui)
                except tk.TclError:
                    pass

        self._welcome_audio_thread = threading.Thread(target=speak, name="WelcomeTTS", daemon=True)
        self._welcome_audio_thread.start()

    def _build(self):
        # रंगीन हेडर और फोटो-बैज
        self.header = tk.Canvas(self, height=220, bg="#102A56", highlightthickness=0)
        self.header.pack(fill="x")
        self._photo_tk = None
        self._photo_circle = None
        self._draw_header()
        self._animate_rays()

        # अधिक आकर्षक ttk थीम
        style = ttk.Style(self)
        try: style.theme_use("clam")
        except tk.TclError: pass
        style.configure("TFrame", background="#EAF1FB")
        style.configure("TLabelframe", background="#FFFFFF", bordercolor="#B8C9E6", relief="solid")
        style.configure("TLabelframe.Label", background="#FFFFFF", foreground="#174A7E", font=("Nirmala UI", 11, "bold"))
        style.configure("TLabel", background="#FFFFFF", foreground="#20334D", font=("Nirmala UI", 9))
        style.configure("TButton", font=("Nirmala UI", 9, "bold"), padding=(10, 6), background="#2463A6", foreground="#FFFFFF")
        style.map("TButton", background=[("active", "#174A7E"), ("pressed", "#10365E")], foreground=[("active", "#FFFFFF")])
        style.configure("TEntry", fieldbackground="#F8FBFF", padding=5)
        style.configure("TCombobox", fieldbackground="#F8FBFF", padding=4)

        outer=ttk.Frame(self,padding=10); outer.pack(fill="both",expand=True)
        canvas=tk.Canvas(outer,bg="#EAF1FB",highlightthickness=0,bd=0)
        sb=ttk.Scrollbar(outer,orient="vertical",command=canvas.yview)
        self.form_canvas=canvas
        self.body=ttk.Frame(canvas,padding=6)
        self._body_window=canvas.create_window((0,0),window=self.body,anchor="nw")
        self.body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        # फॉर्म की चौड़ाई हमेशा उपलब्ध स्क्रीन के अनुसार रहे; दाईं ओर खाली पट्टी न बचे।
        canvas.bind("<Configure>",self._resize_form_body)
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
        # माउस व्हील से भी दाईं ओर के स्क्रॉलबार की तरह ऊपर-नीचे स्क्रॉल करें।
        canvas.bind_all("<MouseWheel>",self._on_mousewheel)
        canvas.bind_all("<Button-4>",lambda e:canvas.yview_scroll(-1,"units"))
        canvas.bind_all("<Button-5>",lambda e:canvas.yview_scroll(1,"units"))

        self._section("1. विद्यालय एवं परीक्षा की जानकारी")
        field_defs=[
            ("school","विद्यालय का नाम"),("block","पंचायत समिति"),("district","जिला"),("state","राज्य"),
            ("exam_name","परीक्षा का नाम"),("exam_type","परीक्षा का प्रकार"),("year","परीक्षा वर्ष"),
            ("session","शैक्षणिक सत्र"),("creator","बैठक व्यवस्था तैयारकर्ता"),("creator_designation","पदनाम")
        ]
        for i,(k,label) in enumerate(field_defs): self._field(k,label,i//2,i%2)

        self._section("2. कमरे की क्षमता एवं सीटिंग ग्रिड")
        for i,(k,label) in enumerate([
            ("max_per_room","प्रति कमरे अधिकतम विद्यार्थी"),("rows","पंक्तियाँ"),("columns","कॉलम"),("class_order","कक्षा वितरण क्रम (जैसे 12,10,8,7,6)")
        ]): self._field(k,label,i//2,i%2)

        self._section("3. परीक्षा की पारियाँ")
        tk.Label(self.current,text="पारी चुनें और समय 24-घंटे के प्रारूप HH:MM में भरें (उदाहरण: 09:00 से 12:00)",
                 font=("Nirmala UI",9),bg="#FFFFFF",fg="#52616B").pack(anchor="w")
        self.shift_rows=[]
        self.shift_rows_frame=ttk.Frame(self.current); self.shift_rows_frame.pack(fill="x",pady=3)
        self._add_shift_row()
        ttk.Button(self.current,text="＋ एक और पारी जोड़ें",command=self._add_shift_row).pack(anchor="w",pady=3)

        self._section("4. कक्षा एवं रोल नंबर श्रृंखला")
        tk.Label(self.current,text="कक्षा चुनें। रोल नंबर का प्रारूप: 6001-6040 या अलग-अलग रोल नंबर: 6001,6003,6008। कक्षा 11/12 के लिए संकाय वैकल्पिक है। संकाय खाली रहने पर संकेत में “अनिवार्य विषय” आएगा; “अनिवार्य विषय” चुनने पर विषय का नाम भी लिख सकते हैं।",
                 font=("Nirmala UI",9),bg="#FFFFFF",fg="#52616B",wraplength=1050,justify="left").pack(anchor="w")
        self.group_rows=[]
        self.group_rows_frame=ttk.Frame(self.current); self.group_rows_frame.pack(fill="x",pady=3)
        self._add_group_row()
        ttk.Button(self.current,text="＋ एक और कक्षा / रोल श्रृंखला जोड़ें",command=self._add_group_row).pack(anchor="w",pady=3)

        bar=ttk.Frame(self.body); bar.pack(fill="x",pady=8)
        ttk.Button(bar,text="डिफॉल्ट उदाहरण",command=lambda:self._load(DEFAULT_CONFIG)).pack(side="left",padx=3)
        ttk.Button(bar,text="JSON खोलें",command=self._open_json).pack(side="left",padx=3)
        ttk.Button(bar,text="JSON सेव करें",command=self._save_json).pack(side="left",padx=3)
        ttk.Button(bar,text="विद्यार्थी गणना / सत्यापन",command=self._preview).pack(side="left",padx=3)
        ttk.Button(bar,text="🔊 स्वागत संदेश सुनें",command=self._play_welcome_message).pack(side="left",padx=3)
        ttk.Button(bar,text="बैठक रिपोर्ट खोलें + Excel तैयार करें",command=self._generate).pack(side="right",padx=3)
        self.status=tk.StringVar(value="डिफॉल्ट उदाहरण लोड है। अपनी जानकारी बदलें और आउटपुट तैयार करें।")
        tk.Label(self,textvariable=self.status,anchor="w",bg="#D8E8FA",fg="#174A7E",font=("Nirmala UI",9,"bold"),padx=10,pady=8).pack(fill="x")

    def _draw_header(self):
        c=self.header; c.delete("all")
        w=max(self.winfo_width(),1000); h=220
        # हल्का बहुरंगी बैनर
        c.create_rectangle(0,0,w,h,fill="#102A56",outline="")
        c.create_rectangle(0,0,w,7,fill="#F4A340",outline="")
        c.create_oval(-130,35,250,360,fill="#174A7E",outline="")
        c.create_oval(w-260,-160,w+100,210,fill="#1B6590",outline="")
        c.create_text(28,45,anchor="w",text="स्वचालित परीक्षा बैठक व्यवस्था जनरेटर",font=("Nirmala UI",21,"bold"),fill="#FFFFFF")
        c.create_text(28,82,anchor="w",text="रंगीन PDF  |  कक्षावार Excel  |  समेकित बैठक व्यवस्था  |  रोल नंबर सत्यापन",font=("Nirmala UI",10),fill="#DCEBFF")
        c.create_text(28,124,anchor="w",text="सॉफ्टवेयर निर्माणकर्ता : आलोक कुमार सिंह",font=("Nirmala UI",13,"bold"),fill="#FFD27A")
        c.create_text(28,151,anchor="w",text="वरिष्ठ अध्यापक  |  राजकीय उच्च माध्यमिक विद्यालय रोजड़ी",font=("Nirmala UI",10,"bold"),fill="#FFFFFF")
        c.create_text(28,173,anchor="w",text="ईमेल : alokjobner@theredgmail.com",font=("Segoe UI",9),fill="#BFE8FF")
        self._draw_portrait()

    def _draw_portrait(self):
        if Image is None:
            return
        photo_path=Path(__file__).resolve().parent/"alok_photo.png"
        if not photo_path.exists(): return
        im=Image.open(photo_path).convert("RGBA")
        side=116
        # center-crop to square and circular alpha mask
        w,h=im.size; crop=min(w,h); left=(w-crop)//2; top=0
        im=im.crop((left,top,left+crop,top+crop)).resize((side,side),Image.Resampling.LANCZOS)
        mask=Image.new("L",(side,side),0); ImageDraw.Draw(mask).ellipse((2,2,side-3,side-3),fill=255)
        im.putalpha(mask)
        self._photo_circle=im
        self._photo_tk=ImageTk.PhotoImage(im)
        self.header.create_oval(978,38,1122,182,outline="#FFD27A",width=3,tags="portrait")
        self.header.create_image(1050,110,image=self._photo_tk,tags="portrait")

    def _animate_rays(self):
        # सूर्य की किरणें: अंदर की ओर चौड़ा आधार और बाहर की ओर नुकीला सिरा।
        # बड़ी और छोटी किरणें बारी-बारी से, समान कोणीय दूरी पर रखी जाती हैं।
        c = self.header
        c.delete("sunray")
        cx, cy = 1050, 110
        count = 48  # 24 बड़ी + 24 छोटी किरणें
        base_radius = 68  # फोटो की परिधि के नीचे थोड़ा overlap

        for i in range(count):
            angle = math.radians(self._ray_angle + i * 360.0 / count)
            is_long = (i % 2 == 0)
            outer_radius = 103 if is_long else 93
            half_base = 4.5 if is_long else 3.2

            # चौड़ा सिरा फोटो की ओर (अंदर), नुकीला सिरा बाहर की ओर।
            base_x = cx + math.cos(angle) * base_radius
            base_y = cy + math.sin(angle) * base_radius
            tip_x = cx + math.cos(angle) * outer_radius
            tip_y = cy + math.sin(angle) * outer_radius
            perp_x = -math.sin(angle) * half_base
            perp_y = math.cos(angle) * half_base
            points = (
                base_x + perp_x, base_y + perp_y,
                tip_x, tip_y,
                base_x - perp_x, base_y - perp_y,
            )
            fill = "#FFD166" if is_long else "#FFF0B3"
            outline = "#FFE3A0" if is_long else "#FFF7D6"
            c.create_polygon(*points, fill=fill, outline=outline, width=0.7,
                             tags="sunray")

        # किरणों को फोटो के पीछे रखें; पूरा halo header के भीतर सुरक्षित रहता है।
        if self._photo_tk:
            c.tag_lower("sunray", "portrait")
        self._ray_angle = (self._ray_angle + 1) % 360
        self.after(65, self._animate_rays)


    def _maximize_window(self):
        """विंडो को अधिकतम करें, native title-bar controls यथावत रखें।"""
        try:
            self.state("zoomed")
        except tk.TclError:
            try:
                self.attributes("-zoomed", True)
            except tk.TclError:
                sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
                self.geometry(f"{sw}x{sh}+0+0")

    def _resize_form_body(self, event):
        if hasattr(self, "_body_window"):
            self.form_canvas.itemconfigure(self._body_window, width=max(event.width, 700))

    def _on_mousewheel(self, event):
        if not hasattr(self, "form_canvas"):
            return
        delta = -1 if event.delta > 0 else 1
        self.form_canvas.yview_scroll(delta * max(1, abs(event.delta) // 120), "units")

    def _section(self,title):
        self.current=ttk.LabelFrame(self.body,text=title,padding=10,style="TLabelframe")
        self.current.pack(fill="x",pady=5)

    def _field(self,key,label,row,col):
        var=tk.StringVar(); self.vars[key]=var
        box=ttk.Frame(self.current); box.grid(row=row,column=col,sticky="ew",padx=5,pady=3)
        self.current.columnconfigure(col,weight=1)
        ttk.Label(box,text=label).pack(anchor="w")
        ttk.Entry(box,textvariable=var,width=48).pack(fill="x")

    def _add_shift_row(self, data=None):
        if data is None:
            names=["प्रथम पारी","द्वितीय पारी","तृतीय पारी"]
            used=[x["name"].get() for x in self.shift_rows]
            next_name=next((x for x in names if x not in used),names[min(len(used),2)])
            data={"name":next_name,"start":"09:00","end":"12:00"}
        row=ttk.Frame(self.shift_rows_frame); row.pack(fill="x",pady=2)
        ttk.Label(row,text="पारी:").pack(side="left",padx=(2,5))
        name=tk.StringVar(value=data.get("name","प्रथम पारी"))
        ttk.Combobox(row,textvariable=name,values=["प्रथम पारी","द्वितीय पारी","तृतीय पारी"],state="readonly",width=18).pack(side="left",padx=4)
        ttk.Label(row,text="प्रारंभ समय (HH:MM):").pack(side="left",padx=(12,4))
        start=tk.StringVar(value=data.get("start","09:00"))
        ttk.Entry(row,textvariable=start,width=10).pack(side="left",padx=3)
        ttk.Label(row,text="समाप्ति समय (HH:MM):").pack(side="left",padx=(12,4))
        end=tk.StringVar(value=data.get("end","12:00"))
        ttk.Entry(row,textvariable=end,width=10).pack(side="left",padx=3)
        ttk.Button(row,text="हटाएँ",width=7,command=lambda:self._remove_row(row,self.shift_rows)).pack(side="right",padx=4)
        self.shift_rows.append({"frame":row,"name":name,"start":start,"end":end})

    def _add_group_row(self, data=None):
        data=data or {"class_name":"6","faculty":"","rolls":""}
        row=ttk.Frame(self.group_rows_frame); row.pack(fill="x",pady=2)
        ttk.Label(row,text="कक्षा:").grid(row=0,column=0,padx=(2,5),sticky="w")
        cls=tk.StringVar(value=str(data.get("class_name","6")))
        cb=ttk.Combobox(row,textvariable=cls,values=["6","7","8","9","10","11","12"],state="readonly",width=7)
        cb.grid(row=0,column=1,padx=4)
        fac_label=ttk.Label(row,text="संकाय (वैकल्पिक):")
        raw_faculty=str(data.get("faculty",""))
        saved_subject=str(data.get("subject",""))
        if raw_faculty.startswith("अनिवार्य विषय – "):
            saved_subject=raw_faculty.split(" – ",1)[1]
            raw_faculty="अनिवार्य विषय"
        fac=tk.StringVar(value=raw_faculty)
        fac_cb=ttk.Combobox(row,textvariable=fac,values=["","कला","विज्ञान","कृषि","वाणिज्य","अनिवार्य विषय"],state="readonly",width=16)
        fac_label.grid(row=0,column=2,padx=(12,4)); fac_cb.grid(row=0,column=3,padx=3)
        subject=tk.StringVar(value=saved_subject)
        subject_label=ttk.Label(row,text="विषय का नाम (वैकल्पिक):")
        subject_entry=ttk.Entry(row,textvariable=subject,width=16)
        ttk.Label(row,text="रोल नंबर श्रृंखला:").grid(row=0,column=6,padx=(12,4),sticky="w")
        rolls=tk.StringVar(value=data.get("rolls",""))
        ttk.Entry(row,textvariable=rolls,width=28).grid(row=0,column=7,padx=3,sticky="ew")
        ttk.Button(row,text="हटाएँ",width=7,command=lambda:self._remove_row(row,self.group_rows)).grid(row=0,column=8,padx=4)
        row.columnconfigure(7,weight=1)
        item={"frame":row,"class_name":cls,"faculty":fac,"subject":subject,"rolls":rolls,"faculty_label":fac_label,"faculty_combo":fac_cb,"subject_label":subject_label,"subject_entry":subject_entry}
        self.group_rows.append(item)
        def update_faculty(*_):
            if cls.get() in ("11","12"):
                fac_label.grid(); fac_cb.grid()
            else:
                fac.set(""); subject.set(""); fac_label.grid_remove(); fac_cb.grid_remove()
            if cls.get() in ("11","12") and fac.get()=="अनिवार्य विषय":
                subject_label.grid(row=0,column=4,padx=(8,2)); subject_entry.grid(row=0,column=5,padx=3)
            else:
                subject_label.grid_remove(); subject_entry.grid_remove()
        cb.bind("<<ComboboxSelected>>",update_faculty)
        fac_cb.bind("<<ComboboxSelected>>",update_faculty)
        update_faculty()

    def _remove_row(self, frame, collection):
        if len(collection)<=1:
            messagebox.showwarning("ध्यान दें","कम-से-कम एक पंक्ति रखना आवश्यक है।")
            return
        frame.destroy()
        collection[:]=[item for item in collection if item["frame"] is not frame]

    def _load(self,cfg):
        for k,v in self.vars.items(): v.set(str(cfg.get(k,"")))
        for item in self.shift_rows: item["frame"].destroy()
        self.shift_rows.clear()
        for item in cfg.get("shifts",[]): self._add_shift_row(item)
        if not self.shift_rows: self._add_shift_row()
        for item in self.group_rows: item["frame"].destroy()
        self.group_rows.clear()
        for item in cfg.get("classes",[]): self._add_group_row(item)
        if not self.group_rows: self._add_group_row()
        self.status.set("सेटिंग लोड हो गई।")

    def _collect(self):
        cfg={k:v.get().strip() for k,v in self.vars.items()}
        for k in ("max_per_room","rows","columns"):
            try: cfg[k]=int(cfg[k])
            except Exception: raise ValueError(f"{k}: कृपया पूर्णांक संख्या दर्ज करें।")
        shifts=[]
        for idx,item in enumerate(self.shift_rows,1):
            name=item["name"].get().strip(); start=item["start"].get().strip(); end=item["end"].get().strip()
            if not (name or start or end): continue
            if not name: raise ValueError(f"पंक्ति {idx}: पारी चुनें।")
            for label,value in (("प्रारंभ",start),("समाप्ति",end)):
                if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",value):
                    raise ValueError(f"पंक्ति {idx}: {label} समय HH:MM के 24-घंटे प्रारूप में भरें, जैसे 09:00।")
            if start>=end: raise ValueError(f"पंक्ति {idx}: समाप्ति समय प्रारंभ समय से आगे होना चाहिए।")
            shifts.append({"name":name,"start":start,"end":end})
        groups=[]
        for idx,item in enumerate(self.group_rows,1):
            cls=item["class_name"].get().strip(); faculty=item["faculty"].get().strip(); subject=item["subject"].get().strip(); rolls=item["rolls"].get().strip()
            if not rolls and not faculty and not subject: continue
            if not cls: raise ValueError(f"विद्यार्थी पंक्ति {idx}: कक्षा चुनें।")
            if not rolls: raise ValueError(f"कक्षा {cls}: रोल नंबर श्रृंखला भरें।")
            if cls not in ("11","12"): faculty=""; subject=""
            if faculty=="अनिवार्य विषय" and subject:
                faculty=f"अनिवार्य विषय – {subject}"
            groups.append({"class_name":cls,"faculty":faculty,"rolls":rolls})
        cfg["shifts"]=shifts; cfg["classes"]=groups
        return cfg

    def _preview(self):
        try:
            cfg=self._collect(); errs=validate_config(cfg)
            if errs: raise ValueError("\n".join(errs))
            total=sum(len(parse_roll_spec(g["rolls"])) for g in cfg["classes"])
            rooms=(total+cfg["max_per_room"]-1)//cfg["max_per_room"]
            messagebox.showinfo("गणना एवं जाँच",f"कुल विद्यार्थी: {total}\nप्रति कमरे अधिकतम: {cfg['max_per_room']}\nआवश्यक कमरे: {rooms}\n\nरोल नंबर/संकाय जाँच सफल।")
            self.status.set(f"जाँच सफल: {total} विद्यार्थी, {rooms} कमरे।")
        except Exception as e: messagebox.showerror("जाँच में त्रुटि",str(e))

    def _open_json(self):
        p=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if not p:return
        try:
            with open(p,encoding="utf-8") as f: self._load(json.load(f))
        except Exception as e: messagebox.showerror("JSON त्रुटि",str(e))

    def _save_json(self):
        try: cfg=self._collect()
        except Exception as e: messagebox.showerror("जानकारी जाँचें",str(e)); return
        p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
        if not p:return
        with open(p,"w",encoding="utf-8") as f: json.dump(cfg,f,ensure_ascii=False,indent=2)
        self.status.set(f"सेटिंग सेव: {p}")

    def _open_pdf_in_chrome(self, pdf_path):
        target=Path(pdf_path).resolve().as_uri()
        candidates=[
            Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))/"Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))/"Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", ""))/"Google/Chrome/Application/chrome.exe",
        ]
        chrome=next((p for p in candidates if str(p) and p.exists()),None)
        if chrome:
            webbrowser.BackgroundBrowser(str(chrome)).open_new_tab(target)
        else:
            try: webbrowser.get("chrome").open_new_tab(target)
            except Exception: webbrowser.open_new_tab(target)

    def _generate(self):
        try:
            cfg=self._collect(); errors=validate_config(cfg)
            if errors: raise ValueError("\n".join(errors))
            plans=build_all_shifts(cfg)
            # सभी आउटपुट प्रोजेक्ट के साथ बने स्थायी फोल्डर में सेव होंगे।
            # इसे पहली बार ही बनाया जाता है; अगली बार वही फोल्डर उपयोग होगा।
            app_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
            folder = app_dir / "Exam Sitting Plan"
            folder.mkdir(parents=True, exist_ok=True)
            consolidated_files=[]
            excel_files=[]
            excel_errors=[]
            # हर पारी के लिए timestamped workbook: समेकित शीट + प्रत्येक कक्ष की अलग शीट।
            run_stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            for plan in plans:
                shift_name="".join(ch if ch.isalnum() else "_" for ch in plan["shift"]["name"]).strip("_") or "shift"
                file_stem = f"{run_stamp}_{shift_name}"
                excel_path = folder / f"Seating_Plan_Excel_{file_stem}.xlsx"
                try:
                    export_shift_excel(cfg,plan,excel_path)
                    if not excel_path.exists() or excel_path.stat().st_size < 4000:
                        raise RuntimeError("Excel फाइल बनी नहीं या उसका आकार असामान्य रूप से छोटा है।")
                    import zipfile
                    with zipfile.ZipFile(excel_path, "r") as zf:
                        if "xl/workbook.xml" not in zf.namelist():
                            raise RuntimeError("Excel Workbook संरचना सत्यापित नहीं हुई।")
                    excel_files.append(excel_path)
                except Exception as excel_exc:
                    excel_errors.append(f"{excel_path}: {excel_exc}")
                combined_html=folder/f"Complete_Seating_Plan_{file_stem}.html"
                export_combined_html(cfg,plan,combined_html)
                if not combined_html.exists() or combined_html.stat().st_size < 1000:
                    raise RuntimeError("संयुक्त HTML रिपोर्ट तैयार नहीं हो सकी।")
                consolidated_files.append(combined_html)

            # संयुक्त रिपोर्ट Chrome में खोलें; PDF उपयोगकर्ता स्वयं Save as PDF करेगा।
            if consolidated_files:
                self._open_pdf_in_chrome(consolidated_files[0])

            excel_open_note = ""
            if excel_files:
                try:
                    if hasattr(os, "startfile"):
                        os.startfile(str(excel_files[0]))
                    excel_open_note = f"\\nExcel Workbook: {excel_files[0].name}"
                except Exception:
                    excel_open_note = f"\\nExcel फाइल तैयार है: {excel_files[0]}"
            if excel_errors:
                excel_open_note += "\\n\\nExcel बनाने में त्रुटि:\\n" + "\\n".join(excel_errors)

            self.status.set(f"तैयार: {len(consolidated_files)} HTML रिपोर्ट; {len(excel_files)} Excel Workbook तैयार। स्थान: {folder}")
            # आउटपुट फोल्डर Explorer में खोलें ताकि Excel फाइल तुरंत दिखाई दे।
            try:
                if hasattr(os, "startfile"):
                    os.startfile(str(folder))
            except Exception:
                pass
            msg = (
                f"आउटपुट फोल्डर:\\n{folder}\\n\\n"
                f"Excel Workbook: {len(excel_files)} तैयार"
                + excel_open_note
                + "\\n\\nसमेकित रिपोर्ट और सभी कक्षों की बैठक व्यवस्था एक ही HTML दस्तावेज़ में Chrome में खुल गई है।"
                + "\\nPDF के लिए Chrome में Ctrl+P दबाएँ, Destination में Save as PDF चुनें।"
                + "\\nBackground graphics चालू तथा Headers and footers बंद रखें।"
            )
            messagebox.showinfo("कार्य पूर्ण",msg)
        except Exception as e:
            messagebox.showerror("फाइल तैयार नहीं हुई",str(e))
            self.status.set("त्रुटि: "+str(e))

if __name__=="__main__":
    SeatingApp().mainloop()
