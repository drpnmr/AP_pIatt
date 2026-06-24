import pandas as pd
import re

MICRODISTRICT_MAPPING = {
    'Хлопчато-Бумажный Комбинат': 'ХБК',
    'Хлопчатобумажный Комбинат': 'ХБК',
    'Хлопчато бумажный': 'ХБК',
    'Хлопчатобумажный': 'ХБК',
    'Сельскохозяйственный институт': 'СХИ',
    'Сельхозинститут': 'СХИ',
    'мкр. Аврора': 'Аврора',
    'Кожевенный завод': 'Кожзавод',
    'Фестивальный микрорайон': 'Фестивальный',
    'мкр. Черемушки': 'Черемушки',
    'Завод измерительных приборов': 'ЗИП',
    'Музыкальный микрорайон': 'Музыкальный',
    '': 'Центральный',
}

def normalize_microdistrict(mkr_text):
    if pd.isna(mkr_text) or not isinstance(mkr_text, str):
        return ""
    
    clean = re.sub(r'\s+', ' ', mkr_text.strip())
    clean_lower = clean.lower()
    
    for variant, standard in MICRODISTRICT_MAPPING.items():
        if variant.lower() in clean_lower:
            return standard
    return clean


def extract_microdistrict(addr):
    if pd.isna(addr):
        return ""
    match = re.search(r'([^,]+?(?:микрорайон|мкр\.?|МКР|ЖК|жилой комплекс|район|округ)[^,]*)', 
                      str(addr), re.IGNORECASE)
    if match:
        mkr = match.group(1).strip()
        mkr = re.sub(r'(?i)\b(микрорайон|мкр\.?|МКР|ЖК|жилой комплекс|район|округ)\b', '', mkr)
        mkr = re.sub(r'^[\s\.\,\-]+|[\s\.\,\-]+$', '', mkr)
        
        return re.sub(r'\s+', ' ', mkr).strip()
    return ""


def normalize_address(address):
    if pd.isna(address) or not isinstance(address, str) or len(address.strip()) < 3:
        return address
    
    text = " " + address.strip() + " "

    street = ""
    street_patterns = [
        r'ул\.\s*([А-Яа-яЁё0-9\s\.\-\']+?)(?:,|\s|$)',           
        r'([А-Яа-яЁё0-9\s\.\-\']+?)\s+улица',                    
        r'([А-Яа-яЁё0-9\s\.\-\']+?)\s*(улица|ул\.|проспект|бульвар)', 
        r'([А-Яа-яЁё0-9\s\.\-\']+?)\s*,\s*[\d]+'                   
    ]
    
    for pattern in street_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            name_part = match.group(1).strip()
            name_part = re.sub(r'^(ул\.|улица|пр-кт|пер\.)\s*', '', name_part, flags=re.IGNORECASE)
            name_part = re.sub(r'(?i)\b(им\.|имени|в\s*память|героя|памяти)\s*', '', name_part)
            name_part = re.sub(r'^\s*[-.\s]+', '', name_part)
            name_part = re.sub(r'\s+', ' ', name_part).strip()
            
            if name_part and len(name_part) > 3:
                stype = 'улица'
                type_match = re.search(r'(улица|проспект|бульвар|переулок|проезд|шоссе)', text, re.IGNORECASE)
                if type_match:
                    stype = type_match.group(1).lower()
                street = f"{name_part} {stype}".strip()
                break

    house = ""
    house_patterns = [
        r'(?:дом|д\.|№)?\s*([\d]+[а-яА-Я]?(?:/[а-яА-Я\d]+)?)',
        r',\s*([\d]+[а-яА-Я]?)(?:,|\s|$)',
        r'([\d]+[а-яА-Я]?)\s*(?:,|$)',
    ]
    for pat in house_patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match and match.group(1):
            house = match.group(1).strip()
            break

    microdistrict = extract_microdistrict(address)
    normalized_mkr = normalize_microdistrict(microdistrict)

    parts = []
    if street:
        parts.append(street)
    if house:
        parts.append(house)
    if normalized_mkr:
        parts.append(normalized_mkr)
    
    parts.extend(["Краснодар", "Краснодарский край"])
    
    normalized = ", ".join([p for p in parts if p])
    normalized = re.sub(r',\s*,', ',', normalized).strip()
    normalized = re.sub(r'\s+', ' ', normalized)

    return normalized


def normalize_addresses_stage(input_file="cian_full_merged.csv", output_file="cian_full_merged_normalized.csv"):
    
    df = pd.read_csv(input_file, sep=';', encoding='utf-8-sig')
    df['Микрорайон'] = df['Адрес'].apply(lambda x: normalize_microdistrict(extract_microdistrict(x)))
    df['Адрес'] = df['Адрес'].apply(normalize_address)
    df.to_csv(output_file, sep=';', index=False, encoding='utf-8-sig')
    
    return df


if __name__ == "__main__":
    normalize_addresses_stage()