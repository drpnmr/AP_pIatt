import time
import pandas as pd
from geopy.geocoders import ArcGIS
from difflib import SequenceMatcher


def string_similarity(a, b):
    if not a or not b:
        return 0
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()


def get_coordinates_final(full_address):
    if not full_address or pd.isna(full_address):
        return None, None, 0.0
        
    geolocator = ArcGIS(timeout=10)
    try:
        locations = geolocator.geocode(full_address, exactly_one=False)
        
        if not locations:
            return None, None, 0.0

        best_match = None
        highest_score = 0

        for loc in locations:
            score = string_similarity(full_address, loc.address)
            if score > highest_score:
                highest_score = score
                best_match = loc

        if best_match and highest_score > 0.6: 
            return best_match.latitude, best_match.longitude, round(highest_score, 3)
        
    except Exception as e:
        print(f"Ошибка геокодирования '{full_address}': {e}")
    
    return None, None, 0.0


def geocoding_stage(input_file="cian_full_merged_normalized.csv", output_file="cian_full_merged_geocoded.csv"):

    if input_file.endswith('.csv'):
        df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig')
    else:
        df = pd.read_excel(input_file)
    
    print(f"Загружено {len(df)} строк для геокодирования")
    
    if "Координаты" not in df.columns:
        df["Координаты"] = ""
    if "Найденный_адрес" not in df.columns:
        df["Найденный_адрес"] = ""
    
    for index, row in df.iterrows():
        address = row.get("Адрес", "")
        print(f"[{index + 1}/{len(df)}] Обработка: {address}")
        
        lat, lon, score = get_coordinates_final(address)
        
        if lat is not None and lon is not None:
            coords = f"{lat}, {lon}"
            df.at[index, "Координаты"] = coords
            df.at[index, "Найденный_адрес"] = address
            print(f"Успешно: {coords} (score: {score})")
        else:
            df.at[index, "Координаты"] = "НЕ НАЙДЕНО"
            df.at[index, "Найденный_адрес"] = "НЕ НАЙДЕНО"
            print(f"Не найдено")
        
        time.sleep(1.2)
        
        if (index + 1) % 20 == 0:
            df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
            print(f"  → Промежуточное сохранение ({index + 1} строк)")
    
    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')

    print(f"Геокодирование завершено!")
    return df

if __name__ == "__main__":
    df = geocoding_stage()