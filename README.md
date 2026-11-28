# Shortcut Studio

Aplicación de escritorio para Windows que permite seleccionar cualquier
programa instalado y crear un acceso directo (`.lnk`) personalizado: con
nombre, icono, descripción, argumentos y modo de ventana propios. El acceso
sigue abriendo exactamente el programa original; solo cambia su apariencia.

No modifica el ejecutable original, no inyecta código en ningún proceso,
no oculta nada del Administrador de tareas y no crea arranque automático.

## 1. Arquitectura

```
shortcut-studio/
├── main.py                     # Punto de entrada
├── requirements.txt
└── app/
    ├── core/                   # Lógica sin interfaz (reutilizable y testeable)
    │   ├── config.py           # Rutas de datos, versión, escritorio real
    │   ├── logging_config.py   # Registro rotativo en archivo + consola
    │   ├── models.py           # AppInfo, ShortcutProfile (dataclasses)
    │   ├── validation.py       # Validación estricta de nombre/ruta/argumentos
    │   ├── storage.py          # Persistencia JSON atómica de perfiles
    │   ├── shortcut_manager.py # Creación/lectura/borrado REAL de .lnk (COM)
    │   ├── icon_manager.py     # Biblioteca de iconos + conversión imagen→.ico
    │   └── app_scanner.py      # Detección de apps (Menú Inicio + registro)
    └── ui/
        ├── theme.py            # Tema oscuro (QSS)
        ├── main_window.py      # Ventana principal (menú lateral + páginas)
        ├── widgets/
        │   ├── app_card.py     # Tarjeta de aplicación/perfil
        │   └── toast.py        # Notificación flotante de éxito/error
        └── pages/
            ├── create_page.py    # Selector + formulario + creación
            ├── profiles_page.py  # Lista de perfiles: duplicar/eliminar/export/import
            └── settings_page.py  # Rutas de datos, versión, registro de errores
```

Separación de capas: `app/core` no importa nada de Qt (se puede probar sin
abrir ninguna ventana); `app/ui` solo orquesta esa lógica.

## 2. Tecnología elegida: Python + PySide6

- **PySide6 (Qt para Python)** permite una interfaz nativa, con tema oscuro
  personalizado, en un único lenguaje (Python) y con una curva de desarrollo
  rápida.
- **pywin32** da acceso real a `WScript.Shell` vía COM, el mismo mecanismo
  que usa el propio Explorador de Windows para crear `.lnk`: no es una
  simulación, el acceso directo generado es indistinguible de uno creado a
  mano.
- Alternativas descartadas: C#/WPF o WinUI 3 habrían dado un binario algo
  más ligero, pero exigen una cadena de build .NET más pesada para este
  alcance y no aportan ninguna capacidad que PySide6 + pywin32 no tengan ya
  aquí (ambas son únicamente wrappers sobre las mismas APIs de Windows).
  Python + PyInstaller es suficiente para producir un `.exe` distribuible de
  un solo archivo.

## 3. Instalación de dependencias (Windows)

Requiere Python 3.11+ instalado desde [python.org](https://www.python.org/).

```powershell
cd shortcut-studio
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Ejecutar el proyecto

```powershell
.venv\Scripts\activate
python main.py
```

La primera vez se crean automáticamente:
- `%APPDATA%\ShortcutStudio\icons\` — biblioteca de iconos integrada.
- `%APPDATA%\ShortcutStudio\profiles.json` — perfiles guardados.
- `%APPDATA%\ShortcutStudio\logs\app.log` — registro de errores.

## 5. Compilar a un .exe distribuible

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

## 6. Pruebas de funcionamiento

Pruebas manuales recomendadas, en este orden:

1. **Detección**: abrir la app y comprobar que "Aplicaciones detectadas"
   lista programas reales del Menú Inicio y del registro.
2. **Creación básica**: seleccionar un `.exe` (p. ej. `notepad.exe`),
   ponerle un nombre, no tocar el icono, pulsar "Crear acceso" y verificar
   en el Escritorio que el `.lnk` abre el Bloc de notas.
3. **Personalización**: repetir eligiendo un icono de la biblioteca
   (p. ej. "Herramienta") y una descripción; verificar en
   Propiedades del `.lnk` que el icono y la descripción son los elegidos.
4. **Argumentos y directorio de trabajo**: crear un acceso con argumentos
   (p. ej. apuntando a `cmd.exe` con `/k echo hola`) y confirmar que se
   ejecutan al abrir el acceso.
5. **Perfiles**: ir a "Mis perfiles", duplicar uno (debe crear un segundo
   `.lnk` con "(copia)") y eliminarlo (debe borrar también el archivo
   `.lnk` del disco, tras confirmar).
6. **Exportar/Importar**: exportar la configuración a un `.json`, borrar un
   perfil, volver a importarlo y comprobar que reaparece en la lista.
7. **Validación**: intentar crear un acceso con un nombre vacío o con
   caracteres inválidos (`:`, `*`, `?`) y comprobar que se muestra un
   aviso claro en vez de crear un archivo corrupto.
8. **Registro de errores**: en Ajustes, abrir la carpeta de registros y
   confirmar que `app.log` existe y recoge cualquier error ocurrido.

## 7. Alcance de seguridad

- Solo lee rutas y crea archivos `.lnk` mediante la API COM estándar de
  Windows (`WScript.Shell`); no escribe en ningún ejecutable ajeno.
- No usa `CreateRemoteThread`, inyección de DLL ni manipulación de otros
  procesos.
- No añade entradas de arranque automático, tareas programadas ni cambios
  de registro fuera de los propios del `.lnk` creado.
- Todas las rutas y nombres pasan por `app/core/validation.py` antes de
  usarse.
