        <p style="color: #d5dbdb; margin:5px 0 0 0; font-style: italic; font-size: 13px;">
            शासकीय एवं प्रशासनिक आदेश स्वचालन प्रणाली (Rajasthan Service Rules Compliant)
        </p>
    </div>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([1.1, 3])

    with col_left:
        st.markdown(f"""
        <div class="profile-card">
            <div class="sun-box">
                {rays_svg_html}
                <div class="profile-center-img" style="background-image: url('data:{img_mime};base64,{img_b64}');"></div>
            </div>
            <div style="color: #f39c12; font-weight: bold; font-size: 13px; margin-top: 4px;">★ सॉफ्टवेयर डेवलपर ★</div>
            <h3 style="color: #ffffff; margin: 4px 0 6px 0;">आलोक कुमार सिंह</h3>
            <p style="color: #85c1e9; margin: 0; font-size: 12.5px; line-height: 1.5;">
                वरिष्ठ अध्यापक<br>राजकीय उच्च माध्यमिक विद्यालय, रोजड़ी<br>पंचायत समिति: सांभर लेक (जयपुर)
            </p>
            <div style="background-color: #0c1d36; border: 1px solid #2c3e50; border-radius: 6px; padding: 8px; margin-top: 12px; text-align: left;">
                <p style="color: #2ecc71; margin: 2px 0; font-size: 12.5px;">📞 <b>मोबाइल: 9785936908</b></p>
                <p style="color: #5dade2; margin: 2px 0; font-size: 11.5px;">✉ <b>alokjobner@gmail.com</b></p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_right:
        st.markdown("""
        <div class="scope-box">
            <span style="color: #f4d03f; font-weight: bold; font-size: 15px;">सॉफ्टवेयर के कार्य एवं भावी विस्तार योजना:</span><br>
            <span style="color: #2ecc71;">✔ वर्तमान क्षमताएं:</span> उपार्जित अवकाश (PL Surrender) की सटीक नियमानुसार ऑटो-कैलकुलेशन, वार्षिक सामयिक वेतन वृद्धि (Annual Increment) आदेश, संचालन पोर्टल भुगतान स्वीकृति आदेश (SNA Sanction Order), <b>7th Pay Commission आधारित लैंडस्केप रो-वाइज वेतन एरियर (Salary Arrear) गणना एवं अंतर विवरण प्रपत्र</b>, मल्टीपल कार्मिक/वेंडर प्रविष्टि, A4 लैंडस्केप बॉर्डर प्रिंट आदेश.<br>
            <span style="color: #f39c12;">🚀 भविष्य में संभावित कार्य:</span> कार्यमुक्ति (Relieving) व कार्यग्रहण (Joining) आदेश, बाल देखरेख अवकाश (CCL) स्वीकृति, स्थायीकरण (Confirmation) आदेश तथा समस्त वित्तीय व प्रशासनिक स्वीकृतियों का केंद्रीकृत स्वचालन।
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<h4 style='color:#5dade2; margin-bottom: 14px;'>कार्यालय आदेश मॉड्यूल चयन करें:</h4>", unsafe_allow_html=True)

        # IMPORTANT: Do not use full-page HTML href navigation here.
        # A full href (/?page=...) can create a new Streamlit browser session,
        # which resets st.session_state and appears as an unexpected logout.
        # Streamlit buttons keep the same WebSocket/session while changing the
        # query parameter, so one login remains valid across all modules.
        # Master Data is intentionally the first menu item.
        with st.container(key="module_nav_master"):
            if st.button("1. ⚙️ Master Data Management", key="nav_master_data", use_container_width=True):
                st.query_params["page"] = "master_data"; st.rerun()
        if st.session_state.get("logged_role") == "admin":
            with st.container(key="module_nav_pay_commission_admin"):
                if st.button("🔐 Pay Commission Master (Admin Only)", key="nav_pay_commission_admin", use_container_width=True):
                    st.query_params["page"] = "pay_commission_master_admin"; st.rerun()
        with st.container(key="module_nav_pl"):
            if st.button("2. उपार्जित अवकाश समर्पण (PL Surrender) आदेश जनरेटर ▶", key="nav_pl_surrender", use_container_width=True):
                st.query_params["page"] = "pl_surrender"; st.rerun()
        with st.container(key="module_nav_inc"):
            if st.button("3. वार्षिक सामयिक वेतन वृद्धि (Annual Increment) आदेश जनरेटर ▶", key="nav_increment_order", use_container_width=True):
                st.query_params["page"] = "increment_order"; st.rerun()
        with st.container(key="module_nav_sna"):
            if st.button("4. संचालन पोर्टल भुगतान स्वीकृति आदेश (SNA Sanction Order) जनरेटर ▶", key="nav_sanchalan_portal", use_container_width=True):
                st.query_params["page"] = "sanchalan_portal"; st.rerun()
        with st.container(key="module_nav_arr"):
            if st.button("5. वेतन एरियर (Salary Arrear) अंतर विवरण प्रपत्र एवं गणना (7th CPC Landscape) ▶", key="nav_salary_arrear", use_container_width=True):
                st.query_params["page"] = "salary_arrear"; st.rerun()
        st.markdown('<div class="menu-btn-rel">6. कार्यमुक्ति / कार्यग्रहण (Relieving / Joining) आदेश [शीघ्र उपलब्ध]</div>', unsafe_allow_html=True)

# =============================================================================
# पृष्ठ 2: उपार्जित अवकाश समर्पण (PL Surrender) विंडो
# =============================================================================
elif active_page == "pay_commission_master_admin":
    from modules.master_data_management import render_admin_pay_commission_page
    render_admin_pay_commission_page(globals())

# =============================================================================
# पृष्ठ 2: उपार्जित अवकाश (PL Surrender) विंडो
# =============================================================================
elif active_page == "pl_surrender":
    from modules.pl_surrender import render as _render_pl_surrender
    _render_pl_surrender(globals())

# =============================================================================
# पृष्ठ 3: सामयिक वार्षिक वेतन वृद्धि (Annual Increment) विंडो
# =============================================================================
elif active_page == "increment_order":
    from modules.increment_order import render as _render_increment_order
    _render_increment_order(globals())

# =============================================================================
# पृष्ठ 4: संचालन पोर्टल भुगतान स्वीकृति आदेश (Sanchalan Portal Sanction) विंडो
# =============================================================================
elif active_page == "master_data":
    from modules.master_data_management import render as _render_master_data
    _render_master_data(globals())

elif active_page == "sanchalan_portal":
    from modules.sanchalan_portal import render as _render_sanchalan_portal
    _render_sanchalan_portal(globals())

# =============================================================================
# पृष्ठ 5: वेतन एरियर (Salary Arrear) गणना एवं अंतर विवरण प्रपत्र मॉड्यूल (7th CPC Landscape Final Fixes)
# =============================================================================
elif active_page == "salary_arrear":
    from modules.salary_arrear import render as _render_salary_arrear
    _render_salary_arrear(globals())

