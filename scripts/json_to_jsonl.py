import json

with open('entidades.json', encoding='utf-8') as json_file:
    data = json.load(json_file)

# with open('entidades.jsonl', 'w', encoding='utf-8') as jsonl_file:
#     for item in data:
#         json.dump(item, jsonl_file, ensure_ascii=False)
#         jsonl_file.write('\n')

unique_entidades = {}

with open('entidades_unique.jsonl', 'w', encoding='utf-8') as jsonl_file:
    for item in data:
        if 'entidad_nombre' not  in item:
            continue

        if item['entidad_id'] in unique_entidades:
            continue

        json.dump(item, jsonl_file, ensure_ascii=False)
        jsonl_file.write('\n')

        unique_entidades[item['entidad_id']] = True
