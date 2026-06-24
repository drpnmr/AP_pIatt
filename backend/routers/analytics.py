from fastapi import APIRouter, HTTPException
import pandas as pd
from backend.database import engine

router = APIRouter()

@router.get("/analytics/top-districts", tags=["Аналитика"])
def get_top_districts():
    try:
        query = """
            SELECT "Район" as district, AVG("Цена за кв.м") as avg_price_m2, COUNT(*) as count 
            FROM "apartments" 
            WHERE "Район" IS NOT NULL AND "Район" != ''
            GROUP BY "Район"
            ORDER BY avg_price_m2 DESC
            LIMIT 4;
        """
        df_top = pd.read_sql_query(query, engine)
        return df_top.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка БД: {str(e)}")


@router.get("/analytics/districts-list", tags=["Аналитика"])
def get_districts_list():
    try:
        query = """
            SELECT DISTINCT "Район" 
            FROM "apartments" 
            WHERE "Район" IS NOT NULL AND "Район" != ''
            ORDER BY "Район" ASC;
        """
        df_districts = pd.read_sql_query(query, engine)
        return df_districts["Район"].tolist()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка БД: {str(e)}")


@router.get("/analytics/district-info", tags=["Аналитика"])
def get_district_info(district: str):
    try:
        query = """
            SELECT "Район", "Микрорайон", "Цена", "Цена за кв.м" 
            FROM "apartments" 
            WHERE "Район" = :district
        """
        district_sub_df = pd.read_sql_query(query, engine, params={"district": district})
        
        if district_sub_df.empty:
            raise HTTPException(status_code=404, detail="Указанный район не найден")
            
        avg_price_microraion = district_sub_df.groupby("Микрорайон")['Цена за кв.м'].mean().reset_index()
        avg_price_microraion = avg_price_microraion.sort_values(by='Цена за кв.м', ascending=False)
        bar_data = avg_price_microraion.to_dict(orient="records")
        
        hist_prices = district_sub_df['Цена'].dropna().tolist()
        
        stats_df = district_sub_df.groupby(["Микрорайон"]).agg(
            Количество_объектов=('Цена', 'count'),
            Средняя_цена=('Цена', 'mean'),
            Медианная_цена=('Цена', 'median'),
            Средняя_цена_м2=('Цена за кв.м', 'mean')
        ).reset_index()
        stats_df = stats_df.sort_values(by='Средняя_цена_м2', ascending=False)
        table_data = stats_df.to_dict(orient="records")
        
        return {
            "bar_data": bar_data,
            "hist_prices": hist_prices,
            "table_data": table_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка БД: {str(e)}")


@router.get("/analytics/infrastructure", tags=["Аналитика"])
def get_infrastructure_data(district: str, microdistrict: str):
    try:
        global_query = """
            SELECT 
                COALESCE(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во школ в радиусе 1 км"), 1) as count_school,
                COALESCE(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во детсадов в радиусе 1 км"), 2) as count_kinder,
                COALESCE(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во парков в радиусе 1 км"), 1) as count_park,
                COALESCE(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во мед. учреждений в радиусе 1 км"), 1) as count_med
            FROM "apartments";
        """
        df_global = pd.read_sql_query(global_query, engine)
        
        city_stats = df_global.iloc[0].to_dict()

        micro_query = """
            SELECT 
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до центра (м)") as dist_center,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до вокзала (м)") as dist_station,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до аэропорта (м)") as dist_airport,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до школы (м)") as dist_school,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до парка (м)") as dist_park,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до детсада (м)") as dist_kinder,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до дет поликлиники (м)") as dist_child_clinic,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Расстояние до взр поликлиники (м)") as dist_adult_clinic,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во школ в радиусе 1 км") as count_school,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во детсадов в радиусе 1 км") as count_kinder,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во парков в радиусе 1 км") as count_park,
                PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "Кол-во мед. учреждений в радиусе 1 км") as count_med
            FROM "apartments"
            WHERE "Район" = :district AND "Микрорайон" = :microdistrict;
        """
        df_micro = pd.read_sql_query(micro_query, engine, params={"district": district, "microdistrict": microdistrict})
        
        if df_micro.empty or pd.isna(df_micro.iloc[0].get('dist_center')):
            m_stats = {
                'dist_center': 5000, 'dist_station': 6000, 'dist_airport': 15000,
                'dist_school': 1200, 'dist_park': 800, 'dist_kinder': 600,
                'dist_child_clinic': 1000, 'dist_adult_clinic': 1500,
                'count_school': 1, 'count_kinder': 2, 'count_park': 1, 'count_med': 1
            }
        else:
            m_stats = df_micro.iloc[0].to_dict()
            
        return {
            "city_stats": city_stats,
            "micro_stats": m_stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка БД: {str(e)}")