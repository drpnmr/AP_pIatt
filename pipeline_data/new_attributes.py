import pandas as pd
import re

def extract_new_attributes_stage(input_file="cian_full_merged_geocoded.csv", output_file="cian_full_merged_with_attributes.csv"):

    df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig')
    print(f"Загружено {len(df)} строк")
    
    numeric_cols = ["Цена", "Общая площадь", "Площадь кухни", "Жилая площадь", "Высота потолков", "Год постройки"]
    
    for col in numeric_cols:
        if col in df.columns:
            print(f"Преобразование колонки: {col}")
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(r"\s+", "", regex=True)
                .str.replace(",", ".")
                .str.replace(r"[^\d.]", "", regex=True)
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")
    

    if "Название" in df.columns:
        df["Название"] = df["Название"].astype(str)
        
        def get_rooms_planning(name):
            name_lower = str(name).lower()
            
            if "студия" in name_lower:
                return "Студия"
            if "свободная планировка" in name_lower:
                return "Свободная планировка"
            
            rooms_match = re.search(r'(\d+)-комн', name)
            if rooms_match:
                rooms = rooms_match.group(1)
                return f"{rooms}"
            
            return None
        
        df["Комнаты/Планировка"] = df["Название"].apply(get_rooms_planning)
        
        df["Этаж"] = df["Название"].str.extract(r'(\d+)/\d+').astype("Int64")
        df["Этажность дома"] = df["Название"].str.extract(r'/(\d+)').astype("Int64")
        
        # Тип этажа
        def get_floor_type(name):
            name_str = str(name)
            if re.search(r'1/', name_str) or re.search(r'^1/', name_str):
                return "Первый"
            elif re.search(r'последн|верхн|посл\.', name_str.lower()):
                return "Последний"
            else:
                return "Другой"
        
        df["Тип этажа"] = df["Название"].apply(get_floor_type)
        
        print("Извлечены атрибуты: Этаж_номер, Этажность, Тип этажа")
    

    if "Цена" in df.columns and "Общая площадь" in df.columns:
        df["Цена за кв.м"] = round(df["Цена"] / df["Общая площадь"], 2)
        print("Создан атрибут: Цена за кв.м")
    

    current_year = 2026
    if "Год постройки" in df.columns:
        df["Возраст дома"] = current_year - df["Год постройки"]
        df["Возраст дома"] = df["Возраст дома"].round(0).astype("Int64")
        print("Создан атрибут: Возраст дома")
    


    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')

    return df


if __name__ == "__main__":
    df = extract_new_attributes_stage()