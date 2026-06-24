from fastapi import APIRouter, HTTPException
import numpy as np
from typing import Dict, List

from backend.schemas import ApartmentPredictRequest
from backend.models import (
    model, 
    explainer, 
    all_features, 
    feature_labels,
    prepare_input_data,
)

router = APIRouter()

@router.post("/predict", tags=["Аналитика"])
def predict_price(req: ApartmentPredictRequest):
    if model is None or explainer is None:
        raise HTTPException(
            status_code=503, 
            detail="Модель не загружена"
        )

    try:
        input_data = prepare_input_data(req)

        predicted_log_res = model.predict(input_data)
        predicted_price = float(np.expm1(predicted_log_res[0]))

        shap_explanation = explainer(input_data)
        shap_values = shap_explanation[0].values
        base_value = float(shap_explanation.base_values[0])

        factors_up: List[Dict] = []
        factors_down: List[Dict] = []

        current_log = base_value

        for feature_name, shap_val in zip(all_features, shap_values):
            if abs(shap_val) < 0.001:  
                continue

            price_before = np.expm1(current_log)
            price_after = np.expm1(current_log + shap_val)
            contribution = int(price_after - price_before)

            if abs(contribution) <= 5000:
                continue

            user_val = input_data.iloc[0][feature_name]
            display_name = feature_labels.get(feature_name, feature_name)

            # Форматирование значения
            val_str = str(user_val)
            if isinstance(user_val, (int, float)):
                if any(x in feature_name.lower() for x in ['площадь', 'высота']):
                    val_str = f"{user_val:.1f} м²" if 'площадь' in feature_name.lower() else f"{user_val:.1f} м"
                elif 'расстояние' in feature_name.lower():
                    val_str = f"{int(user_val)} м"
                elif 'возраст' in feature_name.lower():
                    val_str = f"{int(user_val)} лет"

            contribution_str = f"{abs(contribution):,} ₽".replace(",", " ")

            if contribution > 0:
                factors_up.append({
                    'text': f"Параметр <b>{display_name}</b> со значением <b>{val_str}</b> увеличивает стоимость на <b>+{contribution_str}</b>",
                    'val': contribution
                })
            else:
                factors_down.append({
                    'text': f"Параметр <b>{display_name}</b> со значением <b>{val_str}</b> снижает стоимость на <b>-{contribution_str}</b>",
                    'val': abs(contribution)
                })

            current_log += shap_val

        return {
            "predicted_price": predicted_price,
            "factors_up": sorted(factors_up, key=lambda x: x['val'], reverse=True)[:5],
            "factors_down": sorted(factors_down, key=lambda x: x['val'], reverse=True)[:5]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при предсказании: {str(e)}")