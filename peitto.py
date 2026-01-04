import streamlit as st
import pandas as pd
import re
from io import StringIO

# Määritellään GEDCOM-kuukausien käännökset ja järjestysnumerot
# GEDCOM käyttää yleensä englanninkielisiä lyhenteitä (JAN, FEB, jne.)
GEDCOM_MONTHS = {
    'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
    'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
}

FINNISH_MONTH_NAMES = {
    1: 'Tammikuu', 2: 'Helmikuu', 3: 'Maaliskuu', 4: 'Huhtikuu',
    5: 'Toukokuu', 6: 'Kesäkuu', 7: 'Heinäkuu', 8: 'Elokuu',
    9: 'Syyskuu', 10: 'Lokakuu', 11: 'Marraskuu', 12: 'Joulukuu'
}

def parse_gedcom_birth_months(content):
    """
    Lukee GEDCOM-tekstisisällön ja etsii henkilöiden syntymäkuukaudet.
    Palauttaa listan kuukausinumeroista (1-12).
    """
    birth_months = []
    
    # Jaetaan tiedosto riveihin
    lines = content.split('\n')
    
    current_tag = None
    in_birt_record = False
    
    # Käydään rivit läpi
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

        # Logiikka:
        # 1. Jos taso on 0, nollataan tilanne (uusi tietue alkaa)
        # 2. Jos löydetään '1 BIRT', merkitään että ollaan syntymätiedossa
        # 3. Jos ollaan syntymätiedossa ja löydetään '2 DATE', parsitaan päiväys
        
        if level == '0':
            in_birt_record = False
            
        elif level == '1' and tag == 'BIRT':
            in_birt_record = True
            
        elif level == '2' and tag == 'DATE' and in_birt_record:
            # Etsitään kuukausilyhenne päivämäärästä (esim. "25 DEC 1890")
            # Muutetaan isoiksi kirjaimiksi varmuuden vuoksi
            date_str = value.upper()
            
            found_month = None
            for eng_month, month_num in GEDCOM_MONTHS.items():
                # Etsitään esim " JAN " tai jos päiväys alkaa "JAN "
                # Käytetään regexiä varmistamaan, että se on erillinen sana
                if re.search(rf'\b{eng_month}\b', date_str):
                    found_month = month_num
                    break
            
            if found_month:
                birth_months.append(found_month)
            
            # Nollataan BIRT-tila, jotta ei lueta vääriä päiväyksiä
            in_birt_record = False

    return birth_months

# --- Streamlit-käyttöliittymä ---

st.set_page_config(page_title="Sukututkimus: Syntymäkuukaudet", layout="centered")

st.title("📊 Syntymäkuukausitilasto")
st.write("""
Tämä työkalu lukee **GEDCOM-tiedoston** ja laskee, kuinka monta henkilöä on syntynyt missäkin kuussa.
Henkilöt, joilla ei ole merkittyä syntymäaikaa tai -kuukautta, jätetään huomiotta.
""")

uploaded_file = st.file_uploader("Lataa GEDCOM-tiedosto (.ged)", type=['ged'])

if uploaded_file is not None:
    try:
        # Luetaan tiedosto merkkijonona (oletus UTF-8, mutta GEDCOM voi olla myös ANSEL/ASCII)
        # Pythonissa 'utf-8' on turvallisin arvaus nykyaikaisille vientitiedostoille.
        string_data = uploaded_file.getvalue().decode("utf-8")
        
        # Parsitaan data
        months = parse_gedcom_birth_months(string_data)
        
        if not months:
            st.warning("Tiedostosta ei löytynyt yhtään kelvollista syntymäkuukautta.")
        else:
            total_count = len(months)
            st.success(f"Analysoitu {total_count} henkilöä, joilla oli tunnistettava syntymäkuukausi.")
            
            # Luodaan DataFrame tilastointia varten
            df = pd.DataFrame(months, columns=['Kuukausi_num'])
            
            # Lasketaan määrät per kuukausi
            month_counts = df['Kuukausi_num'].value_counts().sort_index()
            
            # Varmistetaan että kaikki 1-12 kuukaudet ovat mukana (vaikka arvo olisi 0)
            all_months = pd.DataFrame({'Kuukausi_num': range(1, 13)})
            final_stats = pd.merge(all_months, month_counts, on='Kuukausi_num', how='left').fillna(0)
            
            # Lisätään suomenkieliset nimet
            final_stats['Kuukausi'] = final_stats['Kuukausi_num'].map(FINNISH_MONTH_NAMES)
            final_stats['Määrä'] = final_stats['count'].astype(int)
            
            # Näytetään data taulukkona ja graafina
            st.subheader("Syntyneiden määrä kuukausittain")
            
            # Pylväskaavio (Bar chart)
            st.bar_chart(final_stats.set_index('Kuukausi')['Määrä'])
            
            # Taulukko (expanderin sisällä, jotta se ei vie heti tilaa)
            with st.expander("Katso tarkat luvut taulukkona"):
                st.dataframe(final_stats[['Kuukausi', 'Määrä']], hide_index=True)

    except UnicodeDecodeError:
        st.error("Tiedoston merkistökoodausta ei tuettu (ei UTF-8). Kokeile tallentaa GEDCOM UTF-8 muodossa sukututkimusohjelmastasi.")
    except Exception as e:
        st.error(f"Tapahtui virhe tiedoston käsittelyssä: {e}")

else:
    st.info("Aloita lataamalla tiedosto yllä olevasta painikkeesta.")