# Control de Gastos Personales

Aplicación web para registrar ingresos y gastos, organizar categorías, fijar presupuestos mensuales, automatizar movimientos recurrentes, crear metas de ahorro y consultar reportes. Incluye un panel con gráficas, exportación a CSV y preferencias de accesibilidad.

Proyecto desarrollado para el programa **Tecnología en Análisis y Desarrollo de Software (ADSO)** del SENA.

## Funcionalidades

- Registro e inicio de sesión con contraseñas cifradas.
- Ingresos y gastos con categoría, fecha y descripción.
- Historial con búsqueda, filtros por tipo, categoría y rango de fechas, atajos de período y paginación.
- Categorías propias de cada usuario, tipificadas como gasto, ingreso o ambas.
- Presupuestos mensuales por categoría con alertas al superar el 80 % y el 100 %.
- Movimientos recurrentes (semanal, quincenal o mensual) con registro en un clic.
- Reportes por período o por categoría, exportación CSV compatible con Excel e historial de exportaciones.
- Metas de ahorro con cuotas, aportes, progreso y recordatorios en el navegador.
- Panel con resumen tipo libro contable, gastos del mes, evolución de 6 meses y metas.
- Perfil con edición de datos, cambio de contraseña, respaldo JSON y preferencias visuales.
- Tema claro, oscuro o automático; tamaño de letra normal, grande o muy grande.

## Tecnologías

- **Backend:** Python 3.11+, Flask 3, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate.
- **Base de datos:** MySQL 8 con PyMySQL.
- **Frontend:** Jinja2, CSS propio y JavaScript sin dependencias de framework.
- **Gráficas:** Chart.js 4 (incluido localmente en `app/static/vendor/`).
- **Pruebas:** pytest.

## Requisitos

- Python 3.11 o superior.
- MySQL 8.0 o superior.
- Git (opcional).

## Instalación

1. Crear y activar el entorno virtual:

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```

2. Instalar las dependencias:

   ```powershell
   pip install -r requirements.txt
   ```

3. Crear la base de datos con el esquema del proyecto:

   ```powershell
   mysql -u root -p < database/schema.sql
   ```

   El archivo `database/seed.sql` es opcional: crea un procedimiento para sembrar categorías predeterminadas. La aplicación también crea las categorías iniciales al registrar un usuario.

4. Configurar las variables de entorno:

   ```powershell
   copy .env.example .env
   ```

   Editar `.env` con la clave secreta y los datos de conexión:

   ```dotenv
   APP_ENV=development
   SECRET_KEY=una-clave-larga-y-aleatoria

   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=tu_contrasena_mysql
   DB_NAME=control_gastos
   ```

5. Ejecutar la aplicación:

   ```powershell
   flask --app run run --host 127.0.0.1 --port 5001
   ```

   También se puede usar `python run.py`, que arranca en el puerto 5000 con el modo de depuración según `APP_ENV`.

## Pruebas

```powershell
python -m pytest
```

La suite cubre autenticación, movimientos, categorías, presupuestos, recurrentes, reportes, metas, servicios y utilidades de formato.

## Estructura del proyecto

```text
control-gastos/
├── app/
│   ├── forms/            # Formularios WTForms
│   ├── models/           # Modelos SQLAlchemy
│   ├── routes/           # Blueprints por módulo
│   ├── services/         # Lógica de negocio y consultas
│   ├── static/
│   │   ├── css/          # Sistema visual y estilos de módulos
│   │   ├── img/          # Logo, favicon, ilustraciones y estados vacíos
│   │   ├── js/           # Preferencias, accesibilidad y gráficas
│   │   └── vendor/       # Chart.js y su licencia
│   ├── templates/
│   │   ├── components/   # Navbar, alertas, campos, metas, movimientos
│   │   └── ...           # Vistas por módulo
│   ├── utils/            # Filtros de moneda, porcentaje y fechas
│   ├── __init__.py       # Application factory
│   ├── config.py         # Configuración por entornos
│   └── errors.py         # Manejo de errores HTTP
├── database/
│   ├── schema.sql        # Esquema completo de MySQL
│   └── seed.sql          # Categorías predeterminadas (opcional)
├── tests/                # Pruebas con pytest
├── .env.example
├── requirements.txt
└── run.py
```

## Accesibilidad y experiencia

- Enlace “Saltar al contenido”, landmarks semánticos y foco visible.
- Tema y tamaño de letra persistentes en el navegador, aplicados antes de pintar la página para evitar destellos.
- Formularios con etiquetas, `aria-invalid`, `aria-describedby` y anuncio de errores; el foco pasa al primer campo con error.
- Gráficas con descripción accesible y tabla de datos equivalente.
- Estilos de impresión para reportes y respeto a `prefers-reduced-motion`.
- Confirmación antes de acciones destructivas y mensajes flash con roles accesibles.

## Seguridad

- Contraseñas almacenadas con hash (nunca en texto plano).
- Protección CSRF en formularios y cierre de sesión por POST.
- Cookies `HttpOnly` y `SameSite=Lax`; en producción se marcan como `Secure`.
- Consultas parametrizadas mediante SQLAlchemy.
- Exportación CSV con BOM UTF-8, delimitador `;` y neutralización de fórmulas para evitar inyección en hojas de cálculo.
- Respaldo JSON por usuario sin exponer credenciales.

## Recursos de terceros

- [Chart.js](https://www.chartjs.org/) 4.4.1, licencia MIT. Se distribuye en `app/static/vendor/chart.umd.min.js`; la licencia está en `app/static/vendor/CHARTJS-LICENSE.md`.
- Tipografías Bricolage Grotesque y Public Sans desde Google Fonts. Si no hay conexión, el navegador usa la fuente del sistema.

## Autor

Camilo Garay — SENA, Tecnología en ADSO.
