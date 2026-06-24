import pandas as pd

def merge_all_cian_files(output_file="cian_full_merged.csv"):
    files = [
        'cian_1_room.csv',
        'cian_2_room.csv',
        'cian_3_room.csv',
        'cian_4_room.csv',
        'cian_5_room.csv',
        'cian_6_room.csv',
        'cian_free_room.csv',
        'cian_studio_room.csv'
    ]

    dfs = []
    
    for file in files:
        df = pd.read_csv(file, sep=';', encoding='utf-8-sig')
        print(f"Загружено {len(df)} строк из файла{file}")
        dfs.append(df)
    
    merged_df = pd.concat(dfs, ignore_index=True)
    
    merged_df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
    print(f"Файл {output_file} сохранен")

    return merged_df

if __name__ == "__main__":
    df = merge_all_cian_files()
    