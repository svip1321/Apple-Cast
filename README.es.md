<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Duplicación de pantalla inalámbrica para Windows

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

Receptor AirPlay de pantalla y audio para Windows, con envío y recepción experimentales y opcionales mediante AirDrop.

> Versión actual **v2.0.5**; versiones anteriores v2.0.3, v2.0.2 y v1.0.1 (antes v2026.12.04). [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Corrección de compatibilidad con Windows 11 (2026-12-30)

- Corrige la falta de respuesta del ratón y el teclado en ventanas visibles de Windows 11 al revertir el método de esquinas redondeadas con capas que podía afectar a la entrada y al foco. Conserva los controles de ventana y sus animaciones.
- Restablece la salida del decodificador GStreamer al reconectar después de suspender la pantalla, corrige la capa de arrastre que ocultaba los controles y usa el cursor de flecha normal. Conserva el redimensionamiento por las esquinas.
- Detecta las versiones 2.0.1–2.0.4 y su ruta de instalación; cierra los procesos anteriores y detiene el servicio AirDrop opcional existente antes de sustituir archivos. Conserva los datos y no instala controladores automáticamente.
- Se mantienen la calidad, los parámetros de latencia y las mejoras de AirDrop. El desarrollador informó de 15 arranques H.265, 6 H.264 y dos recuperaciones simuladas de 60 fotogramas cada una. La MSI superó 67 pruebas de regresión, seis ciclos locales de servicio y 1.131 verificaciones de archivos; falta la validación física de Windows 11 y iPhone.

### v2.0.3 · Ventanas, AirPlay y AirDrop (2026-12-30)

- **Ventana:** se empaqueta el `main.pyw` actual con Python, pywebview (WebView2) y el componente nativo C++, manteniendo HTML/CSS/JS. Los controles personalizados superiores derechos de cierre, minimización y maximización/restauración con respuesta al puntero reemplazan la barra de título. Se mantienen arrastre, tamaño, temas y DPI alto; Windows 10 utiliza la ruta compatible.
- **AirPlay:** incorpora el motor UxPlay/GStreamer actual y los controles nativos actualizados de la ventana de proyección. Se conservan decodificación CPU/GPU, 1080p/1440p/2160p, H.264/H.265, WASAPI y audio sin pérdida. Se comprobaron inicio/parada, respuesta RTSP local, enumeración de dispositivos y cierre de procesos; calidad y latencia dependen del equipo y la red.
- **AirDrop:** conserva NekoDrop e integra correcciones en descubrimiento continuo, actualización, recuperación BLE/enlace, plazos de envío y recepción, confirmaciones tardías, cancelación y liberación de tareas. Los controladores y servicios opcionales se configuran por separado; el MSI no los instala automáticamente. La compatibilidad depende del hardware.
- **Instalación y verificación:** siete idiomas con inglés de respaldo, accesos directos de escritorio e Inicio, desinstalación, ruta de instalación y datos de usuario separados. Se verificaron 31 interfaces, cuatro ciclos locales de AirPlay y dos de AirDrop, 67 pruebas de regresión (incluida transferencia bidireccional en bucle local con el motor real) y la extracción exacta de 1.131 archivos. Falta probar audio/vídeo inalámbrico y AirDrop con un iPhone físico en esta versión.

> La documentación de v2.0.3, v2.0.2 que sigue es una referencia histórica. Consulte [estructura de código](SOURCE.md) y [notas de compilación MSI](packaging/msi-v2.0.5/README.md) para v2.0.5.

**Actualización de instalación 2.0.2:** conserva ventana lógica original 1200×720; DPI solo convierte píxeles físicos, sin deformar el diseño WebView ni la relación de aspecto de vídeo. MSI ofrece primero siete idiomas, preselecciona el predeterminado admitido del sistema o inglés, modificable manualmente. Crea accesos directos en escritorio e Inicio e instala `uninstall.exe` para desinstalación interactiva estándar conservando datos del usuario. Controladores AirDrop independientes; avisos del sistema/UAC y redondeado por Windows.

Regla de directorio: elegir `C:\TEMP` instala en `C:\TEMP\Apple Cast`; si la última carpeta se llama Apple Cast, se usa directamente.

## 1. Novedades

- Tres modos AirPlay: duplicación, audio ALAC y adaptativo; resolución y códec realmente negociados.
- AirDrop experimental bidireccional: detección de dispositivos cercanos, selección nativa y arrastre de archivos, anillos de progreso, cancelación y confirmación de entrega.
- Enumeración y selección de GPU y salidas WASAPI, actualización y comprobación de disponibilidad.
- Siete idiomas, temas claro/oscuro/sistema, menús desplegables animados, esquinas, rebotes elásticos y tarjetas de confirmación.
- Distribución en carpeta y EXE único autoextraíble verificado, configuración local, copia de ajustes, limpieza de procesos y diagnóstico por etapas.

AirPlay usa la red; el PC puede conectarse por Ethernet. No es duplicación USB ni control remoto táctil o con teclado/ratón. No se garantizan 120 fps, latencia cero, contenido DRM ni compatibilidad universal.

## 2. Requisitos

Windows 10/11 x64, .NET Framework 4.8 y [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). El paquete no requiere instalar Python aparte. Las pruebas básicas registradas corresponden a iOS 27 con Windows 10/11; otras versiones de iOS, iPadOS y macOS no están verificadas exhaustivamente.

AirPlay normal solo requiere una LAN accesible entre dispositivos y detección de red; el PC puede usar Ethernet o Wi-Fi, sin Bluetooth ni controlador AirDrop. Se recomienda decodificación Direct3D H.264/H.265; CPU como alternativa. AirDrop experimental requiere Windows x64 compilación 19041 o superior, Ethernet PCI con puerta de enlace predeterminada, adaptador PCIe/USB WLAN compatible libre y capacidad de anuncios BLE para descubrimiento activo. [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4).

## 3. Instalación y arranque

1. Obtenga un paquete completo de confianza. Extraiga la edición de carpeta y ejecute `AppleCast.exe` junto con `components/`, `runtime/`, `tools/`, `licenses/` y `data/` vacío; no copie solo ese EXE. `portable/` no es necesario para esta edición.
2. Edición de archivo único: copie solo `win_exe/portable/AppleCast.exe`. Se extrae y verifica en `%LOCALAPPDATA%\Apple Cast\packages` en el primer inicio, reutiliza la misma versión y conserva ajustes e identidad en `%LOCALAPPDATA%\Apple Cast\data`. Reserve espacio; al cerrar puede retirar carpetas de versiones no usadas, pero conserve data.
3. Si falta WebView2, use el instalador x64 Evergreen de Microsoft. Si Smart App Control bloquea componentes sin firma, prefiera una edición firmada de confianza o revisión del administrador, sin desactivar la protección general.
4. AirDrop necesita configuración explícita adicional; no es necesario para AirPlay.

**MSI 2.0.5:** ejecute el instalador correspondiente, seleccione directorio (predeterminado C:\Program Files\Apple Cast), inicio desde menú Inicio y desinstalación desde Configuración. Datos personales, registros y caché WebView2 en %LOCALAPPDATA%\Apple Cast\data. El MSI no instala controladores AirDrop automáticamente; consulte sección 7 y [guía MSI](INSTALL-MSI.md). Un paquete de prueba sin firma no está certificado por Microsoft Store.

## 4. Conectar paso a paso

| Modo | Dispositivo Apple | PC |
|---|---|---|
| Duplicación de pantalla | Centro de control → Duplicar pantalla → receptor | Ventana de vídeo independiente con sonido |
| Audio sin pérdida · ALAC | Tarjeta de música → salida AirPlay → receptor | Audio solamente, códec según registro |
| Adaptativo (predeterminado) | Cualquiera de las dos opciones | Espera ambos tipos de sesión |

Conecte a la misma LAN. Introduzca un nombre del receptor reconocible (1–50 bytes UTF-8, sin comillas dobles, guion inicial ni barra invertida final). Seleccione modo, calidad, decodificador y sonido; pulse Iniciar recepción. Permita el firewall solo en redes privadas de confianza. Seleccione el nombre en iPhone/iPad. En Mac se puede probar el centro de control, sin garantía completa. Examine resolución real, códec y GPU. Al desconectar el emisor se espera otra conexión. Para cambiar ajustes, detenga, modifique, reinicie y reconecte. Cerrar la ventana de vídeo detiene la recepción; cerrar el panel pide confirmación. Un segundo inicio muestra aviso.

## 5. Imagen, sonido y ventana

| Opción | Solicitud/efecto |
|---|---|
| 1080p | 1920×1080 @ 60 fps, compatibilidad |
| 1440p (predeterminado) | 2560×1440 @ 60 fps, HEVC |
| 2160p | 3840×2160 @ 60 fps, HEVC |
| GPU automática / seleccionada | Prioridad a decodificadores Direct3D disponibles |
| CPU multihilo | Decodificación por software |
| WASAPI (predeterminado) | Salida por defecto o detectada, opción baja latencia |
| DirectSound / automático | Alternativas de salida |
| Compatibilidad de sonido | Sin esperar marcas de tiempo, puede afectar sincronía |

Los valores efectivos dependen del emisor, red, códec y hardware. `ALAC 44100/16/2` significa Apple Lossless 44,1 kHz, 16 bits, estéreo de esa sesión. La duplicación puede usar AAC-ELD; no se garantiza audio bit-perfect.

Panel inicial 1200×720, mínimo 460×560. La ventana de vídeo modificada aparece/desaparece en el lugar y respeta proporciones. Arrastre la imagen para mover y las esquinas interiores para escalar; en la parte superior se muestran pantalla completa/restaurar, minimizar y cerrar. Las esquinas predeterminadas, estilo iPhone o adaptativas dependen del sistema y motor. Orientación según vídeo; se respeta la reducción de movimiento cuando es aplicable.

## 6. Interfaz y personalización

Menús plegables unificados para calidad, hardware, AirDrop, sonido, idioma, tema y opciones. Al expandir se desplazan a la zona visible. Chino simplificado, inglés, alemán, español, francés, japonés y coreano; tema claro, oscuro o del sistema. Diseño propio de tarjetas, textos, colores, símbolos e interacciones; curvas elásticas y transiciones por fotogramas clave al renderizador, no un bucle Python por cada fotograma. La fluidez se mide. Estado del hardware en la cabecera del registro, avisos transitorios y confirmación modal de salida; tarjetas de dispositivos y anillos de transferencia. Avatar local, no modifica contactos del iPhone.

## 7. AirDrop experimental: configuración, envío y recepción

Mantenga desactivado si no se necesita; **AirPlay normal no instala controladores**. Guía detallada en `runtime/airdrop/README.md` del árbol/paquete completo.

1. Conecte Ethernet, compruebe red, desconecte las conexiones Wi-Fi pero deje el adaptador compatible habilitado y libre. Active Bluetooth del PC y Wi-Fi/Bluetooth del iPhone. Conserve controladores WLAN originales, no sobrescriba NekoDrop existente; consulte al administrador de equipos gestionados.
2. Detenga recepción → AirDrop → Comprobar y configurar (botón del panel), o `tools/AirDrop.cmd`. Menú **3** solo comprobación; **1** instalar, **4** actualizar, **2** desinstalar, **0** salir. Cierre Apple Cast y NekoDrop antes de instalar/actualizar, lea cambios, confirme Y y UAC.
3. Abra la aplicación, active AirDrop e inicie recepción. El servicio funciona bajo demanda; detenga para devolver el adaptador. Si falla compatibilidad desactive y use AirPlay.
4. Recibir en PC: icono redondo AirDrop junto a conexión → elegir carpeta (escritorio por defecto). En iPhone elija archivo/foto → compartir → AirDrop → PC; verifique remitente y acepte. Abra carpeta; archivos antiguos no se mueven.
5. Enviar: desbloquee iPhone, si procede active Todos durante 10 minutos temporalmente. Elija o arrastre 1–100 archivos normales, compruebe nombres, seleccione dispositivo realmente detectado, confirme en teléfono. El anillo indica progreso; completado solo con confirmación. Cerrar tarjeta no cancela.
6. Actualizar pasa a Cancelar envío; solo afecta solicitud saliente. No reenvía automáticamente. Espera 60 s, inactividad de subida 45 s, confirmación final 135 s, gracia de cancelación 5 s. Si falta confirmación compruebe archivos del destinatario antes de reenviar.
7. Recepciones se confirman individualmente. Recordar dispositivo solo durante esa sesión, tras guardado exitoso, coincide dirección local/nombre/modelo sin autenticar identidad (suplantable). Úselo en entornos de confianza; olvidar/desconectar/detener borra memoria, enlaces siguen requiriendo confirmación.

Configuración instala NekoDropService, controlador y certificado de firma local, verifica SHA-256 y restringe firewall a IPv6 de enlace local y puertos del motor. Firma local no equivale a firma de fabricante. Desinstalar menú 2/Y recupera adaptador y retira servicio/controlador/reglas/certificado registrados; conserva archivos recibidos. Versiones antiguas de controlador quizá no se restauren íntegramente. Nunca copie claves, certificados de identidad o datos de otro PC.

## 8. Solución de problemas

- No abre: revise Windows x64, WebView2, paquete completo y diagnóstico inicial.
- No aparece receptor: recepción iniciada, LAN, aislamiento AP/invitados, mDNS, firewall privado.
- Pantalla negra/entrecortada: reconectar, 1080p, CPU u otra GPU; revisar HEVC, red y resolución efectiva.
- Sin sonido: salida y volumen correctos, DirectSound/Auto/compatibilidad; `first packet received` indica paquete recibido y `decoded PCM reached the output pipeline` indica datos enviados a canalización, no que el altavoz suene.
- Lista AirDrop vacía: BLE, adaptador libre, visibilidad del iPhone. Mantenga abierta la lista compartir→AirDrop; solo elegir pares reales. BluetoothError(1) indica radio no disponible en ese momento, no prueba de daño. Verifique archivo antes de repetir si falta recibo.
- [Issues](https://github.com/svip1321/Apple-Cast/issues): indique SO/dispositivo, modo, GPU/red/audio, pasos y `data/receiver.log` anonimizado; no adjunte archivos privados, números de serie, claves ni carpetas data.

## 9. Ejecutar y compilar código completo

CPython de 64 bits 3.13/3.14/3.15 para fuente (recomendado 3.15.2); compilación requiere 3.15. Tcl/Tk, WebView2 y componentes completos. Si el repositorio público contiene solo parte del código, obtenga árbol completo y componentes autorizados.

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

Puede usar una instalación compatible existente. MSYS2 UCRT64/GStreamer/mDNS, UxPlay 1.74 commit `fbd040e70e754e01fa7e6df810fecd08b6484ada`; motor modificado `uxplay-animated.exe`. Compilar con Python 3.15 x64, compilador C# .NET Framework 4.8 y componentes completos: `build_win_exe.bat`. PyInstaller onedir y extractor C# verifican componentes, licencias, manifiesto, estructura y producen `win_exe/AppleCast.exe` y `win_exe/portable/AppleCast.exe`. Para 2.0.2, `native_host/build_native.py` genera el host C# WinForms WebView2 y el proceso Python; `tools/build_msi.py` y `tools/verify_msi.py` crean y verifican el MSI. Véase [guía MSI](INSTALL-MSI.md). Los comandos Python/EXE anteriores se conservan como referencia del host antiguo.

## 10. Estructura y arquitectura

| Ruta | Función |
|---|---|
| `main.pyw` | Inicio e instancia única |
| `apple_cast/app.py` | Host WebView2 y puente |
| `apple_cast/receiver.py`, `devices.py` | Recepción, configuración, procesos, log, GPU/audio |
| `apple_cast/airdrop.py`, `drop_transfers.py` | Servicio opcional, cola y recibos |
| `apple_cast/web/` | HTML/CSS/JS, tema, idioma y movimiento |
| `tools/`, `runtime/msys64/`, `runtime/source/` | Construcción y motor |
| `runtime/airdrop/` | Instalación experimental y licencias |
| `data/` | Ajustes, registros, perfil WebView2 locales; distribuir vacío |
| `build_win_exe.py`, `build_win_exe.bat` | Compilación |
| `AppleCast-LICENSE.txt` | Derechos y avisos |

2.0.1: host C# WinForms y WebView2 nativo, recursos HTML/CSS/JS sin cambios, puente asíncrono `native_host/bridge.js` y proceso Python `AppleCastBackend.exe` sin pywebview/pythonnet; UxPlay/GStreamer independiente. Host anterior: pywebview 6.2.1. No se garantiza frecuencia concreta. NekoDrop/AWDL es ruta de transferencia separada, no modo AirPlay.

## 11. Diseño original, propiedad intelectual y patentes

Copyright © 2026 Clumsy Fawn (粗糙的鹿包 / svip1321). Aportaciones propias de titularidad identificada: estructura visual, jerarquía, tarjetas, colores, textos y composición de interacción; animaciones elásticas de menú/desplazamiento, avisos y estados; control de dispositivos/procesos, configuración y diagnóstico; adaptación de ventana/proporciones/esquinas basada en motor GPL; integración AirDrop, cola, temporización, cancelación, recibos y recuperación; extracción verificada, reutilización de versión, comprobación/restauración de recursos originales. No se reclama propiedad de protocolos, marcas, motores, controladores ni símbolos de terceros.

**Registro de patentes:** no constan números, jurisdicciones, reivindicaciones ni estado legal verificable de solicitudes o patentes. No se afirma «patente solicitada», «concedida» o exclusiva; la lista describe implementación, no derechos de patente. Si se acredita una patente o solicitud, documentar título, solicitante, país, número, fechas, estado y registro oficial.

## 12. Componentes y licencias

| Componente | Uso | Licencia |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay/motor modificado | GPL v3 o versión aplicable posterior |
| [GStreamer](https://gstreamer.freedesktop.org/) | Canalización y plugins | Por componente |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | AirDrop experimental | GPL-2.0 y licencias individuales |
| [pywebview](https://github.com/r0x0r/pywebview), [CPython](https://www.python.org/) | Host antiguo, SDK de compilación y entorno Python | Licencias propias |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | Renderizado | Microsoft |
| [MSYS2](https://www.msys2.org/), [PyInstaller](https://pyinstaller.org/) | Compilación | Licencias propias |

AWDL, controladores, firmware y GPUI: `runtime/airdrop/licenses/` y `licenses/` del paquete. [Componentes](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md) y [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt). Distribuir binarios UxPlay modificados requiere avisos y código fuente correspondiente completo y scripts según GPL; las restricciones originales no sustituyen GPL ni otras licencias independientes. Marcas Apple, AirPlay, AirDrop, iPhone, iPad y Mac pertenecen a sus titulares; Apple Inc. no patrocina ni avala este proyecto.

## 13. Autor y soporte

[Clumsy Fawn (svip1321)](https://github.com/svip1321) · autor; OpenAI Codex · asistencia de programación. [Proyecto](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
