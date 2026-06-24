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
    lat_str, lon_str = str(coord_str).split(",")
    return float(lat_str.strip()), float(lon_str.strip())

def calculate_dist(row, target_lat, target_lon):
        if pd.isna(row['lat']) or pd.isna(row['lon']):
            return None
        return round(haversine_distance(row['lat'], row['lon'], target_lat, target_lon))

def calculate_distances_stage(input_file="cian_full_merged_cleaned.csv", output_file="cian_full_merged_with_distances.csv"):

    df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig')
    
    CENTER_LAT = 45.033916      
    CENTER_LON = 39.139715
    
    STATION_LAT = 45.031000    
    STATION_LON = 38.972000
    
    AIRPORT_LAT = 45.034800    
    AIRPORT_LON = 39.152300
    
    df['lat'] = df['Координаты'].apply(lambda x: parse_coordinates(x)[0])
    df['lon'] = df['Координаты'].apply(lambda x: parse_coordinates(x)[1])
    
    df["Расстояние до центра (м)"] = df.apply(
        lambda row: calculate_dist(row, CENTER_LAT, CENTER_LON), axis=1)
    
    df["Расстояние до вокзала Краснодар-1 (м)"] = df.apply(
        lambda row: calculate_dist(row, STATION_LAT, STATION_LON), axis=1)
    
    df["Расстояние до аэропорта (м)"] = df.apply(
        lambda row: calculate_dist(row, AIRPORT_LAT, AIRPORT_LON), axis=1)
    
    df = df.drop(columns=['lat', 'lon'])
    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
    
    return df


if __name__ == "__main__":
    df = calculate_distances_stage()