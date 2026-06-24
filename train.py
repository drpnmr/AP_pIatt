import os
import sys
from dotenv import load_dotenv
import pandas as pd
import joblib
from sklearn.model_selection import KFold
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score
from catboost import CatBoostRegressor, Pool
from sqlalchemy import create_engine
import numpy as np

load_dotenv() 

def run_stage(stage_name, module_name, function_name, *args, **kwargs):
    
    try:
        module = __import__(module_name)
        func = getattr(module, function_name)
        result = func(*args, **kwargs)
        print(f"Этап '{stage_name}' завершён\n")
        return result
    except Exception as e:
        print(f"Ошибка на этапе '{stage_name}': {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def extract_from_db():

    DB_URL = os.getenv("DATABASE_URL")
    engine = create_engine(DB_URL)
    
    query = "SELECT * FROM apartments;"
    df = pd.read_sql(query, engine)
    
    output_file = "Main_dataset_from_db.xlsx"
    df.to_excel(output_file, index=False)
    print(f"Извлечено {len(df)} строк")
    
    return df


def clean_anomalies(input_file="data/Main_dataset_from_db.xlsx", output_file="data/Main_dataset_clean_for_train.xlsx"):
    
    df = pd.read_excel(input_file)
    print(f"Загружено {len(df)} строк для очистки")
    
    target_column = 'Цена'
    df = df.dropna(subset=[target_column])
    df = df[df[target_column] > 0]

    df = df[
        (df['Жилая площадь'].fillna(0) < df['Общая площадь']) & 
        (df['Площадь кухни'].fillna(0) < df['Общая площадь'])
    ]
    
    df['temp_price_m2'] = df[target_column] / df['Общая площадь']
    q1 = df['temp_price_m2'].quantile(0.25)
    q3 = df['temp_price_m2'].quantile(0.75)
    iqr = q3 - q1
    lower_bound = max(df['temp_price_m2'].quantile(0.01), q1 - 1.5 * iqr)
    upper_bound = q3 + 1.5 * iqr
    
    df = df[(df['temp_price_m2'] >= lower_bound) & (df['temp_price_m2'] <= upper_bound)]
    df = df.drop(columns=['temp_price_m2'])
    
    print(f"После очистки осталось {len(df)} объектов")
    
    df.to_excel(output_file, index=False)
    return df


def train_model(input_file="data/Main_dataset_clean_for_train.xlsx"):
    
    df = pd.read_excel(input_file)
    target_column = 'Цена'

    exclude_cols = [
        'Цена', 'Цена за кв.м', 'Название', 'Адрес', 'Ссылка', 'Координаты',
        'Год постройки', 'Ближайшая школа', 'Ближайшая детская поликлиника',
        'Ближайшая взрослая поликлиника', 'Ближайшее учр доп.образования', 
        'Ближайший детский сад', 'Ближайший парк',
        'Тип жилья', 'Кол-во мед. учреждений в радиусе 1 км', 
        'Кол-во школ доп. образования в радиусе 1 км'
    ]
    
    all_possible_features = [col for col in df.columns if col not in exclude_cols]

    categorical_features = []
    numerical_features = []
    
    for col in all_possible_features:
        if df[col].dtype == 'object' or col in [
            'Район', 'Микрорайон', 'Ремонт', 'Комнаты/Планировка', 'Отопление',
            'Продаётся с мебелью', 'Вид из окон', 'Балкон/лоджия', 'Санузел',
            'Тип этажа', 'Тип жилья'
        ]:
            categorical_features.append(col)
        else:
            numerical_features.append(col)

    all_features = categorical_features + numerical_features

    X = df[all_features].copy()
    y = np.log1p(df[target_column])

    for col in categorical_features:
        X[col] = X[col].astype(str).fillna('Не указано')
    for col in numerical_features:
        X[col] = X[col].fillna(X[col].median())

    print("\nОбучение с K-Fold (5 фолдов)...")
    n_splits = 5
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)

    best_model = None
    best_r2 = -1
    maes, mapes, r2s = [], [], []

    X = X.reset_index(drop=True)
    y = y.reset_index(drop=True)

    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        print(f"\n--- Фолд {fold + 1}/{n_splits} ---")
        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

        train_pool = Pool(X_train, y_train, cat_features=categorical_features)
        val_pool = Pool(X_val, y_val, cat_features=categorical_features)

        model = CatBoostRegressor(
            iterations=1500,
            learning_rate=0.05,
            depth=5,
            l2_leaf_reg=10.0,
            loss_function='RMSE',
            random_seed=42 + fold,
            verbose=200,
            early_stopping_rounds=100
        )

        model.fit(train_pool, eval_set=val_pool)

        log_preds = model.predict(X_val)
        preds = np.expm1(log_preds)
        y_val_orig = np.expm1(y_val)

        maes.append(mean_absolute_error(y_val_orig, preds))
        mapes.append(mean_absolute_percentage_error(y_val_orig, preds))
        r2s.append(r2_score(y_val_orig, preds))

        if r2s[-1] > best_r2:
            best_r2 = r2s[-1]
            best_model = model

    print(f"MAE:  {np.mean(maes):,.0f} ₽")
    print(f"MAPE: {np.mean(mapes)*100:.2f}%")
    print(f"R²:   {np.mean(r2s):.4f}")

    save_path = "/models/house_price_model.pkl"
    
    package = {
        "model": best_model,
        "features": all_features,
        "medians": {col: float(X[col].median()) for col in numerical_features},
        "categorical_features": categorical_features,
        "mape": float(np.mean(mapes))
    }
    
    joblib.dump(package, save_path)


def main():
    run_stage("1 Извлечение данных из Supabase", "__main__", "extract_from_db")
    run_stage("2 Чистка аномалий", "__main__", "clean_anomalies")
    run_stage("3 Обучение CatBoost модели", "__main__", "train_model")

if __name__ == "__main__":
    main()