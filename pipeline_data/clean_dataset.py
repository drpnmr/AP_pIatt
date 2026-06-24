import pandas as pd

def clean_dataset_stage(input_file="cian_full_merged_with_attributes.csv", output_file="cian_full_merged_cleaned.csv"):
    
    df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig')

    required_cols = ["Цена", "Общая площадь", "Адрес", "Координаты"]
    df = df.dropna(subset=required_cols)
    
    duplicate_cols = ["Этаж", "Адрес", "Цена", "Общая площадь"]
    
    df = df.drop_duplicates(subset=duplicate_cols, keep='first')
    df = df[df["Цена"] > 500_000]       
    df = df[df["Цена"] < 50000000]
    df = df[df["Общая площадь"] >= 15]   
    df = df[df["Общая площадь"] <= 400]   

    df = df[(df["Высота потолков"] >= 2) & (df["Высота потолков"] <= 6)]
    df = df[(df["Год постройки"] >= 1900) & (df["Год постройки"] <= 2026)]
    df = df[~df["Адрес"].astype(str).str.contains("Адыгея", case=False, na=False)]

    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
  
    return df

if __name__ == "__main__":
    df = clean_dataset_stage()