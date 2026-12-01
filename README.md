# 📂 TaosDrive — Compartición de Carpetas en Red Local

> **Servidor ligero en Python (cero dependencias externas) para compartir cualquier carpeta en tu red local y acceder desde otro ordenador, tablet o móvil.**

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(Stdlib_Only)-22c55e?style=for-the-badge)
![Platform](https://img.shields.io/badge/OS-Windows_%7C_macOS_%7C_Linux-0ea5e9?style=for-the-badge)

</div>

---

## 📸 Vista Previa

<p align="center">
  <img src="./docs/screenshot.png" width="85%" alt="Interfaz web de TaosDrive" />
</p>

---

## ✨ Características Principales

- **Arranque con doble clic**: Ejecuta `start_taosdrive.bat` en Windows o `start_taosdrive.command` en macOS y se abrirá automáticamente el navegador.
- **Carpeta `Downloads` por defecto**: En Windows, macOS y Linux comparte automáticamente tu carpeta `Downloads` / `Descargas` nada más arrancar, sin configuración previa. Puedes cambiarla en cualquier momento desde el enlace **Cambiar carpeta** en la interfaz web (se guarda en `config.json`).
- **IP de red local visible y copiable**: Tanto en la consola como en la barra superior de la web se muestra la URL exacta con tu IP local (`http://192.168.x.x:8070`) y un botón **Copiar URL** para abrirla fácilmente desde otro equipo de tu red.
- **Gestión completa desde el navegador**:
  - Navegación por carpetas con vista de **lista** o **cuadrícula**.
  - Subida de **archivos sueltos** o **carpetas completas** (botón o arrastrar y soltar).
  - Descarga directa de archivos y descarga de **carpetas completas comprimidas en `.zip`**.
- **Cero dependencias externas**: Funciona únicamente con la librería estándar de Python 3.9+.

---

## 🚀 Inicio Rápido

### Opción 1: Doble clic
- **Windows:** Haz doble clic en **`start_taosdrive.bat`**.
- **macOS:** Haz doble clic en **`start_taosdrive.command`** *(la primera vez, si macOS pide permiso de ejecución: `chmod +x start_taosdrive.command`)*.

### Opción 2: Terminal
```bash
python app.py
```

También puedes indicar una carpeta concreta al arrancar o evitar que abra el navegador automáticamente:
```bash
python app.py "D:/MiCarpetaCompartida" --no-browser
```

---

## 🗂️ Estructura del Proyecto

```text
TaosDrive/
├── app.py                   # Servidor HTTP y API REST (librería estándar de Python)
├── start_taosdrive.bat      # Lanzador con doble clic para Windows
├── start_taosdrive.command  # Lanzador con doble clic para macOS
├── start_taosdrive.sh       # Lanzador para Linux / macOS
├── templates/               # Vistas HTML (explorador principal y asistente /setup)
└── static/                  # Lógica frontend (app.js, setup.js) y estilos (style.css)
```

---

## 📝 Notas

- **Uso en red local de confianza:** No incluye sistema de login; está pensado para compartir archivos rápidamente dentro de casa o de la oficina.
- **Descarga de carpetas en ZIP:** Se comprimen en memoria al vuelo, por lo que para carpetas muy grandes conviene tener RAM suficiente disponible.

---

*Desarrollado por [José Manuel Heredia (Taos)](https://github.com/JoseMHR).*
