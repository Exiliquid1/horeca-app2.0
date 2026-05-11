import streamlit as st
import json
import os
from datetime import datetime

# 1. DE FUNCTIES (Moeten als eerste staan)
def laad_json(bestandsnaam, standaard_data):
    if not os.path.exists(bestandsnaam):
        return standaard_data
    try:
        with open(bestandsnaam, 'r') as f:
            data = json.load(f)
            return data if data is not None else standaard_data
    except:
        return standaard_data

def sla_op_json(bestandsnaam, data):
    try:
        with open(bestandsnaam, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        st.error(f"Fout bij opslaan: {e}")

# --- GEBRUIKERSBEHEER INITIALISATIE ---
# Dit bestand slaat alle namen en wachtwoorden op
gebruikers = laad_json('gebruikers_data.json', {
    "admin": {"wachtwoord": "admin123", "rol": "manager"} # Standaard eerste login
})

# Sessie-variabelen voor de login status
if 'ingelogd_gebruiker' not in st.session_state:
    st.session_state['ingelogd_gebruiker'] = None
if 'is_manager' not in st.session_state:
    st.session_state['is_manager'] = False

# --- HET INLOGSCHERM ---
if st.session_state['ingelogd_gebruiker'] is None:
    st.title("🔐 Horeca Login")
    
    with st.container(border=True):
        user = st.text_input("Gebruikersnaam")
        pw = st.text_input("Wachtwoord", type="password")
        
        if st.button("Inloggen", use_container_width=True):
            if user in gebruikers and gebruikers[user]['wachtwoord'] == pw:
                st.session_state['ingelogd_gebruiker'] = user
                st.session_state['is_manager'] = (gebruikers[user]['rol'] == "manager")
                st.success(f"Welkom {user}!")
                st.rerun()
            else:
                st.error("Gebruikersnaam of wachtwoord onjuist")
    
    # Dit zorgt ervoor dat de rest van de code (zaalplan, etc.) niet wordt uitgevoerd
    st.stop()        

# 2. DE DATA INLADEN (Hierdoor worden 'tafels', 'rekeningen' etc. bekend)
# We laden ze hier in zodat de rest van de app ze overal herkent.
tafels_ruw = laad_json('tafels_data.json', [1, 2, 3, 4])
rekeningen = laad_json('rekeningen_data.json', {})
voorraad = laad_json('voorraad_data.json', {})
recepten = laad_json('recepten_data.json', {}) # Mocht je deze ook gebruiken
geschiedenis = laad_json('geschiedenis_data.json', [])
geprinte_bonnen = laad_json('geprint_dat.json', [])

# 3. SCHOONMAAK (De fix voor je eerdere ValueError)
tafels = sorted(list(set([
    int(''.join(filter(str.isdigit, str(t)))) 
    for t in tafels_ruw if any(c.isdigit() for c in str(t))
])))

# 4. INITIALISATIE (Zorgt dat session_state variabelen bestaan)
if 'actieve_tafel' not in st.session_state:
    st.session_state['actieve_tafel'] = None

# --- INTERFACE ---
st.title("🚀 Horeca Pro Inventory System")
with st.sidebar:
    st.write(f"👤 Ingelogd als: **{st.session_state['ingelogd_gebruiker']}**")
    if st.button("Uitloggen"):
        st.session_state['ingelogd_gebruiker'] = None
        st.session_state['is_manager'] = False
        st.rerun()
    st.divider()

# --- DYNAMISCHE TABS ---
# We maken een lijst met tabs. Alleen als je manager bent, krijg je de management-opties.
if st.session_state['is_manager']:
    tab_namen = ["🛒 Bestelsysteem", "⚙️ Management & Personeel"]
else:
    tab_namen = ["🛒 Bestelsysteem"]

# Maak de tabs aan op basis van de lijst hierboven
tabs = st.tabs(tab_namen)
tab1 = tabs[0]
tab2 = tabs[1] if len(tabs) > 1 else None  # Zorg dat tab2 alleen bestaat als er een tweede tab is

# --- TAB 1: BESTELSYSTEEM (Zichtbaar voor iedereen) ---
with tab1:
    st.subheader("🛒 Zaalplan & Bestellingen")
    # 1. De hoofdverdeling van je scherm
    col_zaal, col_rekening = st.columns([2, 1])

    # --- LINKER KOLOM: ZAALPLAN OF PRODUCTEN ---
    with col_zaal:
        if st.session_state.get('actieve_tafel'):
            # --- PRODUCTEN SELECTEREN VOOR TAFEL ---
            h_tafel = st.session_state['actieve_tafel']
            st.subheader(f"🍽️ Bestellen voor Tafel {h_tafel}")
            
            if st.button("⬅️ Terug naar Zaalplan", use_container_width=True):
                st.session_state['actieve_tafel'] = None
                st.rerun()
            
            st.divider()

            item_cols = st.columns(3)
            # Zorg dat we st.session_state gebruiken zoals eerder afgesproken
            menu_items = st.session_state.get('recepten', recepten)
            
            for p_idx, (gerecht, info) in enumerate(menu_items.items()):
                with item_cols[p_idx % 3]:
                    if st.button(f"{gerecht}\n\n€{info['prijs']:.2f}", key=f"btn_{gerecht}", use_container_width=True):
                        if h_tafel not in rekeningen:
                            rekeningen[h_tafel] = {}
                        rekeningen[h_tafel][gerecht] = rekeningen[h_tafel].get(gerecht, 0) + 1
                        
                        for ingr, hoev in info.get('ingrediënten', {}).items():
                            voorraad[ingr] -= hoev
                        
                        sla_op_json('rekeningen_data.json', rekeningen)
                        sla_op_json('voorraad_data.json', voorraad)
                        st.rerun()
        
        else:
            # --- ZAALPLAN (TAFELS SELECTEREN) ---
            st.subheader("📍 Selecteer een Tafel")
            
            # Hier maken we de rijen aan die de error veroorzaakten
            rij1 = st.columns(4)
            rij2 = st.columns(4)
            alle_rijen = rij1 + rij2
            
            geprint_data = laad_json('geprint_data.json', {})
            unieke_tafels = sorted(list(set(tafels)))

            for idx, t_nr in enumerate(unieke_tafels):
                t_id = str(t_nr)
                if idx < len(alle_rijen):
                    is_bezet = t_id in rekeningen and len(rekeningen[t_id]) > 0
                    heeft_geprint = t_id in geprint_data and len(geprint_data[t_id]) > 0
                    
                    # Kleur en Label bepalen
                    if not is_bezet:
                        kleur = "secondary"
                        label = f"🟢 Tafel {t_id}\n\nVrij"
                    elif is_bezet and not heeft_geprint:
                        kleur = "primary"
                        label = f"🔴 Tafel {t_id}\n\nBezet"
                    else:
                        kleur = "primary" 
                        label = f"💳 Tafel {t_id}\n\nAFREKENEN"

                    # De knop tekenen in de juiste kolom
                    if alle_rijen[idx].button(label, key=f"zaal_btn_{t_id}_{idx}", use_container_width=True, type=kleur):
                        st.session_state['actieve_tafel'] = t_id
                        st.rerun()

    # --- RECHTER KOLOM: REKENING & AFREKENEN ---
    with col_rekening:
        h_tafel = st.session_state.get('actieve_tafel')
        
        if h_tafel:
            # --- STAP 1: DATA LADEN ---
            # We laden hier ALLES in zodat elke variabele bekend is voor de rest van het blok
            rekeningen = laad_json('rekeningen_data.json', {})
            geprint_data = laad_json('geprint_data.json', {})
            items_op_tafel = rekeningen.get(h_tafel, {})  # <-- Dit lost je NameError op!
            
            # Status voor betaalmodus initialiseren
            if f'betalen_{h_tafel}' not in st.session_state:
                st.session_state[f'betalen_{h_tafel}'] = False

            st.subheader(f"🧾 Rekening Tafel {h_tafel}")

            if items_op_tafel:
                # Bereken totaalprijs voor de hele tafel
                totaal_prijs = sum(recepten.get(g, {}).get('prijs', 0.0) * a for g, a in items_op_tafel.items())

                # --- MODUS 1: AFREKENEN (HET EINDSCHERM) ---
                if st.session_state[f'betalen_{h_tafel}']:
                    st.warning("⚠️ CONTROLEER DE REKENING")
                    for gerecht, aantal in items_op_tafel.items():
                        st.write(f"**{aantal}x** {gerecht}: €{recepten[gerecht]['prijs'] * aantal:.2f}")
                    st.markdown(f"## TOTAAL: €{totaal_prijs:.2f}")
                    
                    if st.button("✅ AFREKENEN & VRIJGEVEN", type="primary", use_container_width=True):
                                    # 1. FORCEER het inladen van de meest verse data
                                    geschiedenis_pad = 'geschiedenis_data.json'
                                    huidige_gesch = laad_json(geschiedenis_pad, [])
                                    
                                    # 2. MAAK DE BON (Check of de naam echt bestaat)
                                    naam_garcon = st.session_state.get('ingelogd_gebruiker', "Systeem")
                                    
                                    nieuwe_bon = {
                                        "datum": datetime.now().strftime("%d-%m-%Y %H:%M"),
                                        "tafel": str(h_tafel),
                                        "totaal": totaal_prijs,
                                        "items": items_op_tafel,
                                        "bediende": naam_garcon
                                    }
                                    
                                    # 3. VOEG TOE EN SLA OP
                                    huidige_gesch.append(nieuwe_bon)
                                    
                                    with open(geschiedenis_pad, 'w') as f:
                                        json.dump(huidige_gesch, f, indent=4)
                                    
                                    # 4. RUIM DE TAFEL OP
                                    rekeningen = laad_json('rekeningen_data.json', {})
                                    if str(h_tafel) in rekeningen:
                                        del rekeningen[str(h_tafel)]
                                    sla_op_json('rekeningen_data.json', rekeningen)
                                    
                                    # 5. FORCEER REFRESH
                                    st.cache_data.clear() # Dit zorgt dat de 'sales' tab strakjes de nieuwe lijst ziet
                                    st.success(f"Opgeslagen door {naam_garcon}")
                                    st.rerun()
                                                    
                    if st.button("🔙 TERUG", use_container_width=True):
                       st.session_state[f'betalen_{h_tafel}'] = False
                       st.rerun()

                # --- MODUS 2: BESTELLEN (HET MANDJE & BONNEN) ---
                else:
                    # 1. BEREKEN WAT ER AL VERZONDEN IS
                    historie = geprint_data.get(h_tafel, [])
                    reeds_verzonden = {}
                    for bon in historie:
                        for item, aant_v in bon.items():
                            reeds_verzonden[item] = reeds_verzonden.get(item, 0) + aant_v

                    # 2. BEREKEN HET MANDJE (VERSCHIL)
                    mandje = {item: aant - reeds_verzonden.get(item, 0) 
                              for item, aant in items_op_tafel.items() 
                              if aant > reeds_verzonden.get(item, 0)}

                    st.write("### 🛒 Nieuwe Selectie")
                    if not mandje:
                        st.info("Geen nieuwe items in selectie.")
                    else:
                        for gerecht, aantal in mandje.items():
                            c_t, c_b = st.columns([4, 1])
                            c_t.write(f"**{aantal}x** {gerecht}")
                            if c_b.button("➖", key=f"min_{h_tafel}_{gerecht}"):
                                rekeningen[h_tafel][gerecht] -= 1
                                if rekeningen[h_tafel][gerecht] <= 0: del rekeningen[h_tafel][gerecht]
                                sla_op_json('rekeningen_data.json', rekeningen)
                                st.rerun()

                    if st.button("🖨️ Stuur naar keuken", use_container_width=True):
                        if mandje:
                            if h_tafel not in geprint_data: geprint_data[h_tafel] = []
                            geprint_data[h_tafel].append(mandje)
                            sla_op_json('geprint_data.json', geprint_data)
                            st.success("Bon verzonden!")
                            st.rerun()

                    st.divider()
                    
                    # 3. TOON DE BONNETJES ONDERAAN
                    if historie:
                        st.write("### 📑 Verzonden Bonnetjes")
                        for i, bon in enumerate(historie, 1):
                            with st.container(border=True):
                                st.markdown(f"**🔔 BON #{i}**")
                                for item, aant in bon.items():
                                    st.write(f"{aant}x {item}")

                    if st.button("💰 NAAR AFREKENEN", type="primary", use_container_width=True):
                        st.session_state[f'betalen_{h_tafel}'] = True
                        st.rerun()
            else:
                st.info("Tafel is leeg.")
                if st.button("❌ Venster sluiten", use_container_width=True):
                    st.session_state['actieve_tafel'] = None
                    st.rerun()


# --- TAB 2: MANAGEMENT ---
if tab2 is not None:
    with tab2:
        # Check of de gebruiker manager-rechten heeft (vanuit de hoofdlogin)
        if st.session_state.get('is_manager', False):
            st.title("⚙️ Manager Dashboard")
            
            # --- MODULE KIEZER ---
            if 'm_module' not in st.session_state:
                st.session_state['m_module'] = None

            if st.session_state['m_module'] is None:
                st.subheader("Maak een keuze:")
                c1, c2 = st.columns(2)
                if c1.button("📊\n\nRAPPORTAGE & SALES", use_container_width=True):
                    st.session_state['m_module'] = "sales"; st.rerun()
                if c2.button("📦\n\nVOORRAAD BIJVULLEN", use_container_width=True):
                    st.session_state['m_module'] = "voorraad"; st.rerun()
                
                c3, c4 = st.columns(2)
                if c3.button("📝\n\nMENU & RECEPTEN", use_container_width=True):
                    st.session_state['m_module'] = "menu"; st.rerun()
                if c4.button("🪑\n\nTAFEL INSTELLINGEN", use_container_width=True):
                    st.session_state['m_module'] = "tafels"; st.rerun()
                
                st.divider()
                if st.button("📊 ACTUELE VOORRAAD CONTROLE (EDITOR)", use_container_width=True):
                    st.session_state['m_module'] = "data"; st.rerun()
                
                # --- PERSONEELSBEHEER (Altijd zichtbaar op hoofdpagina management) ---
                st.divider()
                # --- PERSONEELSBEHEER SECTIE ---
                st.subheader("👥 Personeelsbeheer")

                    # 1. INITIALISATIE: Zorg dat we een 'bewerk-modus' hebben
                if 'edit_user' not in st.session_state:
                        st.session_state['edit_user'] = None

                    # 2. HET FORMULIER (Wisselt tussen Aanmaken en Bewerken)
                with st.container(border=True):
                    if st.session_state['edit_user']:
                        st.write(f"📝 **Account bewerken: {st.session_state['edit_user']}**")
                        # Vul de velden vooraf in met de huidige data
                        huidige_data = gebruikers[st.session_state['edit_user']]
                        n_naam = st.text_input("Naam medewerker", value=st.session_state['edit_user'])
                        n_code = st.text_input("Nieuw Wachtwoord / Pincode", value=huidige_data['wachtwoord'], type="password")
                        n_rol = st.selectbox("Rechten", ["personeel", "manager"], index=0 if huidige_data['rol'] == "personeel" else 1)
                            
                        c_save, c_cancel = st.columns(2)
                        if c_save.button("Wijzigingen Opslaan", use_container_width=True, type="primary"):
                            # Als de naam is veranderd, verwijder de oude sleutel
                            if n_naam != st.session_state['edit_user']:
                                del gebruikers[st.session_state['edit_user']]
                                
                            gebruikers[n_naam] = {"wachtwoord": n_code, "rol": n_rol}
                            sla_op_json('gebruikers_data.json', gebruikers)
                            st.session_state['edit_user'] = None
                            st.success("Account bijgewerkt!")
                            st.rerun()
                                
                        if c_cancel.button("Annuleren", use_container_width=True):
                            st.session_state['edit_user'] = None
                            st.rerun()
                    else:
                        st.write("➕ **Nieuwe medewerker toevoegen**")
                        col1, col2 = st.columns(2)
                        n_naam = col1.text_input("Naam medewerker")
                        n_code = col2.text_input("Login Code (Pincode)", type="password")
                        n_rol = st.selectbox("Rechten", ["personeel", "manager"])
                            
                        if st.button("Account Aanmaken", use_container_width=True):
                            if n_naam and n_code:
                                gebruikers[n_naam] = {"wachtwoord": n_code, "rol": n_rol}
                                sla_op_json('gebruikers_data.json', gebruikers)
                                st.success(f"Account voor {n_naam} aangemaakt!")
                                st.rerun()

                    st.divider()

                    # 3. OVERZICHT VAN TEAM MET BEWERK-KNOP
                    st.write("### Huidig Team")
                    for naam, info in gebruikers.items():
                        c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
                        c1.write(f"**{naam}**")
                        c2.write(f"Rol: `{info['rol']}`")
                        
                        # Bewerk-knop
                        if c3.button("✏️", key=f"edit_{naam}"):
                            st.session_state['edit_user'] = naam
                            st.rerun()
                            
                        # Verwijder-knop (beveiligd voor admin)
                        if naam != "admin":
                            if c4.button("🗑️", key=f"del_{naam}"):
                                del gebruikers[naam]
                                sla_op_json('gebruikers_data.json', gebruikers)
                                st.rerun()

            else:
                # Als er een module gekozen is, toon terugknop
                if st.button("⬅️ Terug naar Hoofdmenu"):
                    st.session_state['m_module'] = None
                    st.rerun()
                st.divider()

                # --- DE MODULES ---
                if st.session_state['m_module'] == "sales":
                    st.subheader("📈 Verkoopanalyse")
                    
                    # DIT IS DE FIX: Forceer het inladen van de schijf op HET MOMENT dat je de tab bekijkt
                    # We gebruiken geen oude variabelen van bovenin het script.
                    data_voor_tabel = laad_json('geschiedenis_data.json', [])
                    
                    if data_voor_tabel:
                        # Bereken omzet op basis van de VERSE data
                        t_omzet = sum(v.get('totaal', 0) for v in data_voor_tabel)
                        st.metric("Totale Omzet", f"€ {t_omzet:.2f}")
                        
                        st.write("### Alle transacties")
                        
                        weergave_lijst = []
                        # We lopen door de VERSE lijst
                        for v in reversed(data_voor_tabel):
                            items_leesbaar = ", ".join([f"{aant}x {item}" for item, aant in v.get('items', {}).items()])
                            
                            weergave_lijst.append({
                                "Datum": v.get('datum', 'Onbekend'),
                                "Garçon": v.get('bediende', 'Onbekend'),
                                "Tafel": v.get('tafel', '?'),
                                "Bedrag": f"€ {v.get('totaal', 0):.2f}",
                                "Producten": items_leesbaar
                            })
                        
                        # Toon de tabel met de verse lijst
                        st.table(weergave_lijst)
                    else:
                        st.info("Geen verkoopdata beschikbaar in het bestand.")  

elif st.session_state['m_module'] == "voorraad":
                    st.subheader("📦 Snel Bijvullen")
                    sel_p = st.selectbox("Kies product", list(voorraad.keys()))
                    aant = st.number_input("Aantal toevoegen", min_value=1, step=1)
                    if st.button("Bevestig Bijvullen"):
                        voorraad[sel_p] += aant
                        sla_op_json('voorraad_data.json', voorraad)
                        st.success(f"Voorraad bijgewerkt!")

                    elif st.session_state['m_module'] == "menu":
                     st.subheader("📝 Menu Beheer")
                    # ... (je menu code) ...
                    for naam, info in recepten.items():
                        st.write(f"{naam} - €{info['prijs']}")

elif st.session_state['m_module'] == "tafels":
                    st.subheader("🪑 Tafelbeheer")
                    # ... (je tafelbeheer code) ...

elif st.session_state['m_module'] == "data":
                    st.subheader("📊 Voorraad Editor")
                    df_voorraad = [{"Item": k, "Aantal": v} for k, v in voorraad.items()]
                    edited_df = st.data_editor(df_voorraad, use_container_width=True)
                    if st.button("Wijzigingen Opslaan"):
                        nieuwe_v = {rij['Item']: rij['Aantal'] for rij in edited_df}
                        sla_op_json('voorraad_data.json', nieuwe_v)
                        st.success("Opgeslagen!")

else:
            # Als een medewerker (geen manager) op de tab klikt
            st.warning("⛔ Toegang geweigerd. Dit gedeelte is alleen voor managers.")
    