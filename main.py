import requests
import json

from scipy.linalg import pinvh
from selenium.webdriver.common.print_page_options import PrintOptions


def getData():
    # Full API URL here
    url = "https://www.immobiliare.it/api-next/search-list/listings/?fkRegione=pie&idProvincia=TO&idComune=9987&idMZona[0]=194&idQuartiere[0]=682&idQuartiere[1]=668&idNazione=IT&idContratto=2&idCategoria=22&__lang=it&minLat=45.003166&maxLat=45.07243&minLng=7.609749&maxLng=7.699528&pag=1&paramsCount=6&path=%2Faffitto-garage%2Ftorino%2F"

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    }

    response = requests.get(url, headers=headers)
    data = response.json()

    # Inspect structure
    #print(json.dumps(data, indent=2))

    # Extract properties
    tab = []

    for item in data.get("results", []):
        re_info = item.get("realEstate", {})
        props = re_info.get("properties", [{}])[0]  # First property entry

        # ID is directly under realEstate
        listing_id = re_info.get("id", "")
        # Price is under properties[0]["price"]["value"]
        price = props.get("price", {}).get("value", 0)

        with open('db', 'r', encoding='utf-8') as f:
            check = [int(line.strip()) for line in f]
        f.close()

        if listing_id in check:
            tab.append([listing_id, price])
        else:
            # Floor abbreviation is under properties[0]["floor"]
            floor = props.get("floor", {}).get("abbreviation", "")

            # Surface: strip " m²" and convert to int safely
            surface_str = props.get("surface", "").split()[0]
            surface = int(surface_str) if surface_str.isdigit() else None

            # Street is under properties[0]["location"]["address"]
            location_info = props.get("location", {})
            street = location_info.get("address", "")
            lat = location_info.get("latitude", 0)
            lon = location_info.get("longitude", 0)

            with open('db', 'a', encoding='utf-8') as f:
                f.write(str(listing_id) + "\n")
            f.close()

            tab.append([listing_id, floor, surface, price, street, lat, lon])

    return([tab, check])



import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

def write_to_sheet(data , checklist, sheet_name="BoxMonitor"):
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name("ivory-folder-468420-g1-8e1ff4200f12.json", scope)
    client = gspread.authorize(creds)
    sheet = client.open(sheet_name).sheet1
    print(len(data))
    print(len(checklist))
    # Estraggo solo gli ID dalla lista attuale
    current_ids = [str(entry[0]) for entry in data]

    # Confronto con la lista salvata
    for old_id in checklist:
        if str(old_id) not in current_ids:
            # questo annuncio è sparito
            ids_in_sheet = sheet.col_values(1)
            if str(old_id) in ids_in_sheet:
                idx = ids_in_sheet.index(str(old_id)) + 1
                sheet.update_cell(idx, 8, datetime.now().strftime("%Y-%m-%d"))
                print(f"Annuncio {old_id} segnato come venduto/ritirato")
    for entry in data:
        if len(entry) > 3:
            sheet.append_row([
                int(entry[0]), #id
                entry[4], #address
                entry[1], #floor
                entry[2], #dim
                entry[5], #lat
                entry[6], #lon
                datetime.now().strftime("%Y-%m-%d"),
                "00000000",
                entry[3] #price
            ])
        else:
            ids = sheet.col_values(1) #col A
            idx = ids.index(str(entry[0])) + 1
            free_index = len(sheet.row_values(idx)) + 1
            for i in range(free_index - 9):
                old = sheet.cell(idx, free_index - (i+1)).value
                sheet.update_cell(idx, free_index-i, old)
            sheet.update_cell(idx, 9, entry[1])

    return()



if __name__ == "__main__":
    url = "https://www.immobiliare.it/api-next/search-list/listings/?fkRegione=pie&idProvincia=TO&idComune=9987&idMZona[0]=194&idQuartiere[0]=682&idQuartiere[1]=668&idNazione=IT&idContratto=2&idCategoria=22&__lang=it&minLat=45.003166&maxLat=45.07243&minLng=7.609749&maxLng=7.699528&pag=1&paramsCount=6&path=%2Faffitto-garage%2Ftorino%2F"
    listings = getData()
    print(listings)
    if listings:
        write_to_sheet(listings[0],listings[1])
        print("done")