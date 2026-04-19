import streamlit as st
import pandas as pd
import sqlite3

# Configurare pagină
st.set_page_config(page_title="CRM Terenuri", layout="wide")

# Conexiune Bază de Date
conn = sqlite3.connect('crm_database.db', check_same_thread=False)
cursor = conn.cursor()

def import_excel_to_db(uploaded_file):
    excel_data = pd.ExcelFile(uploaded_file)
    for sheet_name in excel_data.sheet_names:
        df = excel_data.parse(sheet_name)
        # Curățăm numele coloanelor: înlocuim spațiile cu underscore și eliminăm caracterele speciale
        df.columns = [c.strip().replace(' ', '_').replace('.', '').lower() for c in df.columns]
        # Salvăm tabelul (folosim sheet_name exact așa cum e, dar îl vom cita în SQL)
        df.to_sql(sheet_name, conn, if_exists='replace', index=False)
    st.success(f"Importat cu succes: {len(excel_data.sheet_names)} categorii.")

# --- SIDEBAR ---
st.sidebar.title("Setări CRM")
uploaded_file = st.sidebar.file_uploader("Încarcă Excel-ul", type=['xlsx'])
if uploaded_file and st.sidebar.button("Actualizează Baza de Date"):
    import_excel_to_db(uploaded_file)

# Obținem tabelele
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
tabele = [t[0] for t in cursor.fetchall()]

if tabele:
    categorie_selectata = st.sidebar.selectbox("Alege Categoria:", tabele)
    
    st.title(f"📋 Gestionare: {categorie_selectata}")

    # --- CĂUTARE ---
    st.subheader("🔍 Căutare")
    col_a, col_b = st.columns(2)
    with col_a:
        search_judet = st.text_input("Caută Județ")
    with col_b:
        search_loc = st.text_input("Caută Localitate")

    # AICI ESTE REZOLVAREA: Folosim ghilimele duble "{categorie_selectata}" pentru nume cu spații
    query = f'SELECT rowid, * FROM "{categorie_selectata}" WHERE 1=1'
    
    # Verificăm dacă coloanele există înainte de a filtra (pentru siguranță)
    cursor.execute(f'PRAGMA table_info("{categorie_selectata}")')
    coloane_reale = [info[1] for info in cursor.fetchall()]

    if search_judet and "judet" in coloane_reale:
        query += f" AND judet LIKE '%{search_judet}%'"
    if search_loc and "localitate" in coloane_reale:
        query += f" AND localitate LIKE '%{search_loc}%'"
    
    try:
        df_afisare = pd.read_sql_query(query, conn)
        # Redenumim rowid pentru a fi mai clar
        df_afisare = df_afisare.rename(columns={'rowid': 'ID_Sistem'})
        st.dataframe(df_afisare, use_container_width=True, hide_index=True)

        # --- ADĂUGARE ---
        with st.expander("➕ Adaugă înregistrare nouă"):
            with st.form("add_form"):
                inputs = {}
                cols = st.columns(3)
                for i, col_name in enumerate(coloane_reale):
                    with cols[i % 3]:
                        inputs[col_name] = st.text_input(f"{col_name.capitalize()}")
                
                if st.form_submit_button("Salvează"):
                    cols_str = ", ".join(inputs.keys())
                    placeholders = ", ".join(["?"] * len(inputs))
                    sql_add = f'INSERT INTO "{categorie_selectata}" ({cols_str}) VALUES ({placeholders})'
                    cursor.execute(sql_add, list(inputs.values()))
                    conn.commit()
                    st.success("Date salvate!")
                    st.rerun()

        # --- ȘTERGERE ---
        with st.expander("🗑️ Șterge înregistrare"):
            id_to_delete = st.number_input("Introdu ID_Sistem pentru ștergere:", step=1, min_value=1)
            if st.button("Confirmă Ștergerea"):
                cursor.execute(f'DELETE FROM "{categorie_selectata}" WHERE rowid = ?', (id_to_delete,))
                conn.commit()
                st.success(f"Înregistrarea cu ID {id_to_delete} a fost ștearsă!")
                st.rerun()

    except Exception as e:
        st.error(f"Eroare la citirea datelor: {e}")
else:
    st.warning("Vă rugăm să încărcați un fișier Excel și să apăsați butonul de actualizare.")