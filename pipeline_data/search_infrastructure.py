import numpy as np
import pandas as pd

def haversine_distance(lat1, lon1, lat2, lon2):

    R = 6371000.0 
    
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = np.sin(dlat / 2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    
    return R * c


def parse_coordinates(coord_str):
    lat, lon = str(coord_str).split(",")
    return float(lat.strip()), float(lon.strip())


def infrastructure_stage(main_file="cian_full_merged_with_distances.csv", output_file="cian_full_merged_with_infrastructure.csv"):

    df = pd.read_csv(main_file, sep=';', encoding='utf-8-sig')

    df['lat'], df['lon'] = zip(*df['Координаты'].apply(parse_coordinates))
    valid = df['lat'].notna() & df['lon'].notna()

    infra_files = {
        'school': ('Dataset_school.xlsx', 'Школа'),
        'add_school': ('Dataset_add_school.xlsx', 'учр доп.образования'),
        'kindergarten': ('Dataset_kindergarten.xlsx', 'Детский сад'),
        'park': ('Dataset_park.xlsx', 'Парк'),
        'med': ('Dataset_med.xlsx', 'Мед. учреждение'),
    }
    
    for infra_name, (file_path, col_prefix) in infra_files.items():
        try:
            infra_df = pd.read_excel(file_path)

            infra_df['infra_lat'], infra_df['infra_lon'] = zip(*infra_df['Координаты'].apply(parse_coordinates))
            name_col = "Название" if "Название" in infra_df.columns else infra_df.columns[0]
            
            infra_coords = infra_df[['infra_lat', 'infra_lon']].dropna().values
            infra_names = infra_df[name_col].astype(str).values
            
            if len(infra_coords) == 0:
                continue
                
            min_dists = []
            nearest_names = []
            counts_1km = []
            
            for _, row in df.iterrows():
                if not valid.loc[row.name]:
                    min_dists.append(None)
                    nearest_names.append(None)
                    counts_1km.append(0)
                    continue
                    
                dists = haversine_distance(row['lat'], row['lon'], infra_coords[:,0], infra_coords[:,1])
                min_idx = np.nanargmin(dists)
                
                min_dists.append(round(dists[min_idx]))
                nearest_names.append(infra_names[min_idx])
                counts_1km.append(int(np.sum(dists <= 1000)))
            

            if infra_name == 'school':
                df["Ближайшая школа"] = nearest_names
                df["Расстояние до школы (м)"] = min_dists
                df["Кол-во школ в радиусе 1 км"] = counts_1km
                
            elif infra_name == 'add_school':
                df["Ближайшее учр доп.образования"] = nearest_names
                df["Расстояние до доп. образования (м)"] = min_dists
                df["Кол-во школ доп. образования в радиусе 1 км"] = counts_1km
                
            elif infra_name == 'kindergarten':
                df["Ближайший детский сад"] = nearest_names
                df["Расстояние до детсада (м)"] = min_dists
                df["Кол-во детсадов в радиусе 1 км"] = counts_1km
                
            elif infra_name == 'park':
                df["Ближайший парк"] = nearest_names
                df["Расстояние до парка (м)"] = min_dists
                df["Кол-во парков в радиусе 1 км"] = counts_1km
                
            elif infra_name == 'med':
                df["Ближайшая взрослая поликлиника"] = nearest_names
                df["Расстояние до взр поликлиники (м)"] = min_dists
                df["Кол-во мед. учреждений в радиусе 1 км"] = counts_1km
            
            
        except Exception as e:
            print(f"Ошибка {infra_name}: {e}")
    

    df = df.drop(columns=['lat', 'lon'], errors='ignore')
    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
    return df


if __name__ == "__main__":
    df = infrastructure_stage()