import os
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine

load_dotenv()

def upload_to_supabase(file_name="cian_full_merged_with_infrastructure.csv", table_name="apartments"):

    DB_URL = os.getenv("DATABASE_URL")

    try:
        df = pd.read_csv(file_name, sep=';', encoding='utf-8-sig')

        engine = create_engine(DB_URL)

        with engine.connect() as conn:
            print("Подключение к БД успешно")

        df.to_sql(
            table_name,
            engine,
            if_exists="append",
            index=False,
            method='multi',
            chunksize=1000
        )

        print(f"Успешно загружено {len(df)} записей в таблицу '{table_name}'!")

    except Exception as e:
        print("Ошибка при загрузке:")
        print(e)

if __name__ == "__main__":
    upload_to_supabase()