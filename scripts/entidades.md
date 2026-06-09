`entidades.json` es el listado de entidades y unidades de compra extraidas de https://www.guatecompras.gt/info/listaentidadesc.aspx utlizando el script `crawler_entidades.js`.

Una entidad puede tener multiples unidades de compras, ejemplo la "Secretaria de control y transparencia", un error de este listado es que incluye unidades inhabilitadas sin ninguna distición. Pendiente corregir.

```
[
    {
        "entidad_nombre": "SECRETARIA DE CONTROL Y TRANSPARENCIA",
        "entidad_id": "1219",
        "unidad_id": "1",
        "nombre": "SECRETARIA DE CONTROL Y TRANSPARENCIA",
        "url": "https://www.guatecompras.gt/compradores/consultaDetUni.aspx?iEnt=1219&iUnt2=1&iUnt=0&iTipo=4"
    },
    {
        "entidad_nombre": "SECRETARIA DE CONTROL Y TRANSPARENCIA",
        "entidad_id": "1219",
        "unidad_id": "2",
        "nombre": "UNIDAD COMPRAS2",
        "url": "https://www.guatecompras.gt/compradores/consultaDetUni.aspx?iEnt=1219&iUnt2=2&iUnt=0&iTipo=4"
    }
]
```

Hallazgo clave sobre el match:
  El buyer.id en OCDS usa el esquema GT-NIT (NIT tributario), pero el campo parties[].identifier con scheme: GT-GCUC codifica directamente {entidad_id}-{unidad_id} de GuateCompras. Esto dio cobertura del 98.9% sin necesidad de match por
   nombre.

  Resultado final (entidades_unspsc_familias_2026.csv):
  - 487 filas — una por entidad compradora
  - 362 columnas — 3 metadata + 359 familias UNSPSC
  - nombre_entidad — nombre del comprador (OCDS)
  - entidad_id — ID numérico de GuateCompras (del GT-GCUC)
  - nombre_hash — SHA-1(10) del nombre normalizado, reproducible con la función hacer_hash()
  - XXXX – Nombre Familia — conteo de ítems comprados en esa familia

  Por qué el match por nombre era bajo (11.5%): el OCDS buyer.name es el nombre institucional (ej. "MINISTERIO DE SALUD PÚBLICA"), pero entidades.jsonl contiene los nombres de las unidades compradoras internas (ej. "CEMENTERIO
  NACIONAL", "DIRECCIÓN DE REGULACIÓN..."). El GT-GCUC resuelve esto correctamente al nivel de entidad.


Listado de categorias desde https://www.latamcompra.com/blog/codigos-unspsc#listado