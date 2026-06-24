import sys
import time

def run_stage(stage_name, module_name, function_name, *args, **kwargs):

    try:
        module = __import__(module_name)
        func = getattr(module, function_name)
        result = func(*args, **kwargs)
        return result
    except Exception as e:
        print(f"Ошибка на этапе '{stage_name}': {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

def run_full_scraping():
    
    room_types = ['1', '2', '3', '4', '5', '6', 'free', 'studio']
    
    for rt in room_types:
        run_stage(f"1 Скрейпинг — {rt} комнат(ы)", "cian_scraper", "run_scraper_for_rooms", rt)
        time.sleep(40)

def main():
 
    run_full_scraping()
    run_stage("2 Объединение всех файлов", "merge_datasets", "merge_all_cian_files")
    run_stage("3 Приведение адресов к единому формату", "normalize_addresses", "normalize_addresses_stage")
    run_stage("4 Геокодирование адресов (ArcGIS)", "geocoding", "geocoding_stage")
    run_stage("5 Извлечение новых атрибутов", "new_attributes", "extract_new_attributes_stage")
    run_stage("6 Очистка датасета", "clean_dataset", "clean_dataset_stage")
    run_stage("7 Расстояния до центра, вокзала и аэропорта", "distances", "calculate_distances_stage")
    run_stage("8 Инфраструктура (школы, сады, парки и т.д.)", "search_infrastructure", "infrastructure_stage")
    run_stage("9 Загрузка в Supabase", "upload_data", "upload_excel_to_supabase")

if __name__ == "__main__":
    main()