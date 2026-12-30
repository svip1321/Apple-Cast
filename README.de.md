<p align="center"><img src="apple_cast_logo_n.png" alt="Apple Cast" width="112"></p>

# Apple Cast · Drahtlose Bildschirmübertragung für Windows

[简体中文](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

AirPlay-Empfänger für Bildschirmspiegelung und Audio unter Windows, ergänzt um optionalen, experimentellen beidseitigen AirDrop-Dateitransfer.

> Aktuelle Version **v2.0.5**; ältere Versionen v2.0.3, v2.0.2 und v1.0.1 (vormals v2026.12.04). [v2.0.5 Release](https://github.com/svip1321/Apple-Cast/releases/tag/v2.0.5)

### v2.0.5 · Windows-11-Kompatibilitäts-Hotfix (2026-12-30)

- Behebt die fehlende Maus- und Tastatureingabe bei sichtbaren Fenstern unter Windows 11 durch Rücknahme der problematischen geschichteten Fensterabrundung; Fensterknöpfe und Animationen bleiben erhalten.
- Stellt die GStreamer-Ausgabe nach erneuter Verbindung nach dem Bildschirmschlaf wieder her; korrigiert die transparente Ziehebene über den Fensterknöpfen und verwendet den normalen Pfeilcursor. Die Größenänderung an den Ecken bleibt erhalten.
- Erkennt v2.0.1–v2.0.4 und deren Installationspfad, beendet alte Programm-/Spiegelungsprozesse und stoppt den vorhandenen optionalen AirDrop-Dienst vor dem Austausch. Benutzerdaten bleiben erhalten; keine automatische Treiberinstallation.
- Bildqualität, Audio-/Video-Latenzeinstellungen und AirDrop-Verbesserungen bleiben unverändert. Entwicklerbericht: 15 H.265-, 6 H.264-Starts und zwei simulierte Wiederaufnahmen mit je 60 Frames erfolgreich. 67 Regressionstests, sechs lokale Dienstzyklen und 1.131 Dateiüberprüfungen bestanden; reale Windows-11-/iPhone-Abnahme steht noch aus.

### v2.0.3 · Fenster, AirPlay und AirDrop (2026-12-30)

- **Fenster:** Der aktuelle Einstieg `main.pyw` wird mit Python, pywebview (WebView2) und der nativen C++-Fensterkomponente paketiert. HTML/CSS/JS bleiben erhalten. Eigene Schaltflächen oben rechts zum Schließen, Minimieren und Maximieren/Wiederherstellen mit Hover-Rückmeldung ersetzen die Titelleiste. Verschieben, Größenänderung, Designs und hohe DPI bleiben unterstützt; Windows 10 nutzt den Kompatibilitätspfad.
- **AirPlay:** aktueller UxPlay/GStreamer-Motor einschließlich aktualisierter nativer Steuerung des Spiegelungsfensters. CPU/GPU-Decodierung, 1080p/1440p/2160p, H.264/H.265, WASAPI und verlustfreies Audio bleiben verfügbar. Start/Stopp, lokale RTSP-Antwort, Geräteerkennung und Prozessbereinigung wurden geprüft; Qualität und Latenz hängen von Hardware und Netzwerk ab.
- **AirDrop:** NekoDrop bleibt der Motor; die zugehörige Logik für laufende Suche, Aktualisierung, BLE-/Verbindungswiederherstellung, Sende-/Empfangszeitlimits, verspätete Bestätigungen, Abbruch und Aufgabenbereinigung wurde korrigiert. Optionale Treiber/Dienste werden separat eingerichtet, nicht automatisch durch das MSI. Hardwarekompatibilität variiert.
- **Installation und Prüfung:** sieben Sprachen mit englischem Rückfall, Desktop-/Startmenü-Verknüpfungen, Deinstallation, Installationspfad und getrennte Benutzerdaten. 31 Schnittstellen, vier lokale AirPlay- und zwei AirDrop-Dienstzyklen, 67 Regressionstests einschließlich bidirektionaler Loopback-Übertragung mit echtem Motor sowie exakt 1.131 extrahierte Installationsdateien bestanden. Drahtloses Audio/Video und AirDrop mit einem echten iPhone sind für diesen Build noch nicht geprüft.

> Die folgenden Angaben zu v2.0.3, v2.0.2 bleiben historische Referenz. Aktuelle Quellstruktur und MSI-Build: [SOURCE.md](SOURCE.md) und [Build-Hinweise](packaging/msi-v2.0.5/README.md).

**2.0.2 Installationsupdate:** ursprüngliche logische Fenstergröße 1200×720; DPI wird nur auf physische Pixel umgerechnet, ohne WebView-Layout oder Videoproportionen zu verändern. MSI-Sprachauswahl mit sieben Sprachen, unterstützt vorkonfigurierter Standardsprache sonst Englisch, manuell änderbar. Desktop- und Startmenüverknüpfungen sowie `uninstall.exe` für die interaktive Windows-Installer-Deinstallation mit erhaltenen Benutzerdaten. AirDrop-Treiber separat; Systemmeldungen/UAC und Fensterrundung durch Windows.

Verzeichnisregel: Bei Auswahl von `C:\TEMP` erfolgt die Installation in `C:\TEMP\Apple Cast`; heißt der letzte Ordner bereits Apple Cast, wird er direkt verwendet.

## 1. Neu und verbessert

- Bildschirmspiegelung, ALAC-Audio und adaptiver Empfang; tatsächliche Auflösung und Codec im Protokoll statt nur angeforderter Werte.
- Experimenteller AirDrop-Versand und -Empfang: echte Geräteerkennung, Dateiauswahl, Drag-and-drop, Fortschrittsringe, Abbruch und Abschlussbestätigung.
- GPU- und WASAPI-Geräteerkennung, Geräteauswahl und Aktualisierung, Prüfung auf nicht mehr verfügbare Geräte.
- Sieben Oberflächensprachen, Hell/Dunkel/System, animierte Einstellungsbereiche, Ecken, Federbewegungen, Dialogkarten.
- Ordnerpaket und verifiziertes selbstentpackendes Einzel-EXE; lokale Einstellungen, Sicherung, Prozessbereinigung, Diagnose und separate AirDrop-Wartung.

AirPlay nutzt das lokale Netzwerk, auch wenn der PC per Ethernet angeschlossen ist. Kein USB-Mirroring, keine Fernsteuerung des iPhones. Kein Versprechen von 120 fps, Null-Latenz, DRM-Wiedergabe oder vollständiger Gerätekompatibilität.

## 2. Voraussetzungen

Windows 10/11 x64; .NET Framework 4.8 und [Microsoft WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) für die Paketversion, kein separat installiertes Python. Der bisherige AirPlay-Test erfolgte mit iOS 27 und Windows 10/11; andere iOS-, iPadOS- und macOS-Versionen sind nicht umfassend getestet.

Für AirPlay müssen Sender und PC im gleichen erreichbaren LAN sein (Ethernet oder WLAN am PC); kein Bluetooth oder AirDrop-Treiber erforderlich. Direct3D H.264/H.265-Hardwaredecodierung empfiehlt sich; CPU ist der Ausweichweg. Experimentelles AirDrop benötigt Windows x64 Build 19041+, einen PCI-Ethernetadapter mit Standardgateway, einen kompatiblen freien PCIe-/USB-WLAN-Adapter und BLE-Werbefähigkeit für aktive Suche. [NekoDrop v3.7.4](https://github.com/zheznanohana/nekodrop/releases/tag/v3.7.4).

## 3. Installation

1. Nur ein vertrauenswürdiges vollständiges Paket verwenden. Ordnerpaket vollständig entpacken; `AppleCast.exe` mit `components/`, `runtime/`, `tools/`, `licenses/` und leerem `data/` starten. `portable/` ist dabei optional.
2. Einzeldatei `win_exe/portable/AppleCast.exe` genügt separat. Beim ersten Start wird das Paket in `%LOCALAPPDATA%\Apple Cast\packages` entpackt und geprüft; gleiche Version wird wiederverwendet. Einstellungen und Identität liegen unter `%LOCALAPPDATA%\Apple Cast\data`. Genügend freien Speicher bereithalten; nach Beenden dürfen ungenutzte Versionsordner entfernt werden, data behalten.
3. Fehlendes WebView2 über den offiziellen x64 Evergreen-Installer installieren. Wenn Smart App Control unter Windows 11 Komponenten blockiert, eine vertrauenswürdige signierte Version oder Administratorprüfung bevorzugen, statt systemweite Schutzmechanismen auszuschalten.
4. AirDrop ist standardmäßig nicht erforderlich und separat konfigurierbar.

**MSI 2.0.5:** passenden Installer starten, Installationspfad wählen (Standard C:\Program Files\Apple Cast), über Startmenü öffnen oder Windows-Einstellungen deinstallieren. Benutzerdaten, Logs und WebView2-Cache unter %LOCALAPPDATA%\Apple Cast\data. Keine automatische AirDrop-Treiberinstallation; Abschnitt 7 und [MSI-Anleitung](INSTALL-MSI.md) beachten. Ein unsigniertes Testpaket ist keine Store-Zertifizierung.

## 4. Verbindung Schritt für Schritt

| Modus | Apple-Gerät | PC |
|---|---|---|
| Bildschirmspiegelung | Kontrollzentrum → Bildschirmspiegelung → Empfänger | Separates Video mit Ton |
| Verlustfreies Audio · ALAC | Musikwiedergabe → AirPlay-Audioausgabe → Empfänger | Nur Audio, Codec laut Protokoll |
| Adaptiv (Standard) | Einer der beiden Wege | Wartet auf beide Verbindungsarten |

Gleiches LAN verwenden. Empfängername eingeben (1–50 UTF-8-Bytes, kein Anführungszeichen, führender Bindestrich oder abschließender Rückstrich). Modus/Qualität/Decoder/Ton auswählen und Empfang starten; Firewall nur in vertrauenswürdigen privaten Netzen erlauben. Auf iPhone/iPad den Namen im passenden Menü wählen; Mac-Funktion ist nicht vollständig erprobt. Empfangsgröße, Codec und GPU-Status prüfen. Nach Trennung wartet der Empfänger auf die nächste Verbindung. Änderungen erfordern Stoppen, Einstellen, Neustart und neue Verbindung. Schließen des Videofensters beendet den Empfang; Schließen der Steuerung verlangt Bestätigung, doppeltes Starten zeigt einen Hinweis.

## 5. Bild, Ton und Fenster

| Einstellung | Wirkung |
|---|---|
| 1080p | 1920×1080 @ 60 fps, Kompatibilität |
| 1440p (Standard) | 2560×1440 @ 60 fps, HEVC-Anforderung |
| 2160p | 3840×2160 @ 60 fps, HEVC-Anforderung |
| GPU automatisch / ausgewählt | Direct3D-Hardwaredecoder bevorzugt, verfügbare Geräte |
| CPU mehrfädig | Software-Decodierung |
| WASAPI (Standard) | Standard- oder ermittelter Audioendpunkt, geringe Latenz |
| DirectSound / Auto | Alternative Ausgänge |
| Audio-Kompatibilität | Ohne Warten auf Sender-Zeitstempel, eventuell schlechtere Synchronität |

Tatsächliche Werte hängen von Sender, Netzwerk und Decoder ab. `ALAC 44100/16/2` bedeutet 44,1 kHz/16 Bit/Stereo Apple Lossless dieser Sitzung. Spiegel-Audio kann AAC-ELD sein; Bit-Perfect ist nicht zugesichert.

Steuerfenster 1200×720, Minimum 460×560. Das modifizierte Video-Fenster blendet am Ort ein/aus und passt sich dem Videoformat an. Bild ziehen, an einer Ecke proportional skalieren, oben Vollbild/Wiederherstellen, Minimieren, Schließen. Standard-, iPhone-inspirierte oder adaptive Rundungen abhängig von System und Engine; Hoch-/Querformat folgt dem Bild. Reduzierte Bewegung wird berücksichtigt.

## 6. Oberfläche und Interaktion

Vereinheitlichte aufklappbare Menüs für Qualität, Hardware, AirDrop, Ton, Sprache, Thema und Extras mit Scrollen in den sichtbaren Bereich. Sieben Sprachen (简体中文, English, Deutsch, Español, Français, 日本語, 한국어), Hell, Dunkel, System. Eigenes Layout, Karten, Texte, Farben, Symbolinteraktionen, Federkurven und Übergänge; Keyframes werden dem Browserrenderer übergeben, nicht durch Python pro Frame gesteuert. Tatsächliche Bildrate wird gemessen. Hardwarezustand oben im Log, kurzlebige Hinweise, modaler Beenden-Dialog; AirDrop-Gerätekarten und Fortschrittsringe. Eigenes Avatarbild nur lokal, nicht das iPhone-Kontaktbild.

## 7. AirDrop (experimentell)

Normales AirPlay benötigt **keine Treiberinstallation**. Vollständige Anleitung: `runtime/airdrop/README.md` im vollständigen Paket/Quellbaum.

1. PC an Ethernet anschließen, WLAN-Verbindungen trennen, kompatibles WLAN-Modul eingeschaltet und frei lassen; Bluetooth am PC, WLAN/Bluetooth am iPhone aktivieren. Originaltreiber sichern, bestehende NekoDrop-Dienste nicht überschreiben; Administrator bei verwalteten PCs fragen.
2. Empfang stoppen → AirDrop → Prüfen/Konfigurieren oder `tools/AirDrop.cmd`. Menü **3** nur prüfen, **1** installieren, **4** aktualisieren, **2** deinstallieren, **0** beenden. Apple Cast und NekoDrop vor Install/Update beenden, Änderungen lesen, Y/UAC bestätigen.
3. Apple Cast öffnen, AirDrop aktivieren und Empfang starten. Dienst nach Bedarf; bei Inkompatibilität deaktivieren. Stoppen gibt den WLAN-Adapter zurück.
4. Empfang: rundes AirDrop-Symbol → Empfangsordner (Standard Desktop); iPhone → Datei/Foto → Teilen → AirDrop → PC; Absender prüfen und annehmen. Empfangsordner öffnen; alte Dateien bleiben.
5. Senden: iPhone entsperren, bei Bedarf „Alle für 10 Minuten“; 1–100 normale Dateien wählen/ziehen, Namen prüfen, wirklich gefundenes Gerät wählen und am Telefon bestätigen. Ring zeigt echten Fortschritt; Abschluss erst nach Empfangsbestätigung. Karten schließen unterbricht nicht.
6. „Geräte aktualisieren“ wird beim Senden zu „Senden abbrechen“; nur den aktuellen Auftrag abbrechen. Kein automatischer Neuversand. Wartezeit 60 s, Upload ohne Fortschritt 45 s, Abschlussbestätigung 135 s, Abbruchfrist 5 s. Fehlt Bestätigung, Empfängerdateien prüfen.
7. Empfang standardmäßig jede Anfrage bestätigen. Option „Gerät merken“ nur für Sitzung nach erfolgreichem Speichern, anhand lokaler Adresse/Name/Modell; keine sichere Identitätsprüfung. Nur vertrauenswürdig verwenden; Trennung/Stop/Vergessen löscht Merkhilfe, Links weiter bestätigen.

Setup installiert NekoDropService, Treiber und lokales Signaturzertifikat; SHA-256-Prüfung, Firewall auf festgelegte link-lokale IPv6-Bereiche und Engine-Ports begrenzt. Lokale Signatur ist keine Herstellersignatur. Menü 2/Y prüft Adapterrückgabe, entfernt registrierte Dienst-/Treiber-/Firewall-/Zertifikatsdaten; empfangene Dateien bleiben. Frühere Treiberstände möglicherweise nicht vollständig wiederherstellbar. Keine privaten Schlüssel/Identitäten anderer PCs kopieren.

## 8. Fehlerbehebung

- Programm startet nicht: x64, WebView2 und vollständiges Paket prüfen.
- Empfänger fehlt: Dienst, erreichbares LAN, AP/Gast-Isolation, mDNS, private Firewall prüfen.
- Schwarzbild/Ruckeln: neu verbinden, 1080p, CPU/anderen GPU-Decoder versuchen; HEVC und ausgehandelte Auflösung kontrollieren.
- Kein Ton: richtigen Endpunkt, Lautstärke, DirectSound/Auto/Kompatibilität prüfen. `first packet received` heißt Paket empfangen; `decoded PCM reached the output pipeline` nur an Ausgabe übergeben, kein Beweis für Lautsprecherton.
- AirDrop-Liste leer: BLE-Werbung, WLAN-Adapter und iPhone-Sichtbarkeit; im iPhone-Teilen/AirDrop-Menü warten, nur tatsächlich erkannte Geräte auswählen. BluetoothError(1) bedeutet momentan nicht verfügbarer Funk, kein Hardwaredefektbeweis. Bei fehlender Quittung Dateien kontrollieren.
- [Issues](https://github.com/svip1321/Apple-Cast/issues): Windows-/Apple-Version, Modus, GPU/Netz/Ton, Reproduktionsschritte und anonymisiertes `data/receiver.log`; niemals persönliche Daten, Seriennummern, Schlüssel, komplette data-Verzeichnisse.

## 9. Quellstart und Build

64-Bit CPython 3.13/3.14/3.15, empfohlen 3.15.2; für Build 3.15. Tcl/Tk, WebView2 und vollständige Komponenten erforderlich. Falls das öffentliche Repository nur Teile enthält, vollständigen Quellbaum und zulässige Laufzeitkomponenten beschaffen.

```bat
cd /d C:\Apple
py -3.15 -m pip install -r requirements.txt
tools\setup-engine.cmd
pyw -3.15 main.pyw
```

Kompatiblen vorhandenen UxPlay/GStreamer-Pfad verwenden, sofern vorhanden. MSYS2 UCRT64/GStreamer/mDNS; UxPlay-1.74-Basiscommit `fbd040e70e754e01fa7e6df810fecd08b6484ada`, modifizierte Engine `uxplay-animated.exe`. Build: 64-Bit Python 3.15, .NET Framework 4.8 C#-Compiler und vollständige Komponenten, `build_win_exe.bat` ausführen. PyInstaller onedir und C#-Entpacker prüfen Dateien, Manifest, Lizenzen und erzeugen `win_exe/AppleCast.exe` sowie `win_exe/portable/AppleCast.exe`. Für 2.0.2 baut `native_host/build_native.py` den C#-WinForms-WebView2-Host und Python-Hintergrundprozess; `tools/build_msi.py` und `tools/verify_msi.py` erstellen und prüfen das MSI. Details in der [MSI-Anleitung](INSTALL-MSI.md). Die obigen Python-/EXE-Schritte bleiben als Alt-Host-Referenz.

## 10. Struktur

| Pfad | Aufgabe |
|---|---|
| `main.pyw` | Start und Einzelinstanz |
| `apple_cast/app.py` | WebView2-Fenster und Bridge |
| `apple_cast/receiver.py`, `devices.py` | Empfang, Prozess, Einstellungen, Logs, GPU/WASAPI |
| `apple_cast/airdrop.py`, `drop_transfers.py` | AirDrop-Dienst, Transfer und Quittungen |
| `apple_cast/web/` | HTML/CSS/JS, Sprachen, Themen, Motion |
| `tools/`, `runtime/msys64/`, `runtime/source/` | Build, Engine und Quellmaterial |
| `runtime/airdrop/` | Experimentelles Setup und Lizenzen |
| `data/` | Lokale Einstellungen/Logs/WebView2; niemals persönliche Daten mitverteilen |
| `build_win_exe.py`, `build_win_exe.bat` | Build |
| `AppleCast-LICENSE.txt` | Rechte und Hinweise |

2.0.1: C# WinForms + natives WebView2 mit unveränderten HTML/CSS/JS-Ressourcen, asynchroner Nachrichtenbrücke `native_host/bridge.js` und Python-Hintergrundprozess `AppleCastBackend.exe` ohne pywebview/pythonnet; unabhängig davon UxPlay/GStreamer. Alter Host: pywebview 6.2.1. Keine garantierte Bildrate. NekoDrop/AWDL ist separater Transferpfad, nicht AirPlay.

## 11. Eigene Gestaltung, Rechte und Patente

Copyright © 2026 Clumsy Fawn (粗糙的鹿包 / svip1321). Eigene Beiträge: Steuerungs- und Kartenlayout, Typografie/Farben, Texte und Symbol-Interaktionen; Feder-/Menü-/Scrollbewegungen, modale und Transfer-Zustände; eigene Geräte-/Prozessverwaltung, Einstellungs-Backup und Diagnose; auf der GPL-Engine basierende Fenster-Anpassung, Rundungen und Skalierung; AirDrop-Steuerung, Warteschlange, Abbruch/Timeout/Quittung und Konfigurationsablauf; geprüfter Entpacker, Versionswiederverwendung und Ressourcenintegrität. Keine Beanspruchung fremder Protokolle/Marken/Engine/Hardwaretreiber.

**Patentregister:** keine nachprüfbaren Anmelde-, Veröffentlichungs-/Patentnummern, Länder, Ansprüche oder Rechtsstände in den Projektunterlagen. Keine Behauptung „angemeldet“, „erteilt“ oder „exklusiv“. Die Liste beschreibt Softwarebeiträge, keine Patentrechte. Bei späterem Nachweis Titel, Anmelder, Land, Nummer, Datum, Status und offizielles Register angeben.

## 12. Komponenten und Lizenzen

| Komponente | Zweck | Lizenz |
|---|---|---|
| [UxPlay](https://github.com/FDH2/UxPlay) | AirPlay, modifizierte Engine | GPL v3/je nach Upstream |
| [GStreamer](https://gstreamer.freedesktop.org/) | Medien/Plugins | Je Komponente |
| [NekoDrop](https://github.com/zheznanohana/nekodrop) v3.7.4 | AirDrop | GPL-2.0 und Komponentenlizenzen |
| [pywebview](https://github.com/r0x0r/pywebview), [CPython](https://www.python.org/) | Alter Host, SDK-Buildabhängigkeit und Python-Laufzeit | Jeweilige Lizenz |
| [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) | Rendering | Microsoft-Bedingungen |
| [MSYS2](https://www.msys2.org/), [PyInstaller](https://pyinstaller.org/) | Build | Jeweilige Lizenz |

AWDL, Treiber, Firmware, GPUI: `runtime/airdrop/licenses/` und Paket `licenses/`. [Komponenten](https://github.com/svip1321/Apple-Cast/blob/main/COMPONENTS.md), [AppleCast-LICENSE.txt](AppleCast-LICENSE.txt). Bei Weitergabe modifizierter UxPlay-Binaries Urheberrecht/Lizenz und vollständigen passenden Quellcode/Buildskripte gemäß GPL bereitstellen; eigene Lizenz beschränkt nicht unabhängige Upstream-Rechte. Marken Apple, AirPlay, AirDrop, iPhone, iPad, Mac gehören den Rechteinhabern; keine offizielle Beziehung zu Apple Inc.

## 13. Autor und Support

[Clumsy Fawn (svip1321)](https://github.com/svip1321) · Autor; OpenAI Codex · KI-Programmierhilfe. [Projekt](https://github.com/svip1321/Apple-Cast) · [Issues](https://github.com/svip1321/Apple-Cast/issues) · svip1321@gmail.com
