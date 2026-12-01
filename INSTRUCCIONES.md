# TaosHub (versión Python)

Servidor minimalista en Python (solo librería estándar) para compartir una carpeta en tu red local.

## Requisitos

- Python 3.9+
- Ninguna dependencia externa (solo librería estándar de Python).

## Uso

```bash
python app.py
```

Al arrancar, te pedirá por consola la ruta de la carpeta que quieres compartir
(si no existe, te preguntará si quieres crearla). Después, el servidor queda
disponible en:

```
http://localhost:8070
```

También puedes indicar la carpeta directamente como argumento, sin que te la
pregunte:

```bash
python app.py "D:/MiCarpetaCompartida"
```

## Funcionalidad

- **Navegar** por las carpetas y ficheros de la carpeta compartida.
- **Subir archivos** sueltos, o **subir una carpeta completa** conservando su
  estructura de subcarpetas.
- **Descargar** un fichero individual directamente, o una **carpeta completa
  como `.zip`**.

## Notas

- Sin autenticación: pensado para redes locales de confianza.
- Las carpetas se comprimen en memoria al descargarlas; para carpetas muy
  grandes esto puede consumir bastante RAM temporalmente.
