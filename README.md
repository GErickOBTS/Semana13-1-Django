# Catálogo de Productos — Práctica Django 5.x

Aplicación web desarrollada con **Django 5.x** aplicando el patrón **MTV** (Model-Template-View), como práctica de la Semana 12. Implementa enrutamiento con `urls.py`, vistas basadas en función (FBV) y en clase (CBV), herencia de plantillas, y un modelo persistido en SQLite mediante el ORM de Django.

## Objetivo de la práctica

Construir una aplicación funcional que permita validar el ciclo solicitud-respuesta, la migración de base de datos, y preparar la estructura para formularios, admin y sesiones (próxima semana).

## Tecnologías

- Python 3.11+
- Django 5.x
- Django REST Framework
- django-cors-headers
- drf-spectacular
- django-filter
- SQLite (base de datos por defecto)
- python-decouple (manejo de variables de entorno)

## Estructura del proyecto

```
practica_django/
├── manage.py
├── config/              # Configuración del proyecto
│   ├── settings.py
│   └── urls.py
├── catalogo/             # App principal
│   ├── models.py         # Modelo Producto
│   ├── views.py           # FBV (home) y CBV (ProductoListView)
│   ├── urls.py            # Rutas con name= para {% url %}
│   └── templates/
│       └── catalogo/
│           ├── base.html
│           ├── home.html
│           └── catalogo.html
├── requirements.txt
├── .env.example
└── .gitignore
```

## Instalación y configuración local

1. Clonar el repositorio:

   ```bash
   git clone <url-del-repositorio>
   cd practica_django
   ```

2. Crear y activar entorno virtual:

   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Linux/Mac
   venv\Scripts\Activate.ps1  # Windows PowerShell
   ```

3. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```

4. Configurar variables de entorno:

   ```bash
   cp .env.example .env
   ```

   Editar `.env` y completar `SECRET_KEY` con una clave propia (puede generarse con `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`).

5. Aplicar migraciones:

   ```bash
   python manage.py migrate
   ```

6. (Opcional) Poblar datos de prueba vía shell:

   ```bash
   python manage.py shell
   ```
   ```python
   from catalogo.models import Producto
   Producto.objects.create(nombre="Laptop", precio=899.99, stock=10)
   ```

7. Ejecutar el servidor de desarrollo:

   ```bash
   python manage.py check
   python manage.py runserver
   ```

## Rutas disponibles

| Ruta | Nombre | Vista | Descripción |
|------|--------|-------|-------------|
| `/` | `catalogo:home` | FBV (`home`) | Página de inicio con conteo de productos |
| `/productos/` | `catalogo:producto_list` | CBV (`ProductoListView`) | Listado de productos disponibles |
| `/api/productos/` | `catalogo:producto-list` | DRF ViewSet | API pública de productos |
| `/api/schema/` | `schema` | drf-spectacular | OpenAPI schema JSON |
| `/api/docs/` | `swagger-ui` | Swagger UI | Documentación interactiva |
| `/api/redoc/` | `redoc` | ReDoc | Documentación alternativa |

## Conceptos aplicados

- **MTV**: separación entre Modelo, Plantilla y Vista.
- **ORM**: definición del modelo `Producto` y persistencia en SQLite.
- **QuerySets y lazy evaluation**: uso de `objects.all()` y `objects.filter()`.
- **Herencia de plantillas**: `base.html` con bloques reutilizables por `home.html` y `catalogo.html`.
- **Resolución de URLs por nombre**: uso de `{% url %}` en lugar de rutas hardcodeadas.

## Notas de seguridad

- La `SECRET_KEY` y `DEBUG` se gestionan mediante variables de entorno (`.env`, no versionado).
- `db.sqlite3` y `venv/` están excluidos del control de versiones (ver `.gitignore`).
- En producción, `DEBUG` debe ser `False` y `ALLOWED_HOSTS` debe restringirse a los dominios reales.