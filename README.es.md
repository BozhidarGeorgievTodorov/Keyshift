# Keyshift — Guía de usuario

**Cambia lo que hace una tecla del teclado sin tener que programar.**

Keyshift es una pequeña aplicación para Windows. Por ejemplo, si el punto del teclado numérico escribe una coma, puedes hacer que se comporte como el punto normal del teclado. También puedes reasignar teclas individuales o combinaciones con Ctrl, Alt y Shift (Mayús).

![Ventana principal de Keyshift con dos reasignaciones de ejemplo](docs/preview.png)

[Read the English guide](README.md)

## Índice

- [Instalación: solo la primera vez](#1-instalación-solo-la-primera-vez)
- [Abrir Keyshift sin una terminal](#2-abrir-keyshift-sin-una-terminal)
- [Reasignar una tecla](#3-reasignar-una-tecla)
- [Pausar, eliminar o modificar reasignaciones](#4-pausar-eliminar-o-modificar-reasignaciones)
- [Cerrar, minimizar y configurar Keyshift](#5-cerrar-minimizar-y-configurar-keyshift)
- [Actualizar, mover o desinstalar](#6-actualizar-mover-o-desinstalar)
- [Solución de problemas](#7-solución-de-problemas)
- [Privacidad y limitaciones](#8-privacidad-y-limitaciones)

## 1. Instalación: solo la primera vez

Necesitas Windows 10 u 11, Python 3.10 o superior (preferiblemente de 64 bits) y un complemento de Python llamado PySide6 Essentials. **No necesitas instalar Visual Studio Code, Git, ni saber programar.** Si ya tienes la carpeta descargada y descomprimida, tampoco necesitas una cuenta de GitHub para utilizarla.

Esta versión no incluye un instalador ni un ejecutable independiente de Keyshift. Los pasos de configuración inicial se realizan una sola vez.

### Paso 1 — Instalar Python

Si no sabes si tienes Python instalado, compruébalo antes de descargar nada:

1. Pulsa la **tecla Windows**.
2. Escribe `cmd`.
3. Abre **Símbolo del sistema**. Aparecerá una ventana con una línea donde podrás escribir comandos.
4. Copia y pega este comando y pulsa **Intro**:

   ```cmd
   python --version
   ```

5. Si aparece algo parecido a `Python 3.13.5`, ya tienes Python instalado. Si la versión es 3.10 o superior, continúa directamente con el paso 2.

Si Python no está instalado:

- **Microsoft Store o tienda de software de tu empresa:** abre el menú Inicio, busca la tienda correspondiente, busca Python, selecciona una versión de 64 bits admitida (3.12 o 3.13 son buenas opciones) y pulsa **Instalar**. Espera a que termine.
- **Ordenador personal:** también puedes descargarlo desde la [página oficial de Python](https://www.python.org/downloads/windows/). Si utilizas el instalador tradicional de Windows, marca **Add python.exe to PATH** en su primera pantalla y pulsa **Install Now**. Si utilizas Python Install Manager, sigue sus pasos y selecciona una versión compatible.

Cuando termine, cierra la ventana del Símbolo del sistema, vuelve a abrirla y ejecuta otra vez `python --version`. Si únicamente te funciona `py --version`, consulta [Solución de problemas](#7-solución-de-problemas). Utiliza el software admitido en tu ordenador.

### Paso 2 — Descargar Keyshift

1. Abre la [página de Keyshift en GitHub](https://github.com/BozhidarGeorgievTodorov/Keyshift).
2. Pulsa el botón verde **Code**.
3. Pulsa **Download ZIP**.
4. Abre el **Explorador de archivos** de Windows (puedes pulsar **Windows + E**) y entra en **Descargas**.
5. Localiza el archivo descargado, normalmente llamado `Keyshift-main.zip`.
6. Haz clic derecho sobre él y selecciona **Extraer todo...**.
7. Elige un lugar donde quieras dejar la aplicación permanentemente, por ejemplo, **Documentos**, y pulsa **Extraer**. Puedes cambiar el nombre de la carpeta de `Keyshift-main` a `Keyshift` ahora, antes de crear accesos directos.
8. Entra en la carpeta extraída. Debes poder ver los siguientes archivos y subcarpetas juntos:

   ```text
   Keyshift/
   ├── Keyshift.pyw
   ├── keyshift.py
   ├── requirements.txt
   ├── keyshift/
   ├── assets/
   └── ...
   ```

   Si dentro hay otra carpeta llamada `Keyshift-main`, entra en ella.

Si el repositorio es privado, necesitarás acceso para descargar el ZIP desde GitHub. Si otra persona ya te ha facilitado el ZIP completo por un medio permitido, puedes empezar directamente en **Extraer todo...**.

**Importante:** no abras la aplicación desde dentro del ZIP y no copies únicamente el archivo `Keyshift.pyw`. Necesitas también sus carpetas y archivos acompañantes. Deja toda la carpeta en una ubicación fija una vez que configures el acceso directo o el arranque automático.

### Paso 3 — Instalar el complemento necesario

Este paso se realiza una sola vez para la instalación de Python que vayas a utilizar.

1. Abre en el Explorador de archivos la carpeta de Keyshift que contiene el archivo `requirements.txt`.
2. Haz clic en la **barra de direcciones** del Explorador, en la parte superior (donde aparece la ubicación de la carpeta, no en la caja de búsqueda).
3. Borra el texto de esa barra, escribe `cmd` y pulsa **Intro**.
4. Se abrirá el Símbolo del sistema directamente en la carpeta correcta. No tienes que escribir ninguna ruta ni utilizar comandos para cambiar de carpeta.
5. Copia este comando, pégalo en el Símbolo del sistema con **Ctrl + V** y pulsa **Intro**:

   ```cmd
   python -m pip install --user -r requirements.txt
   ```

6. Espera hasta que termine y reaparezca la línea donde se pueden escribir comandos. Los mensajes `Successfully installed ...` (instalación correcta) o `Requirement already satisfied` (ya estaba instalado) son normales. Si aparece un error, consulta [Solución de problemas](#7-solución-de-problemas).
7. Comprueba que se ha instalado correctamente copiando este otro comando y pulsando Intro:

   ```cmd
   python -c "import PySide6; print(PySide6.__version__)"
   ```

   Si aparece un número de versión, Python puede cargar el complemento.
8. Cierra el Símbolo del sistema con la **X**.

Ya está hecha la instalación. En el uso habitual de Keyshift no tendrás que volver a utilizar una terminal.

## 2. Abrir Keyshift sin una terminal

### Primera apertura

1. Vuelve a la carpeta de Keyshift desde el Explorador de archivos.
2. Busca el archivo **`Keyshift.pyw`**, no `keyshift.py`.

   Si no puedes distinguir las extensiones `.py` y `.pyw`, activa su visualización:
   - **Windows 11:** menú **Ver > Mostrar > Extensiones de nombre de archivo**.
   - **Windows 10:** pestaña **Vista > Extensiones de nombre de archivo**.

3. Haz doble clic sobre `Keyshift.pyw`. Si se abre Keyshift, puedes pasar directamente a **Crear un acceso directo en el escritorio**.

### Si Windows pregunta con qué aplicación quieres abrirlo

Windows necesita saber qué programa debe utilizar para abrir los archivos `.pyw`. Debes elegir **`pythonw.exe`**, la versión de Python que permite abrir aplicaciones sin que aparezca una ventana de terminal negra. No elijas el Bloc de notas, Visual Studio Code ni `python.exe`.

#### Encontrar el archivo pythonw.exe

1. Pulsa la tecla Windows, escribe `cmd` y pulsa Intro.
2. Copia este comando, pégalo y pulsa Intro:

   ```cmd
   python -c "from pathlib import Path; import sys; print(Path(sys.executable).with_name('pythonw.exe'))"
   ```

3. Aparecerá la ruta completa en tu ordenador. Por ejemplo, para una instalación tradicional de Python 3.13:

   ```text
   C:\Users\TuUsuario\AppData\Local\Programs\Python\Python313\pythonw.exe
   ```

   En tu ordenador seguramente será diferente: el nombre de usuario y la versión de Python pueden cambiar. **Copia la ruta que te ha devuelto el comando**, no la ruta de ejemplo.

   Si instalaste Python mediante el instalador tradicional, también puedes encontrar la carpeta manualmente:

   - Pulsa **Windows + R**.
   - Escribe `%LOCALAPPDATA%\Programs\Python` y pulsa Intro.
   - Entra en la carpeta de tu versión de Python: por ejemplo, `Python313`, `Python312`, etc.
   - Dentro encontrarás `pythonw.exe` si esa instalación lo incluye.

   No te preocupes si no ves AppData al navegar desde el Explorador: es una carpeta oculta. Al introducir la ruta directamente puedes abrirla.

#### Asociar Keyshift.pyw con Python

1. Vuelve a la carpeta de Keyshift.
2. Si aún no tienes abierta la ventana de selección de aplicaciones, haz clic derecho en `Keyshift.pyw` y selecciona **Abrir con > Elegir otra aplicación**.
3. Busca la opción **Elegir una aplicación en el PC**. En algunas versiones de Windows aparece como **Más aplicaciones > Buscar otra aplicación en este equipo**.
4. Se abrirá una ventana para elegir un archivo. En el campo **Nombre de archivo**, situado en la parte inferior, pega la ruta completa de `pythonw.exe` que obtuviste antes.
5. Pulsa **Abrir**.
6. Si Windows te da la opción, pulsa **Siempre** (o marca **Usar siempre esta aplicación para abrir archivos .pyw**) para recordar la elección. Ten en cuenta que modifica la aplicación predeterminada de todos los archivos `.pyw`, no solo los de Keyshift. También puedes elegir **Solo una vez**.
7. Keyshift debería abrirse. Si no lo hace, vuelve a hacer doble clic en `Keyshift.pyw`.

Si instalaste Python desde la Microsoft Store o desde la tienda de tu empresa, puede estar dentro de una carpeta protegida de WindowsApps y Windows podría no dejarte seleccionarla desde el Explorador. No cambies los permisos de esas carpetas. En su lugar:

1. Abre la carpeta de Keyshift.
2. Escribe `cmd` en la barra de direcciones y pulsa Intro.
3. Ejecuta este comando:

   ```cmd
   pythonw Keyshift.pyw
   ```

4. Si Keyshift se abre, crea su acceso directo siguiendo el apartado siguiente. Si no se reconoce el comando o no se abre, consulta [Solución de problemas](#7-solución-de-problemas).

También puedes revisar la asociación de `.pyw` desde **Configuración de Windows > Aplicaciones > Aplicaciones predeterminadas**. Consulta la [guía de Microsoft](https://support.microsoft.com/es-es/windows/apps/change-default-apps-in-windows) y la [documentación de Python para Windows](https://docs.python.org/3/using/windows.html).

### Crear un acceso directo en el escritorio (recomendado)

Una vez que se abra la ventana de Keyshift:

1. Pulsa **Settings** (el botón con el engranaje, arriba a la derecha).
2. Pulsa **Create desktop shortcut** (crear acceso directo en el escritorio).
3. Si ya hay un acceso directo y se te pregunta si quieres sustituirlo, pulsa **Yes** solo si quieres reemplazarlo.
4. Cuando aparezca la confirmación, pulsa **Done**.
5. Ve al escritorio de Windows. Deberías encontrar un icono verde llamado **Keyshift**.

**A partir de ahora, abre Keyshift haciendo doble clic en ese icono.** No tendrás que volver a abrir CMD, buscar la carpeta ni seleccionar Python cada vez.

No cambies de ubicación la carpeta original de Keyshift después de crear el acceso directo.

## 3. Reasignar una tecla

Cada reasignación consta de dos teclas:

- **Original key:** la tecla que físicamente pulsas.
- **Replacement key:** la tecla cuyo comportamiento quieres obtener.

### Ejemplo: escribir un punto con el teclado numérico

1. Abre Keyshift.
2. Pulsa **+ Add mapping**.
3. Debajo de **Original key**, pulsa **Click to select a key**.
4. Pulsa y suelta el punto del **teclado numérico**, normalmente situado junto al 0. Para este ejemplo, comprueba que está activo el bloqueo numérico (Num Lock o Bloq Num). Debería aparecer **Numpad Decimal**.
5. Debajo de **Replacement key**, pulsa **Click to select a key**.
6. Pulsa y suelta el punto normal del teclado principal, normalmente junto a la coma. No vuelvas a pulsar el punto del teclado numérico. Debería aparecer `.`.
7. Pulsa **Add mapping**.

   ![Selección del punto numérico como tecla original y del punto normal como tecla de reemplazo](docs/add-mapping.png)

8. Comprueba que aparece la nueva reasignación en la tabla de la ventana principal.
9. El botón de arriba a la derecha debe estar verde y mostrar **Enabled**. Si pone **Paused**, púlsalo para activarlo.
10. Abre el **Bloc de notas** desde el menú Inicio y prueba el punto del teclado numérico. Debería comportarse como el punto normal. Prueba después en Excel, SAP o el programa donde quieras utilizarlo.

Keyshift cambia el comportamiento de la tecla física, no fuerza la escritura de un carácter concreto. El idioma del teclado, las teclas modificadoras y el formato que aplique el programa (por ejemplo, las fechas o los decimales en Excel) pueden influir en el resultado.

### Ejemplo: intercambiar el guion y el guion bajo

1. Elimina las reasignaciones anteriores que hayas creado para esta prueba, especialmente si aparece **Key 36 E0** o **Right Shift**.
2. Pulsa **+ Add mapping**.
3. Debajo de **Original key**, pulsa su casilla y pulsa y suelta el guion normal (`-`).
4. Debajo de **Replacement key**, pulsa su casilla, mantén pulsado cualquiera de los dos Shift (Mayús), pulsa el guion y después suelta **ambas teclas**. Debería aparecer **Shift + -** (el nombre exacto de la tecla depende de tu teclado).
5. Pulsa **Add mapping**. Con Keyshift activado, el guion producirá el carácter que normalmente se obtiene con Shift + guion (el guion bajo en las distribuciones donde corresponda).
6. Para hacer también el cambio inverso, crea una segunda reasignación: **Original key = Shift + -**, **Replacement key = -**.
7. Prueba ambas reasignaciones en el Bloc de notas. Ahora el guion normal y el guion bajo deberían estar intercambiados.

   ![Guion normal reasignado a Shift más guion](docs/add-combination.png)

Para una combinación, funciona cualquiera de los dos Shift. Si capturas Shift de forma individual, Keyshift distingue **Left Shift** (izquierdo) y **Right Shift** (derecho).

### Ejemplo: utilizar F2 para copiar

En **Original key**, selecciona F2. En **Replacement key**, mantén pulsado Ctrl, pulsa C y después suelta ambas teclas. Pulsa **Add mapping**. Selecciona un texto en el Bloc de notas y pulsa F2 para probar Ctrl+C. Puedes configurar igualmente F3 para Ctrl+V.

Puedes combinar varios modificadores, como Ctrl+Shift+S: pulsa primero los modificadores, luego la tecla principal y suelta todas las teclas. Si quieres elegir únicamente un modificador, púlsalo y suéltalo sin utilizar otras teclas. No se admiten combinaciones de solo modificadores ni secuencias de varias teclas normales.

Si hay una reasignación para una combinación concreta y otra para la tecla individual, prevalece la combinación exacta. Si no existe esa combinación, se utiliza la reasignación de la tecla individual, si existe. En las combinaciones, Ctrl, Alt y Shift izquierdos y derechos son equivalentes; capturados individualmente, se distinguen. Las reasignaciones de una tecla a otra conservan los modificadores que mantengas pulsados. Las que incluyen una combinación envían una pulsación y liberación completas con los modificadores de destino, incluso al mantener la tecla para repetirla. Están pensadas para caracteres y atajos, no para mantener una combinación de destino pulsada continuamente.

Puedes reasignar cualquier otra tecla compatible siguiendo el mismo procedimiento. Las reasignaciones funcionan en toda tu sesión de Windows mientras Keyshift esté activo, no únicamente en una aplicación. La tecla de reemplazo también sigue funcionando normalmente.

## 4. Pausar, eliminar o modificar reasignaciones

| Si quieres... | Haz esto |
| --- | --- |
| Recuperar temporalmente el comportamiento normal del teclado | Pulsa **Enabled**. Cambiará a **Paused**. |
| Volver a activar las reasignaciones guardadas | Pulsa **Paused**. Cambiará a **Enabled**. |
| Eliminar una reasignación | Selecciona su fila en la tabla y pulsa **Remove**. |
| Cambiar una reasignación existente | Elimina la anterior y crea una nueva con **+ Add mapping**. |
| Añadir otra reasignación | Pulsa **+ Add mapping** de nuevo. |

Los cambios y el estado Enabled/Paused se guardan automáticamente. No tienes que configurar las teclas de nuevo cada vez que abras la aplicación.

## 5. Cerrar, minimizar y configurar Keyshift

Pulsa **Settings**, arriba a la derecha de la ventana principal.

![Ventana Settings de Keyshift con el inicio automático marcado y el cierre completo seleccionado](docs/settings.png)

La captura muestra ajustes de ejemplo; el inicio automático está desactivado por defecto. La casilla cuadrada activa o desactiva el inicio automático y los botones circulares permiten elegir una única opción de cierre.

- **Start with Windows:** marca la casilla para que Keyshift se abra automáticamente al iniciar sesión en Windows. Si está disponible la bandeja del sistema, arrancará en segundo plano y respetará el estado Enabled/Paused que dejaste guardado. Desmarca la casilla para desactivar el arranque automático. Por defecto está desmarcada.
- **When closing the window > Exit Keyshift:** opción predeterminada. Al pulsar la **X** de la ventana principal, Keyshift se cierra del todo y tu teclado vuelve a funcionar normalmente.
- **When closing the window > Keep running in the system tray:** al pulsar la **X**, la ventana desaparece, pero Keyshift sigue abierto en segundo plano. Las reasignaciones activas siguen funcionando. Esta opción no está disponible si Windows no proporciona una bandeja del sistema.
- **Create desktop shortcut:** crea un acceso directo. Si ya existe, pregunta antes de sustituirlo.
- **Exit Keyshift** (botón rojo inferior): cierra Keyshift completamente, independientemente de cómo hayas configurado la X. No borra tus reasignaciones guardadas.
- **Done:** cierra la ventana de ajustes y vuelve a la pantalla principal. Los ajustes se guardan al modificarlos.

Al **minimizar** mediante el botón **–**, Keyshift siempre permanece en la barra de tareas y las reasignaciones activas siguen funcionando. Puedes recuperar la ventana haciendo clic en su botón de la barra de tareas.

### ¿Dónde está Keyshift cuando desaparece la ventana?

La bandeja del sistema es la zona junto al reloj de Windows, normalmente en la esquina inferior derecha de la pantalla.

1. Busca el icono de Keyshift. Si no lo ves, pulsa la flecha hacia arriba **^** que muestra los iconos ocultos. El icono es verde cuando está Enabled y gris cuando está Paused.
2. Haz clic en el icono o haz clic derecho y selecciona **Open Keyshift** para recuperar la ventana.
3. En el menú del icono también puedes encontrar **Settings**, **Enabled** (activar/pausar) y **Exit** (cerrar del todo).

También puedes hacer doble clic otra vez sobre el acceso directo del escritorio o sobre `Keyshift.pyw`. Keyshift intenta recuperar la ventana existente en lugar de abrir una segunda copia. Si te avisa de que ya se está ejecutando, utiliza la bandeja del sistema o la barra de tareas.

## 6. Actualizar, mover o desinstalar

### Actualizar a una versión nueva

1. Cierra completamente Keyshift: **Settings > Exit Keyshift** (botón rojo) o clic derecho en su icono junto al reloj > **Exit**.
2. Descarga y descomprime el ZIP de la nueva versión en una carpeta temporal.
3. Copia el contenido de esa carpeta nueva dentro de tu carpeta original de Keyshift y elige **Reemplazar los archivos en el destino** cuando Windows pregunte.
4. Si la nueva versión modifica el archivo `requirements.txt`, repite el paso 3 de la instalación.
5. Abre Keyshift desde tu acceso directo habitual o desde `Keyshift.pyw`.

Las reasignaciones se guardan en una carpeta separada, por lo que sustituir los archivos de la aplicación normalmente no las elimina. La versión 0.2.0 lee las preferencias anteriores, incluido el antiguo identificador de Shift derecho. Después de guardar ajustes en 0.2.0, las versiones antiguas no pueden leer el formato nuevo de combinaciones. Si quieres poder volver a una versión anterior, guarda una copia de `%APPDATA%\Keyshift\settings.json` antes de actualizar.

### Mover Keyshift a otra ubicación

Primero entra en Settings y desmarca **Start with Windows**. Cierra Keyshift por completo, mueve la carpeta entera y abre `Keyshift.pyw` desde su nueva ubicación. Crea de nuevo el acceso directo del escritorio y, si quieres, reactiva **Start with Windows**. El acceso directo anterior y el arranque automático apuntaban a la ubicación antigua.

### Desinstalar Keyshift

1. En Settings, desmarca **Start with Windows**.
2. Pulsa el botón rojo **Exit Keyshift**.
3. Borra la carpeta de Keyshift y su acceso directo del escritorio.

Si también quieres borrar las preferencias y las reasignaciones guardadas, pulsa **Windows + R**, escribe `%APPDATA%\Keyshift` y pulsa Intro. Una vez cerrada la aplicación, elimina `settings.json` o esa carpeta de preferencias. Esto borra las reasignaciones guardadas. No hace falta desinstalar Python ni sus complementos, ya que otros programas podrían utilizarlos.

## 7. Solución de problemas

| Problema | Qué hacer |
| --- | --- |
| No se reconoce `python` o se abre la Store | Instala Python siguiendo el paso 1 y vuelve a abrir CMD. Prueba `py --version`. Si únicamente funciona `py`, sustituye `python` por `py` en los comandos de instalación, comprobación y búsqueda de ruta. |
| No se encuentra `requirements.txt` | Has abierto CMD en otra carpeta. Ciérralo, entra en la carpeta que contiene `requirements.txt` y escribe `cmd` en la barra de direcciones del Explorador. |
| Aparece `No module named PySide6` | Repite el paso 3 de instalación. Comprueba que abres Keyshift con la misma instalación de Python donde instalaste PySide6. |
| Falta `pip`, falla la descarga o no se permite instalar el complemento | Comprueba que Python se instaló correctamente y que tu equipo y red permiten instalar paquetes. Si el ordenador está gestionado y sigue bloqueado, consulta al soporte correspondiente. |
| Al hacer doble clic se abre un editor, una terminal negra o el selector de programas | Sigue las instrucciones del apartado 2 para abrir `Keyshift.pyw` con `pythonw.exe`, o utiliza el acceso directo de Keyshift si ya lo has creado. |
| Parece que no se abre nada | Busca el icono junto al reloj o en la barra de tareas. Quizás ya esté abierto. Si no, abre CMD desde la carpeta de Keyshift y ejecuta `python keyshift.py`. En este modo se muestra una terminal a propósito para poder leer los errores. |
| No puedo crear el acceso directo o activar el inicio automático | Keyshift muestra el error en Settings. Comprueba que la carpeta está descomprimida y completa, y que tu instalación de Python incluye un `pythonw.exe` accesible. Puedes seguir abriendo la aplicación manualmente si es compatible. |
| Una tecla no se detecta | Pulsa su casilla, pulsa una tecla o mantén pulsados los modificadores deseados, pulsa la tecla principal y suelta todas las teclas antes de que transcurran 10 segundos. No cambies de ventana. Si se cancela, pulsa la casilla de nuevo. |
| No puedo guardar una reasignación | No puedes elegir exactamente la misma tecla o combinación como original y reemplazo, ni reasignar dos veces el mismo origen. Elimina antes su reasignación anterior. |
| La tecla sigue escribiendo el carácter anterior | Comprueba que pone **Enabled**, que las teclas están en el orden correcto en la tabla y que Bloq Num y el idioma del teclado son los adecuados. Prueba primero en el Bloc de notas. Si falla solo en un programa, este puede aplicar su propio formato o restricciones. |
| Necesito recuperar el teclado normal ya | Pulsa **Paused** o elige **Exit** desde el icono junto al reloj. Si no responde, utiliza el ratón para abrir el **Administrador de tareas** haciendo clic derecho en la barra de tareas, identifica únicamente el proceso de Python que corresponde a Keyshift y finalízalo. No cierres otros procesos de Python. |
| Windows o el software de empresa bloquea la aplicación | No modifiques los permisos de carpetas ni la configuración de seguridad para forzar su ejecución. Usa un método admitido o consulta al administrador del equipo. |

## 8. Privacidad y limitaciones

Keyshift no registra lo que escribes, no guarda el historial de pulsaciones y no envía datos a Internet. Guarda únicamente las reasignaciones que has elegido y tus preferencias en `%APPDATA%\Keyshift\settings.json`. La comunicación local entre instancias solo sirve para pedir que se muestre la ventana existente.

Keyshift v0.2.1 permite reasignar teclas físicas individuales y combinaciones con Ctrl, Alt y Shift. No incluye macros, secuencias, perfiles ni reglas específicas por aplicación. Windows y AltGr no se admiten como modificadores independientes de combinaciones; Alt/AltGr y los atajos del sistema dependen de Windows y de la distribución del teclado. Algunas teclas especiales, como Pause e Impr Pant, no son compatibles. Los atajos protegidos de Windows y las aplicaciones elevadas están sujetos a restricciones del sistema. Pulsar a la vez la tecla física de reemplazo y otra tecla reasignada a la misma puede provocar un comportamiento ambiguo al soltarlas.

Esta es una versión en desarrollo. Se han probado la lógica y la interfaz con entradas simuladas; faltan pruebas completas en Windows real del teclado (incluidas las combinaciones y Shift derecho en distintos dispositivos), la bandeja, la reapertura, los accesos directos y el inicio automático. Antes de utilizarla habitualmente, prueba una reasignación en el Bloc de notas, páusala, vuelve a activarla y cierra la aplicación para comprobar que recuperas el comportamiento normal del teclado. Las capturas muestran la interfaz real con reasignaciones de ejemplo.

**Licencia:** MIT. Consulta [LICENSE](LICENSE).
