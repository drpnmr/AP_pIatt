import joblib
import shap
import pandas as pd
import numpy as np
from typing import List, Dict

model = None
explainer = None
all_features: List[str] = []
medians: Dict = {}

feature_labels = {
    'Расстояние до центра (м)': 'Расстояние до центра',
    'Расстояние до вокзала (м)': 'Расстояние до вокзала',
    'Расстояние до аэропорта (м)': 'Расстояние до аэропорта',
    'Расстояние до парка (м)': 'Расстояние до парка',
    'Расстояние до школы (м)': 'Расстояние до школы',
    'Расстояние до детсада (м)': 'Расстояние до детского сада',
    'Расстояние до дет поликлиники (м)': 'Расстояние до детской поликлиники',
    'Расстояние до взр поликлиники (м)': 'Расстояние до взрослой поликлиники',
    'Расстояние до доп. образования (м)': 'Расстояние до доп. образования',

}

def load_ml_model(model_path: str = "models/house_price_model.pkl"):
    global model, explainer, all_features, medians
    
    try:
        package = joblib.load(model_path)
        model = package.get("model")
        all_features = package.get("features", [])
        medians = package.get("medians", {})

        explainer = shap.TreeExplainer(model)
        print("ML-модель и SHAP explainer успешно загружены")
    except Exception as e:
        print(f"Ошибка загрузки модели: {e}")
        raise


def prepare_input_data(req):
    input_dict = {
        'Район': req.district,
        'Микрорайон': req.microdistrict,
        'Ремонт': req.renovation,
        'Комнаты/Планировка': req.rooms,
        'Отопление': req.heating,
        'Продаётся с мебелью': req.is_furnished,
        'Вид из окон': req.view_from_windows,
        'Балкон/лоджия': req.balcony,
        'Санузел': req.bathroom,
        'Тип этажа': req.floor_type,
        'Тип жилья': req.housing_type,
        'Общая площадь': req.total_area,
        'Площадь кухни': req.calculated_kitchen_area,
        'Жилая площадь': req.calculated_living_area,
        'Доля кухни': req.kitchen_share_val,
        'Доля жилой площади': req.living_share_val,
        'Высота потолков': req.ceil_height,
        'Возраст дома': req.house_age,
        'Этаж': req.floor,
        'Этажность дома': req.total_floors,
        'Расстояние до центра (м)': req.dist_center,
        'Расстояние до вокзала (м)': req.dist_train_station,
        'Расстояние до аэропорта (м)': req.dist_airport,
        'Расстояние до парка (м)': req.dist_park,
        'Расстояние до школы (м)': req.dist_school_geo,
        'Расстояние до детсада (м)': req.dist_kinder,
        'Расстояние до дет поликлиники (м)': req.dist_child_clinic,
        'Расстояние до доп. образования (м)': req.dist_additional_edu,
        'Расстояние до взр поликлиники (м)': req.dist_adult_clinic,
        'Кол-во детсадов в радиусе 1 км': req.sub_kinder,
        'Кол-во парков в радиусе 1 км': req.sub_parks,
        'Кол-во школ в радиусе 1 км': req.sub_schools,
        'Кол-во мед. учреждений в радиусе 1 км': req.sub_med,
    }

    input_data = pd.DataFrame([input_dict])

    for col in all_features:
        if col not in input_data.columns:
            input_data[col] = medians.get(col, 0)

    return input_data[all_features]
