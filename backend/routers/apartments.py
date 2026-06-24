from fastapi import APIRouter, HTTPException
from sqlalchemy import text
import pandas as pd
import numpy as np
from typing import Optional
from backend.database import engine

router = APIRouter()

@router.get("/apartments/search", tags=["Объявления"])
def search_apartments(
    district: Optional[str] = None,
    rooms: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None
):
    try:
        query_string = 'SELECT * FROM "apartments" WHERE 1=1'
        params = {}

        if district and district.strip() and district != "Все районы":
            query_string += ' AND "Район" = :district'
            params["district"] = district.strip()

        if rooms and rooms.strip() and rooms != "Все":
            rooms_val = rooms.strip()
            if rooms_val.endswith("-комн."):
                rooms_cleaned = rooms_val.replace("-комн.", "")
                query_string += ' AND ("Комнаты/Планировка"::text = :rooms_cl OR "Комнаты/Планировка"::text = :rooms_fl)'
                params["rooms_cl"] = rooms_cleaned
                params["rooms_fl"] = f"{rooms_cleaned}.0"
            else:
                query_string += ' AND "Комнаты/Планировка"::text = :rooms_val'
                params["rooms_val"] = rooms_val

        if price_min is not None:
            query_string += ' AND "Цена" >= :price_min'
            params["price_min"] = price_min

        if price_max is not None:
            query_string += ' AND "Цена" <= :price_max'
            params["price_max"] = price_max

        with engine.connect() as conn:
            df = pd.read_sql_query(text(query_string), conn, params=params)

        df = df.replace({np.nan: None, np.inf: None, -np.inf: None})
        
        return df.to_dict(orient="records")

    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Ошибка при поиске объявлений: {str(e)}"
        )


@router.get("/apartments/meta", tags=["Данные"])
def get_meta_limits():
    try:
        with engine.connect() as conn:
            districts = pd.read_sql_query(
                'SELECT DISTINCT "Район" FROM "apartments" WHERE "Район" IS NOT NULL AND "Район" != \'\';', 
                conn
            )['Район'].tolist()

            rooms = pd.read_sql_query(
                'SELECT DISTINCT "Комнаты/Планировка" FROM "apartments" WHERE "Комнаты/Планировка" IS NOT NULL;', 
                conn
            )['Комнаты/Планировка'].tolist()

            renovations = pd.read_sql_query('SELECT DISTINCT "Ремонт" FROM "apartments" WHERE "Ремонт" IS NOT NULL;', conn)['Ремонт'].tolist()
            heating = pd.read_sql_query('SELECT DISTINCT "Отопление" FROM "apartments" WHERE "Отопление" IS NOT NULL;', conn)['Отопление'].tolist()
            views = pd.read_sql_query('SELECT DISTINCT "Вид из окон" FROM "apartments" WHERE "Вид из окон" IS NOT NULL;', conn)['Вид из окон'].tolist()
            balconies = pd.read_sql_query('SELECT DISTINCT "Балкон/лоджия" FROM "apartments" WHERE "Балкон/лоджия" IS NOT NULL;', conn)['Балкон/лоджия'].tolist()
            bathrooms = pd.read_sql_query('SELECT DISTINCT "Санузел" FROM "apartments" WHERE "Санузел" IS NOT NULL;', conn)['Санузел'].tolist()
            housing_types = pd.read_sql_query('SELECT DISTINCT "Тип жилья" FROM "apartments" WHERE "Тип жилья" IS NOT NULL;', conn)['Тип жилья'].tolist()

            limits = pd.read_sql_query(
                'SELECT MIN("Цена") as min_price, MAX("Цена") as max_price FROM "apartments";', 
                conn
            ).to_dict(orient="records")[0]

            geo_query = """
                SELECT 
                    "Район", 
                    "Микрорайон",
                    MIN("Расстояние до центра (м)") as min_center,
                    MAX("Расстояние до центра (м)") as max_center,
                    MIN("Расстояние до вокзала (м)") as min_station,
                    MAX("Расстояние до вокзала (м)") as max_station,
                    MIN("Расстояние до аэропорта (м)") as min_airport,
                    MAX("Расстояние до аэропорта (м)") as max_airport
                FROM "apartments"
                WHERE "Район" IS NOT NULL AND "Микрорайон" IS NOT NULL
                GROUP BY "Район", "Микрорайон";
            """
            geo_data = pd.read_sql_query(geo_query, conn).to_dict(orient="records")

        return {
            "districts": sorted([str(d).strip() for d in districts if d]),
            "rooms": [str(r).strip() for r in rooms if r],
            "limits": limits,
            "categories": {
                "renovations": sorted([str(x).strip() for x in renovations if x]),
                "heating": sorted([str(x).strip() for x in heating if x]),
                "views": sorted([str(x).strip() for x in views if x]),
                "balconies": sorted([str(x).strip() for x in balconies if x]),
                "bathrooms": sorted([str(x).strip() for x in bathrooms if x]),
                "housing_types": sorted([str(x).strip() for x in housing_types if x])
            },
            "heating": sorted([str(x).strip() for x in heating if x]),
            "views": sorted([str(x).strip() for x in views if x]),
            "balconies": sorted([str(x).strip() for x in balconies if x]),
            "bathrooms": sorted([str(x).strip() for x in bathrooms if x]),
            "housing_types": sorted([str(x).strip() for x in housing_types if x]),
            "medians": {},
            "geo_data": geo_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных: {str(e)}")