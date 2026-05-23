# Sistema de inspección de paneles solares

Sistema de detección, clasificación y gestión de mantenimiento de paneles solares fotovoltaicos a partir de ortomosaicos térmicos. Incluye:

- **Backend** (FastAPI + SQLite): API y generación de informes PDF.
- **Frontend** (React + Vite): visualizador web con mapa geográfico, métricas y gestión de mantenimiento.
- **App de escritorio** (PyQt6): análisis local con detección YOLO, clasificación de fallas y edición de mantenimiento.

## Requisitos

- **Python 3.12**
- **Node.js 18+** y npm
- Windows / Linux / macOS

## Estructura del proyecto

```
1/
├── backend/        # FastAPI — API REST + generador de PDF
├── frontend/       # React + Vite — visualizador web
└── paneles/        # App PyQt6 — detección y análisis local
```

## Datos externos (no incluidos en el repo)

Los ortomosaicos, dataset de entrenamiento y modelos pre-entrenados son pesados y **no se versionan en Git**. Descárgalos desde:

> 📦 **Link de descarga**: `{PEGA_AQUI_TU_LINK_DE_DRIVE}`

Estructura esperada después de descargar:

```
1/
├── ortomosaicos finales/   # .tiff / .jpg de ortomosaicos
├── paneles/
│   ├── dataset/            # Dataset de entrenamiento YOLO
│   └── models/
│       └── best.pt         # Pesos del modelo YOLO entrenado
```

## Instalación

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1     # Windows
# source venv/bin/activate       # Linux / macOS
pip install -r requirements.txt
```

### 2. Frontend (React)

```powershell
cd frontend
npm install
```

### 3. App de escritorio (PyQt6)

```powershell
cd paneles
python -m venv venv310
.\venv310\Scripts\Activate.ps1   # Windows
# source venv310/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

> Para entrenar tus propios modelos (`src/training/`), descomenta las dependencias opcionales en `requirements.txt` o instálalas a mano: `pip install scikit-learn matplotlib seaborn pandas scipy`
>
> **GPU NVIDIA**: si quieres aceleración CUDA, en vez del `torch` por defecto (CPU) instala la versión correcta desde [pytorch.org](https://pytorch.org/get-started/locally/) antes de correr `pip install -r requirements.txt`.

## Cómo ejecutar (3 terminales)

### Terminal 1 — Backend API (`:8000`)

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn main:app --reload --port 8000
```

Verifica que responde en http://127.0.0.1:8000/api/projects

### Terminal 2 — Frontend web (`:5173`)

```powershell
cd frontend
npm run dev
```

Abre http://localhost:5173/

### Terminal 3 — App de escritorio

```powershell
cd paneles
.\venv310\Scripts\Activate.ps1
python app.py
```

## Modo producción (frontend servido por FastAPI)

Si quieres que el frontend se sirva desde el mismo puerto del backend (útil para deploy o demos):

```powershell
cd frontend
npm run build                    # genera frontend/dist/
```

Luego, con solo el backend corriendo, abre **http://127.0.0.1:8000/** (no `:5173`). FastAPI sirve la web automáticamente.

## Funcionalidades

### App de escritorio
- Carga de ortomosaicos (`.tiff`, `.jpg`, `.png`) con georreferencia.
- Detección automática de paneles con YOLO + clasificación de fallas (Bueno, Hotspots, GTA, String, suciedad).
- Edición manual del estado de cada panel.
- Gestión de mantenimiento (enviar a mantenimiento / marcar como arreglado) con historial fechado.
- Vista de mapa Leaflet con georreferencia GPS.
- Exportación de informe PDF.

### Visualizador web
- Listado de proyectos analizados.
- Visor con zoom/pan sobre el ortomosaico, paneles coloreados por estado.
- Vista alternativa de geolocalización (mapa Leaflet + OpenStreetMap).
- Filtros por estado y por mantenimiento.
- Edición de estado y mantenimiento desde el modal del panel.
- Métricas y gráficos de distribución.
- Exportación PDF.

### PDF de informe
- Portada, resumen ejecutivo, metodología, glosario.
- Tabla de resultados por estado.
- Imagen del ortomosaico procesado.
- Registro detallado de daños por categoría (límite 30 paneles por sección).
- **Registro de paneles en mantenimiento** con fecha de asignación.
- Recomendaciones técnicas por tipo de falla.

## Notas

- La base de datos `test.db` se crea automáticamente al iniciar el backend.
- La app de escritorio guarda los proyectos en el backend a través de su API. Asegúrate de tener el backend corriendo antes de crear un análisis nuevo.
- Las rutas a ortomosaicos se guardan como absolutas en la base de datos. Si mueves o renombras los archivos, los proyectos antiguos no podrán cargar la imagen.

## Licencia

`{COMPLETAR}`
