import json # Dit is een ingebouwd hulpstuk om bestanden te lezen

# STAP 1: De functie om de voorraad te LADEN uit een bestand
def laad_voorraad():
    try:
        with open('voorraad_data.json', 'r') as bestand:
            return json.load(bestand)
    except FileNotFoundError:
        # Als het bestand nog niet bestaat (de eerste keer), maken we een startvoorraad
        return {"cola": 24, "bier": 50, "pasta": 1000}

# STAP 2: De functie om de voorraad op te SLAAN in een bestand
def sla_voorraad_op(data):
    with open('voorraad_data.json', 'w') as bestand:
        json.dump(data, bestand, indent=4)

# STAP 3: De hoofdlogica
voorraad = laad_voorraad()

def verkoop_item(item_naam):
    # (Hier komt de logica van de vorige stap)
    if item_naam == "cola":
        voorraad["cola"] -= 1
        print("Cola verkocht!")
        
    # HEEL BELANGRIJK: Sla de nieuwe stand op!
    sla_voorraad_op(voorraad)

# Test het uit
verkoop_item("cola")
print(f"Huidige voorraad: {voorraad}")