import streamlit as st
import pandas as pd
import re
from io import StringIO

# --- Asetukset ja vakiot ---

GEDCOM_MONTHS = {
    'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
    'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
}

FINNISH_MONTH_NAMES = {
    1: 'Tammikuu', 2: 'Helmikuu', 3: 'Maaliskuu', 4: 'Huhtikuu',
    5: 'Toukokuu', 6: 'Kesäkuu', 7: 'Heinäkuu', 8: 'Elokuu',
    9: 'Syyskuu', 10: 'Lokakuu', 11: 'Marraskuu', 12: 'Joulukuu'
}

# --- Apufunktiot ---

def decode_gedcom(bytes_data):
    """
    Yrittää purkaa tavut tekstiksi eri merkistöillä.
    GEDCOMit ovat usein UTF-8, ANSEL (jota Python ei tue suoraan, mutta latin-1 toimii usein)
    tai Windows-1252 (cp1252).
    """
    # Lista merkistöistä todennäköisyysjärjestyksessä
    encodings_to_try = ['utf-8', 'utf-8-sig', 'cp1252', 'latin-1']
    
    for encoding in encodings_to_try:
        try:
            return bytes_data.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
            
    # Jos mikään ei toimi, palautetaan virhe
    return None, None

def parse_gedcom_birth_months(content):
    """
    Lukee GEDCOM-tekstisisällön ja etsii henkilöiden syntymäkuukaudet.
    """
    birth_months = []
    lines = content.split('\n')
    
    in_birt_record = False
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        parts = line.split(' ', 2)
        level = parts[0]
        
        if len(parts) > 1:
            tag = parts[1]
        else:
            tag = ""
        
        value = parts[2] if len(parts) > 2 else ""

        if level == '0':
            in_birt_record = False
            
        elif level == '1' and tag == 'BIRT':
            in_birt_record = True
            
        elif level == '2' and tag == 'DATE' and in_birt_record:
            date_str = value.upper()
            found_month = None
            
            # Etsitään kuukausilyhenne
            for eng_month, month_num in GEDCOM_MONTHS.items():
                if re.search(rf'\b{eng_month}\b', date_str):
                    found_month = month_num
                    break
            
            if found_month:
                birth_months.append(found_month)
            
            in_birt_record = False # Nollataan

    return birth_months

# --- Streamlit-käyttöliittymä ---

st.set_page_config(page_title="Sukututkimus: Syntymäkuukaudet", layout="centered")

st.title("📊 Syntymäkuukausitilasto")
st.write("""
Tämä työkalu lukee **GEDCOM-tiedoston** ja laskee, kuinka monta henkilöä on syntynyt missäkin kuussa.
Ohjelma yrittää automaattisesti tunnistaa tiedoston merkistön (UTF-8, Windows, yms).
""")

uploaded_file = st.file_uploader("Lataa GEDCOM-tiedosto (.ged)", type=['ged'])

if uploaded_file is not None:
    # Luetaan tiedosto tavuina (bytes)
    bytes_data = uploaded_file.getvalue()
    
    # Yritetään purkaa teksti eri merkistöillä
    string_data, used_encoding = decode_gedcom(bytes_data)
    
    if string_data is None:
        st.error("Tiedoston merkistöä ei tunnistettu. Varmista, että se on validi tekstitiedosto.")
    else:
        # Näytetään onnistunut merkistö (debuggausta varten hyödyllinen tieto)
        st.success(f"Tiedosto luettu onnistuneesti (Käytetty merkistö: {used_encoding})")
        
        try:
            months = parse_gedcom_birth_months(string_data)
            
            if not months:
                st.warning("Tiedostosta ei löytynyt yhtään kelvollista syntymäkuukautta.")
            else:
                total_count = len(months)
                st.info(f"Löytyi {total_count} henkilöä, joilla on syntymäkuukausi.")
                
                # DataFrahmen luonti
                df = pd.DataFrame(months, columns=['Kuukausi_num'])
                month_counts = df['Kuukausi_num'].value_counts().sort_index()
                
                all_months = pd.DataFrame({'Kuukausi_num': range(1, 13)})
                final_stats = pd.merge(all_months, month_counts, on='Kuukausi_num', how='left').fillna(0)
                
                final_stats['Kuukausi'] = final_stats['Kuukausi_num'].map(FINNISH_MONTH_NAMES)
                final_stats['Määrä'] = final_stats['count'].astype(int)
                
                st.subheader("Syntyneiden määrä kuukausittain")
                st.bar_chart(final_stats.set_index('Kuukausi')['Määrä'])
                
                with st.expander("Katso tarkat luvut"):
                    st.dataframe(final_stats[['Kuukausi', 'Määrä']], hide_index=True)

        except Exception as e:
            st.error(f"Odottamaton virhe datan käsittelyssä: {e}")
