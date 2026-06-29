import streamlit as st
import pandas as pd
import os
import re
from datetime import datetime

st.set_page_config(page_title="ระบบจัดการคดีออนไลน์ สภ.นาจอมเทียน", layout="wide", page_icon="👮")

DATA_FILE = "data.csv"
COLUMNS = [
    "Case_ID", "Date_Reported", "Crime_Type", "Zone_Code", 
    "Suspect_Phone", "Mule_Account", "Bank_Name", "Platform_URL", "Risk_Level"
]

def init_db():
    if not os.path.exists(DATA_FILE):
        pd.DataFrame(columns=COLUMNS).to_csv(DATA_FILE, index=False)

def load_data():
    return pd.read_csv(DATA_FILE)

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

def clean_text(text):
    return re.sub(r'\D', '', str(text))

init_db()
df = load_data()

st.title("🚨 ระบบวิเคราะห์พื้นที่เสี่ยงและเชื่อมโยงคดีออนไลน์ (ศูนย์ปราบปรามอาชญากรรมทางเทคโนโลยี)")

tab1, tab2, tab3 = st.tabs(["📊 Dashboard พื้นที่เสี่ยง", "➕ บันทึกและตรวจจับความเชื่อมโยง", "🗄️ ค้นหาฐานข้อมูล"])

with tab1:
    st.header("สรุปสถานการณ์พื้นที่เสี่ยง")
    if not df.empty:
        col1, col2 = st.columns([1, 2])
        with col1:
            zone_counts = df['Zone_Code'].value_counts()
            highest_zone = zone_counts.idxmax()
            highest_count = zone_counts.max()
            st.error(f"🔴 แจ้งเตือนพื้นที่เสี่ยงสูงสุด:\n\n**{highest_zone}**\n\n(พบ {highest_count} คดี)")
            st.metric("จำนวนคดีทั้งหมดในระบบ", len(df))
        with col2:
            st.subheader("สถิติประเภทคดีที่เกิดขึ้น")
            st.bar_chart(df['Crime_Type'].value_counts())
    else:
        st.info("ยังไม่มีข้อมูลสถิติในระบบ")

with tab2:
    st.header("บันทึกข้อมูลคดีใหม่")
    with st.form("entry_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            crime_type = st.selectbox("ประเภทคดี", ["หลอกโอนเงิน (Scam)", "ซื้อของไม่ตรงปก", "หลอกลงทุน", "ลักทรัพย์", "อื่นๆ"])
            zone = st.selectbox("พื้นที่รับผิดชอบ", ["Z-01 นาจอมเทียนเหนือ", "Z-02 นาจอมเทียนใต้", "Z-03 เขตรอยต่อพัทยา", "Z-04 พื้นที่อื่นๆ"])
            phone = st.text_input("เบอร์โทรศัพท์คนร้าย (10 หลัก)")
        with col2:
            account = st.text_input("เลขบัญชีม้า")
            bank = st.selectbox("ธนาคาร", ["กสิกรไทย", "กรุงไทย", "ไทยพาณิชย์", "กรุงเทพ", "อื่นๆ"])
            url = st.text_input("ช่องทางที่ใช้หลอกลวง (เช่น ID Line, ลิงก์เพจ)")
        
        submit = st.form_submit_button("บันทึกและตรวจสอบความเชื่อมโยง", type="primary")
        
        if submit:
            phone_clean = clean_text(phone)
            account_clean = clean_text(account)
            
            linkage_found = False
            linked_cases = []
            
            if not df.empty:
                if phone_clean and phone_clean in df['Suspect_Phone'].astype(str).values:
                    linkage_found = True
                    linked_cases.extend(df[df['Suspect_Phone'].astype(str) == phone_clean]['Case_ID'].tolist())
                if account_clean and account_clean in df['Mule_Account'].astype(str).values:
                    linkage_found = True
                    linked_cases.extend(df[df['Mule_Account'].astype(str) == account_clean]['Case_ID'].tolist())
                    
            if linkage_found:
                unique_cases = list(set(linked_cases))
                st.error(f"⚠️ ตรวจพบความเชื่อมโยง! ข้อมูลบัญชีม้าหรือเบอร์โทรนี้ ตรงกับคดี: {', '.join(unique_cases)}")
                st.warning("ระบบระงับการบันทึกชั่วคราว กรุณาประสานงานชุดสืบสวนคดีเดิมเพื่อเชื่อมโยงสำนวน")
            else:
                new_id = f"C-{datetime.now().strftime('%Y%m')}-{len(df)+1:03d}"
                new_row = pd.DataFrame([{
                    "Case_ID": new_id,
                    "Date_Reported": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Crime_Type": crime_type,
                    "Zone_Code": zone,
                    "Suspect_Phone": phone_clean,
                    "Mule_Account": account_clean,
                    "Bank_Name": bank,
                    "Platform_URL": url,
                    "Risk_Level": "High" if crime_type in ["หลอกโอนเงิน (Scam)", "หลอกลงทุน"] else "Medium"
                }])
                df = pd.concat([df, new_row], ignore_index=True)
                save_data(df)
                st.success(f"✅ บันทึกข้อมูลสำเร็จ! รหัสคดีอ้างอิง: {new_id}")
                st.rerun()

with tab3:
    st.header("สืบค้นประวัติอาชญากรรม (Cross-Jurisdiction Search)")
    search_query = st.text_input("🔍 พิมพ์เบอร์โทร หรือ เลขบัญชี เพื่อค้นหา (ใส่เฉพาะตัวเลข)", "")
    search_clean = clean_text(search_query)
    
    if search_clean:
        filtered_df = df[(df['Suspect_Phone'].astype(str).str.contains(search_clean)) | 
                         (df['Mule_Account'].astype(str).str.contains(search_clean))]
        st.dataframe(filtered_df, use_container_width=True)
    else:
        st.dataframe(df, use_container_width=True)