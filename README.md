# Web scraping de cafeteras en Mercado Libre Colombia

[![CI/CD](https://github.com/duvandeguerra/web-scrapping/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/duvandeguerra/web-scrapping/actions/workflows/ci-cd.yml)

Extracción, limpieza y análisis de datos públicos de cafeteras de hogar e insumos de café en Mercado Libre Colombia, con una aplicación web, pruebas automatizadas y despliegue continuo.

**Aplicación web:** https://cafeteras-ml.onrender.com
**Resultados publicados:** https://duvandeguerra.github.io/web-scrapping/

## Introducción

El proyecto reúne precios, descuentos, calificaciones, envío, especificaciones técnicas y resúmenes de opiniones para comparar cafeteras de cápsulas con cafeteras de café en grano o molido, y responder qué tipo de cafetera tiene mejor relación costo-beneficio para una familia.

| Herramienta | Uso en el proyecto |
|---|---|
| **Selenium** | Abre en vivo las fichas de producto y guarda su HTML (solo en local) |
| **BeautifulSoup** | Analiza los listados y fichas guardados (módulo `scraping/`) |
| **Scrapy** | Procesa los listados guardados y exporta a CSV |
| **pandas** | Limpia los datos y calcula el costo por taza (`scraping/limpieza.py`) |
| **Flask** | Presenta los resultados en una aplicación web (`app/`) |
| **Docker y Render** | Empaquetan y publican la aplicación |
| **GitHub Actions** | Prueban, construyen y despliegan cada cambio |

## Aplicación web

| Ruta | Descripción |
|---|---|
| `/` | Resumen: costo por taza, precio de las máquinas y precios por categoría |
| `/calculadora?personas=2&tazas=2` | Gasto mensual, total del primer año y gasto acumulado para una familia |
| `/productos` | Fichas de producto con precio, calificación y resumen de opiniones |
| `/api/costos` | Costos calculados, en JSON |
| `/api/comparar?personas=2&tazas=2` | Comparación para una familia, en JSON |
| `/salud` | Estado del servicio y versión desplegada (SHA del commit) |

Los parámetros `personas` y `tazas` aceptan valores de 1 a 10; los valores fuera de rango se ajustan al límite más cercano.

## Estructura del proyecto

```
web-scrapping/
├── .github/workflows/ci-cd.yml   Pipeline de CI/CD
├── app/
│   ├── __init__.py               Aplicación Flask (create_app)
│   ├── templates/                Plantillas HTML
│   └── static/estilos.css
├── scraping/
│   ├── parsers.py                Funciones de extracción con BeautifulSoup
│   ├── pipeline.py               Genera el CSV y valida la calidad
│   └── limpieza.py               Limpieza de datos y costo por taza
├── scripts/
│   ├── selenium_fichas.py        Fichas en vivo con Selenium (solo local)
│   ├── selenium_listado.py       Intento de listados en vivo (bloqueado por el sitio)
│   └── scrapy_spider.py          Listados con Scrapy
├── tests/                        Pruebas automatizadas (pytest)
├── html/                         Páginas guardadas (8 listados y 25 fichas)
├── datos/                        Resultados (CSV y JSON)
├── informe.ipynb                 Notebook de análisis de resultados
├── Dockerfile                    Imagen de la aplicación
├── .dockerignore
├── render.yaml                   Configuración del servicio en Render
├── pyproject.toml                Configuración de pytest y ruff
├── requirements.txt              Dependencias de desarrollo
└── requirements-app.txt          Dependencias de producción
```

## Requisitos

- Python 3.14 o superior
- Git
- Google Chrome (solo para los scripts de Selenium)
- Docker (opcional, para probar la imagen en local)

## Instalación

```bash
git clone https://github.com/duvandeguerra/web-scrapping.git
cd web-scrapping
python -m venv venv
```

Activar el entorno virtual:

| Sistema | Comando |
|---|---|
| Windows (PowerShell) | `.\venv\Scripts\Activate.ps1` |
| Windows (cmd) | `venv\Scripts\activate` |
| macOS / Linux | `source venv/bin/activate` |

```bash
pip install -r requirements.txt
```

## Uso

```bash
# Generar los datos a partir de las páginas guardadas
python -m scraping.pipeline
scrapy runspider scripts/scrapy_spider.py -L INFO

# Ejecutar el notebook y generar la página de resultados
jupyter nbconvert --to html --execute informe.ipynb --output index.html --output-dir site --ExecutePreprocessor.kernel_name=python3
```

El notebook también puede abrirse en Jupyter o VS Code y ejecutarse celda por celda.

Ejecutar la aplicación web con el servidor de desarrollo (funciona en Windows, macOS y Linux):

```bash
flask --app app run --debug
```

La aplicación queda en http://127.0.0.1:5000. Para ejecutarla igual que en producción, con Docker:

```bash
docker build -t cafeteras .
docker run -p 8000:8000 cafeteras
```

La aplicación queda en http://localhost:8000.

Opcional, solo en local (requiere Chrome e internet):

```bash
python scripts/selenium_fichas.py
```

## Pruebas

```bash
ruff check scraping app tests
pytest -v
```

| Archivo | Pruebas | Qué verifican |
|---|---|---|
| `tests/test_parsers.py` | 18 | Extracción de listados y fichas, errores ya corregidos (selector de envío renombrado, confusión entre fichas y listados) y los 8 listados reales |
| `tests/test_limpieza.py` | 17 | Lectura de cantidades de cápsulas y gramos, limpieza, costo por taza y comparación de costos |
| `tests/test_app.py` | 7 | Páginas, API, endpoint de salud y validación de parámetros |

## Automatización

El pipeline está definido en [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) y se ejecuta en cada push y pull request hacia `main`, o manualmente desde la pestaña Actions. Tiene cinco trabajos:

```
                ┌──> Imagen Docker (CI) ──────> Desplegar aplicación (Render)
Pruebas (CI) ───┤
                └──> Generar datos e informe ──> Publicar informe (Pages)
```

| Trabajo | Cuándo se ejecuta | Qué hace |
|---|---|---|
| **Pruebas (CI)** | En cada push y pull request | Instala el proyecto en una máquina limpia, revisa el estilo con `ruff` y ejecuta las pruebas con `pytest` |
| **Imagen Docker (CI)** | Si las pruebas pasan | Construye la imagen, arranca un contenedor y comprueba que `/salud` responde |
| **Generar datos e informe** | Solo en `main`, si las pruebas pasan | Regenera los datos con BeautifulSoup y Scrapy, valida que el precio esté completo en al menos el 95 % de los registros y ejecuta el notebook |
| **Publicar informe (Pages)** | Después de la construcción | Publica el notebook en HTML y los datos en GitHub Pages |
| **Desplegar aplicación (Render)** | Solo en `main`, si la imagen pasa | Solicita el despliegue a Render y espera hasta que `/salud` muestre la versión del commit |

En los pull requests solo se ejecutan los dos trabajos de CI; nunca se despliega desde una rama.

### Secretos y variables de GitHub

Se configuran en **Settings → Secrets and variables → Actions**.

| Nombre | Tipo | Uso |
|---|---|---|
| `RENDER_DEPLOY_HOOK_URL` | Secreto | URL que ordena un despliegue en Render |
| `APP_URL` | Variable | URL pública de la aplicación, sin barra final |

### Protección de la rama `main`

Un ruleset de GitHub aplica a todos los usuarios, incluido el administrador:

- Todo cambio entra por pull request, fusionado con *merge commit*.
- Los chequeos **Pruebas (CI)** e **Imagen Docker (CI)** deben pasar antes de fusionar.
- No se permiten push forzados ni borrar la rama.

## Despliegue

La aplicación se despliega en **Render**, en un servicio web con plan gratuito construido desde el `Dockerfile`. La configuración está en [`render.yaml`](render.yaml):

| Parámetro | Valor | Motivo |
|---|---|---|
| `runtime` | `docker` | Se usa la misma imagen que el pipeline probó |
| `plan` | `free` | Plan gratuito |
| `region` | `virginia` | Región más cercana a Colombia |
| `branch` | `main` | Solo se despliega lo integrado mediante pull request |
| `healthCheckPath` | `/salud` | La versión nueva recibe tráfico solo si responde; la anterior sigue activa mientras tanto |
| `autoDeployTrigger` | `off` | El despliegue lo ordena GitHub Actions después de las pruebas |

### Variables de entorno

| Variable | Origen | Descripción |
|---|---|---|
| `PORT` | Render | Puerto en el que escucha Gunicorn (8000 por defecto en la imagen) |
| `GRAMOS_POR_TAZA` | `render.yaml` | Gramos de café por taza para el cálculo (por defecto 8) |
| `WEB_CONCURRENCY` | `render.yaml` | Número de procesos de Gunicorn |
| `RENDER_GIT_COMMIT` | Render, automática | SHA del commit desplegado; se muestra en `/salud` |
| `APP_VERSION` | Pipeline | Versión usada en la prueba de humo del contenedor |
| `RUTA_DATOS` | Opcional | Carpeta de datos, si es distinta de `datos/` |

### Proceso de despliegue

1. Un pull request se fusiona en `main` después de pasar los chequeos.
2. El pipeline vuelve a ejecutar las pruebas y la prueba de la imagen sobre `main`.
3. El trabajo de despliegue envía una petición al deploy hook de Render.
4. Render construye la imagen; durante la construcción se generan los datos desde `html/`.
5. Cuando `/salud` responde, Render dirige el tráfico a la versión nueva.
6. El pipeline consulta `/salud` cada 15 segundos hasta que la versión coincide con el SHA del commit, con un máximo de 15 minutos.

### Configuración inicial (una sola vez)

1. En Render: **New → Blueprint**, conectar este repositorio y aplicar `render.yaml`.
2. Copiar el deploy hook en **Settings → Deploy Hook** del servicio y guardarlo en GitHub como el secreto `RENDER_DEPLOY_HOOK_URL`.
3. Guardar la URL pública del servicio en GitHub como la variable `APP_URL`.

### Despliegue manual y reversión

- **Volver a desplegar:** en GitHub, **Actions → CI/CD → Run workflow** sobre `main`.
- **Revertir un cambio:** `git revert <commit>` en una rama nueva y fusionarla con un pull request; el pipeline despliega la versión corregida.
- **Reversión inmediata:** en Render, pestaña **Events**, elegir un despliegue anterior y usar **Rollback**.

### Limitaciones del plan gratuito

El servicio se suspende después de un período sin visitas. La primera petición posterior tarda alrededor de un minuto mientras se reinicia; las siguientes responden con normalidad.

## Flujo de trabajo

1. Crear una rama desde `main` con un prefijo según el tipo de cambio.
2. Hacer commits pequeños con mensajes descriptivos.
3. Verificar en local con `ruff check scraping app tests` y `pytest -v`.
4. Subir la rama y abrir un pull request hacia `main`.
5. Fusionar con *merge commit* cuando los chequeos **Pruebas (CI)** e **Imagen Docker (CI)** estén en verde.

| Prefijo | Uso | Ejemplo de rama |
|---|---|---|
| `feat` | Funcionalidad nueva | `feat/app-web` |
| `fix` | Corrección | — |
| `refactor` | Reorganización sin cambiar el resultado | `refactor/modulo-parsers` |
| `test` | Pruebas | `test/pruebas-parsers` |
| `build` | Imagen y dependencias | `build/docker` |
| `ci` / `cd` | Pipeline de integración o despliegue | `cd/despliegue-render` |
| `infra` | Configuración de la infraestructura | `infra/render` |
| `docs` | Documentación | `docs/readme-ea3` |
| `chore` | Datos, dependencias y mantenimiento | — |

Los mensajes de commit usan el mismo prefijo, por ejemplo: `refactor: extraer funciones de parsing a un módulo`.

## Datos y limitaciones

Mercado Libre redirige el tráfico automatizado a una verificación de cuenta: las peticiones directas se bloquean siempre, y Selenium solo accede a las fichas de producto. Esa protección no se evade. Por eso:

- Las **fichas** se descargan con Selenium en local.
- Los **listados** se guardan manualmente desde el navegador con el nombre `<tipo>_p<página>.html`.
- El **pipeline no hace scraping en vivo**: trabaja sobre las páginas guardadas en `html/`, lo que hace reproducibles los resultados. La imagen Docker también genera sus datos a partir de esas páginas.

| Archivo | Contenido |
|---|---|
| `datos/datos_beautifulsoup.csv` | Publicaciones de listado extraídas con BeautifulSoup |
| `datos/datos_scrapy.csv` | Publicaciones de listado extraídas con Scrapy |
| `datos/fichas_selenium.json` | Fichas con especificaciones, calificación y resumen de IA |

El costo por taza se calcula con dos supuestos: una cápsula por taza y 8 gramos de café en grano o molido por taza (configurable con `GRAMOS_POR_TAZA`). Las publicaciones cuyo título no indica la cantidad de cápsulas o gramos no se incluyen en el cálculo.

Para agregar datos: guardar nuevos listados en `html/` con el patrón de nombre indicado, o agregar URLs al diccionario `PRODUCTOS` de `scripts/selenium_fichas.py`.

Solo se usa información pública de productos, sin datos personales. Para un uso a mayor escala, la vía recomendada es la API oficial de Mercado Libre.

## Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ERROR: no se extrajo ningún registro de html/` | Faltan los listados o no cumplen el patrón de nombre | Verificar que existan archivos `<tipo>_p<página>.html` directamente en `html/` |
| 0 publicaciones en un listado | Cambiaron las clases CSS del sitio | Inspeccionar la página y actualizar `SEL` en `scraping/parsers.py` |
| Redirección a `/gz/account-verification` | Protección del sitio contra tráfico automatizado | Usar páginas guardadas |
| `Invalid workflow file` en GitHub Actions | Sangría incorrecta en el archivo YAML | Las claves `name`, `on`, `permissions`, `concurrency` y `jobs` deben empezar en la columna 1 |
| `gunicorn` no arranca en Windows | Gunicorn no es compatible con Windows | Usar `flask --app app run` o Docker |
| El trabajo de Render falla en la verificación | Secreto o variable incorrectos, o construcción lenta | Revisar `RENDER_DEPLOY_HOOK_URL` y `APP_URL` (sin barra final) y los logs del servicio en Render |
| La aplicación tarda en responder | El servicio gratuito estaba suspendido | Esperar alrededor de un minuto |

## Autor

Duvan Quintero Guerra