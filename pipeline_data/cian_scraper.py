import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException


def parse_object_details(driver):
    details = {}
    wait = WebDriverWait(driver, 8)
    
    try:
        address_elements = driver.find_elements(By.CSS_SELECTOR, "[data-name='AddressItem']")
        if address_elements:
            details['Адрес'] = ", ".join([el.text.strip() for el in address_elements])
    except Exception as e:
        print(f"Ошибка адреса: {e}")

    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-name='OfferSummaryInfoLayout']")))
        items = driver.find_elements(By.CSS_SELECTOR, "[data-name='OfferSummaryInfoItem']")
        
        for item in items:
            try:
                text = item.text.strip()
                if '\n' in text:
                    key, value = text.split('\n', 1)
                    details[key.strip()] = value.strip()
            except:
                continue
    except (TimeoutException, Exception) as e:
        print(f"Детали не загрузились: {e}")
        
    return details


def run_scraper_for_rooms(room_type: str, max_pages: int = 50):
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    wait = WebDriverWait(driver, 10)

    room_params = {
        '1': 'room1=1', '2': 'room2=1', '3': 'room3=1', '4': 'room4=1',
        '5': 'room5=1', '6': 'room6=1', 'free': 'room9=1', 'studio': 'room7=1'
    }
    
    param = room_params.get(room_type, 'room1=1')
    output_file = f'cian_{room_type}_room.csv'

    headers = [
        'Название', 'Цена', 'Адрес', 'Общая площадь', 'Площадь кухни', 
        'Жилая площадь', 'Санузел', 'Высота потолков', 'Ремонт', 
        'Год постройки', 'Тип жилья', 'Балкон/лоджия', 'Вид из окон', 
        'Продаётся с мебелью', 'Отопление', 'Ссылка'
    ]

    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=headers, delimiter=';', extrasaction='ignore')
        writer.writeheader()

    offer_count = 0

    try:
        for page in range(1, max_pages + 1):
            print(f"\n[{room_type}-комн.] Страница {page}/{max_pages}")
            
            url = f"https://krasnodar.cian.ru/cat.php?deal_type=sale&engine_version=2&offer_seller_type%5B0%5D=2&offer_type=flat&region=4820&{param}&p={page}"
            driver.get(url)
            time.sleep(8) 

            offers = driver.find_elements(By.CSS_SELECTOR, "article[data-name='CardComponent']")
            if not offers:
                print("Объявлений больше нет или капча.")
                break

            for i in range(len(offers)):
                try:
                    current_offers = driver.find_elements(By.CSS_SELECTOR, "article[data-name='CardComponent']")
                    offer = current_offers[i]

                    try:
                        name = offer.find_element(By.CSS_SELECTOR, "span[data-mark='OfferSubtitle']").text.strip()
                    except NoSuchElementException:
                        try:
                            name = offer.find_element(By.CSS_SELECTOR, "[data-mark='OfferTitle']").text.strip()
                        except:
                            name = "Без названия"

                    price = offer.find_element(By.CSS_SELECTOR, "[data-mark='MainPrice']").text.strip()

                    link = offer.find_element(By.TAG_NAME, "a").get_attribute('href')

                    driver.execute_script(f"window.open('{link}', '_blank');")
                    driver.switch_to.window(driver.window_handles[1])
                    time.sleep(4)

                    full_details = parse_object_details(driver)

                    row = {
                        'Название': name,
                        'Цена': price,
                        'Ссылка': link,
                        **full_details
                    }

                    with open(output_file, 'a', newline='', encoding='utf-8-sig') as f:
                        writer = csv.DictWriter(f, fieldnames=headers, delimiter=';', extrasaction='ignore')
                        writer.writerow(row)

                    offer_count += 1
                    print(f"[{offer_count}] {name[:60]}...")

                except Exception as e:
                    print(f"Ошибка на объявлении {i+1}: {e}")
                finally:
                    if len(driver.window_handles) > 1:
                        driver.close()
                        driver.switch_to.window(driver.window_handles[0])

                time.sleep(1.5) 

    finally:
        driver.quit()

    print(f"\nСбор для {room_type} комнат завершён. Сохранено: {offer_count} объявлений")
    return output_file


if __name__ == "__main__":
    room_types = ['1', '2', '3', '4', '5', '6', 'free', 'studio']
    for rt in room_types:
        run_scraper_for_rooms(rt, max_pages=55)
        time.sleep(30) 