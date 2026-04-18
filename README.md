# MediaTracer

Aplicación web para búsqueda inversa de archivos multimedia (imágenes, audio y video).
Construida con Django + PostgreSQL bajo arquitectura MVC.

## Tecnologías

- **Backend:** Python 3.10+ / Django 4.2
- **Base de datos:** PostgreSQL
- **Arquitectura:** MVC (Model-View-Controller)
- **APIs externas:** Google Cloud Vision, TinEye, ACRCloud

## Estructura del proyecto (MVC)

```
mediatracer/
├── apps/
│   ├── search/
│   │   ├── models.py        ← MODEL: MediaFile, SearchResult
│   │   ├── views.py         ← CONTROLLER: SearchController, ResultController, HistoryController
│   │   ├── services.py      ← Lógica de APIs externas
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── templates/search/
│   │       ├── home.html    ← VIEW: formulario principal
│   │       ├── results.html ← VIEW: resultados
│   │       └── history.html ← VIEW: historial
│   └── users/
│       ├── views.py         ← CONTROLLER: autenticación
│       └── templates/users/
│           ├── login.html
│           ├── register.html
│           └── profile.html
├── mediatracer/
│   ├── settings.py
│   └── urls.py
├── templates/
│   └── base.html
├── manage.py
├── requirements.txt
└── .env.example
```

## Instalación

### 1. Clonar y preparar entorno

```bash
git clone <tu-repo>
cd mediatracer
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env
# Edita .env con tus credenciales
```

### 3. Crear base de datos PostgreSQL

```bash
psql -U postgres
CREATE DATABASE mediatracer_db;
\q
```

### 4. Aplicar migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Crear superusuario

```bash
python manage.py createsuperuser
```

### 6. Ejecutar el servidor

```bash
python manage.py runserver
```

Accede en: http://localhost:8000

Panel admin: http://localhost:8000/admin

## APIs externas necesarias

| API | Para qué | Obtener en |
|-----|----------|------------|
| Google Cloud Vision | Búsqueda inversa de imágenes | console.cloud.google.com |
| TinEye | Búsqueda inversa de imágenes | services.tineye.com |
| ACRCloud | Reconocimiento de audio/video | console.acrcloud.com |

## Despliegue en producción

Para publicar en Render, Railway o Heroku:

```bash
# Recolectar archivos estáticos
python manage.py collectstatic

# Cambiar en .env:
DEBUG=False
ALLOWED_HOSTS=tu-dominio.com
```

## Autor

Desarrollado como proyecto final universitario.
Registro de derechos de autor: DNDA Colombia
https://registroenlinea.gov.co/portal.aspx
