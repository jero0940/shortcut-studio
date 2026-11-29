# Shortcut Studio

Aplicación de escritorio para Windows que permite seleccionar cualquier
programa instalado y crear un acceso directo (`.lnk`) personalizado: con
nombre, icono, descripción, argumentos y modo de ventana propios. El acceso
sigue abriendo exactamente el programa original; solo cambia su apariencia.

No modifica el ejecutable original, no inyecta código en ningún proceso,
no oculta nada del Administrador de tareas y no crea arranque automático.

## 1. Características

- **Buscador de aplicaciones** en tiempo real sobre las apps detectadas
  (Menú Inicio + registro de Windows).
- **Selector de icono completo**: cualquier icono de cualquier aplicación,
  incluidos los iconos *internos* de un `.exe` o `.dll` (con índice), archivos
  `.ico` e imágenes `.png/.jpg/.bmp/...` que se convierten a `.ico`.
- **Editar perfiles** ya creados: se reescribe el `.lnk` en su sitio
  (renombrándolo si cambia el nombre) sin duplicados.
- **Arrastrar y soltar** un `.exe` o `.lnk` sobre la ventana para rellenar el
  destino automáticamente.
- **Abrir el acceso o su carpeta** desde la lista de perfiles (también con
  menú contextual), además de duplicar, eliminar, exportar e importar.
- **Recordar la última carpeta de destino** y el tamaño/posición de la
  ventana entre sesiones.
- **Tema blanco y negro** monocromo, coherente en toda la interfaz.
- **Atajos**: `Ctrl+F` buscar, `F5` volver a detectar apps, `Ctrl+Enter`
  crear/guardar, `Ctrl+1/2/3` cambiar de página, `Esc` cancelar edición.

## 2. Arquitectura

```
shortcut-studio/
├── main.py                     # Punto de entrada
├── requirements.txt
├── tests/                      # Pruebas de lógica + humo de interfaz
└── app/
    ├── core/                   # Lógica sin interfaz (reutilizable y testeable)
    │   ├── config.py           # Rutas de datos, versión, escritorio real
    │   ├── logging_config.py   # Registro rotativo en archivo + consola
    │   ├── models.py           # AppInfo, ShortcutProfile (dataclasses)
    │   ├── validation.py       # Validación estricta de nombre/ruta/argumentos
    │   ├── storage.py          # Persistencia JSON atómica de perfiles
    │   ├── settings_store.py   # Preferencias de la interfaz (settings.json)
    │   ├── shortcut_manager.py # Creación/lectura/borrado REAL de .lnk (COM)
    │   ├── icon_manager.py     # Iconos integrados B/N + conversión imagen→.ico
    │   ├── win_icons.py        # Iconos reales de .exe/.dll por índice (Win32)
    │   └── app_scanner.py      # Detección de apps (Menú Inicio + registro)
    └── ui/
        ├── theme.py            # Tema blanco y negro (QSS)
        ├── main_window.py      # Ventana principal (menú lateral + páginas)
        ├── dialogs/
        │   └── icon_picker.py  # Selector de iconos (apps, .exe/.dll, .ico, imágenes)
        ├── widgets/
        │   ├── app_card.py     # Tarjeta de aplicación/perfil
        │   ├── icons.py        # Caché de QIcon a partir de archivos/índices
        │   └── toast.py        # Notificación flotante de éxito/error
        └── pages/
            ├── create_page.py    # Buscador + formulario + creación/edición
            ├── profiles_page.py  # Perfiles: abrir/editar/duplicar/eliminar
            └── settings_page.py  # Rutas, atajos y mantenimiento de iconos
```

Separación de capas: `app/core` no importa nada de Qt (se puede probar sin
abrir ninguna ventana); `app/ui` solo orquesta esa lógica.

## 3. Tecnología elegida: Python + PySide6

- **PySide6 (Qt para Python)** permite una interfaz nativa, con tema
  personalizado, en un único lenguaje (Python) y con una curva de desarrollo
  rápida.
- **pywin32** da acceso real a `WScript.Shell` vía COM, el mismo mecanismo
  que usa el propio Explorador de Windows para crear `.lnk`: no es una
  simulación, el acceso directo generado es indistinguible de uno creado a
  mano.
- **ctypes + Win32** (`ExtractIconExW`/`DrawIconEx`) extrae cualquier icono de
  un `.exe`/`.dll` por índice; **Pillow** convierte imágenes a `.ico`.
- Alternativas descartadas: C#/WPF o WinUI 3 habrían dado un binario algo
  más ligero, pero exigen una cadena de build .NET más pesada para este
  alcance y no aportan ninguna capacidad que PySide6 + pywin32 no tengan ya
  aquí (ambas son únicamente wrappers sobre las mismas APIs de Windows).
  Python + PyInstaller es suficiente para producir un `.exe` distribuible de
  un solo archivo.

## 4. Instalación de dependencias (Windows)

Requiere Python 3.11+ instalado desde [python.org](https://www.python.org/).

```powershell
cd shortcut-studio
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 5. Ejecutar el proyecto

```powershell
.venv\Scripts\activate
python main.py
```

La primera vez se crean automáticamente:
- `%APPDATA%\ShortcutStudio\icons\` — biblioteca de iconos integrada (B/N).
- `%APPDATA%\ShortcutStudio\profiles.json` — perfiles guardados.
- `%APPDATA%\ShortcutStudio\settings.json` — preferencias de la ventana.
- `%APPDATA%\ShortcutStudio\logs\app.log` — registro de errores.

## 6. Compilar a un .exe distribuible

```powershell
.venv\Scripts\activate
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name ShortcutStudio main.py
```

El ejecutable queda en `dist\ShortcutStudio.exe`. Para incluir un icono
propio en el propio `.exe` (el de la ventana/barra de tareas), añade
`--icon ruta\a\tu\icono.ico` al comando.

> Nota: `pywin32` necesita a veces registrar sus DLL tras instalarlo con pip
> (`python Scripts\pywin32_postinstall.py -install`, ejecutado como
> administrador). Si `python main.py` funciona, PyInstaller también
> funcionará igual.

## 7. Pruebas

Pruebas automáticas (no abren ventanas):

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Prueba de humo de la interfaz (crea y edita un `.lnk` real en una carpeta
temporal, sin mostrar la ventana):

```powershell
$env:QT_QPA_PLATFORM="offscreen"
.venv\Scripts\python.exe -m tests.smoke_ui
```

Pruebas manuales recomendadas, en este orden:

1. **Detección**: abrir la app y comprobar que "Aplicaciones detectadas"
   lista programas reales del Menú Inicio y del registro.
2. **Búsqueda**: escribir en el buscador y ver que la lista se filtra al
   instante.
3. **Creación básica**: seleccionar un `.exe` (p. ej. `notepad.exe`),
   ponerle un nombre, no tocar el icono, pulsar "Crear acceso" y verificar
   en el Escritorio que el `.lnk` abre el Bloc de notas.
4. **Icono de una .dll**: en "Cambiar icono…", examinar
   `C:\Windows\System32\shell32.dll`, elegir cualquiera de la rejilla y
   comprobar en Propiedades del `.lnk` que el icono es el elegido.
5. **Imagen como icono**: elegir un `.png` y comprobar que se convierte y se
   aplica.
6. **Arrastrar y soltar**: arrastrar un `.exe` o `.lnk` a la ventana y ver
   que se rellena el destino.
7. **Edición**: en "Mis perfiles", pulsar "Editar", cambiar descripción o
   nombre y guardar; comprobar que se actualiza el mismo `.lnk` (o se
   renombra si cambió el nombre) sin crear duplicados.
8. **Abrir**: desde "Mis perfiles", abrir el acceso y su carpeta.
9. **Perfiles**: duplicar uno (debe crear un segundo `.lnk` con "(copia)")
   y eliminarlo (debe borrar también el archivo `.lnk` del disco, tras
   confirmar).
10. **Exportar/Importar**: exportar la configuración a un `.json`, borrar un
    perfil, volver a importarlo y comprobar que reaparece en la lista.
11. **Validación**: intentar crear un acceso con un nombre vacío o con
    caracteres inválidos (`:`, `*`, `?`) y comprobar que se muestra un
    aviso claro en vez de crear un archivo corrupto.
12. **Ventana**: redimensionar, cerrar y volver a abrir; debe recordar
    tamaño, posición y última carpeta de destino.
13. **Registro de errores**: en Ajustes, abrir la carpeta de registros y
    confirmar que `app.log` existe y recoge cualquier error ocurrido.

## 8. Alcance de seguridad

- Solo lee rutas y crea archivos `.lnk` mediante la API COM estándar de
  Windows (`WScript.Shell`); no escribe en ningún ejecutable ajeno.
- No usa `CreateRemoteThread`, inyección de DLL ni manipulación de otros
  procesos.
- No añade entradas de arranque automático, tareas programadas ni cambios
  de registro fuera de los propios del `.lnk` creado.
- La extracción de iconos solo *lee* los archivos indicados con APIs de
  Windows (`ExtractIconExW`) y nunca los modifica.
- Todas las rutas y nombres pasan por `app/core/validation.py` antes de
  usarse.
