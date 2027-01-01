# English

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.21

Find a candidate WGP layout for a single BC-250 running Bazzite and the TT governor. Software tests use simulated registers. Hardware validation is pending. **A live change can freeze the entire machine.** Save your work. Keep recovery access available.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

You can clone this repository without signing in to GitHub. Run as your desktop user. Start with `./start.sh --dry-run` (simulation), then `./start.sh check` (no register writes). Only proceed after reading the [operating guide](#operation-and-interpretation). Use `./start.sh quick` before `./start.sh full`. Choose English with `--lang en`. Update with `git pull --ff-only`.

For the combined scan, preview `./start.sh tune --dry-run`. Read the temperature channels with `./start.sh sensors` before applying load.

The [planner](core.py) ranks by CU count, then clock. The [Linux adapter](linux.py) uses a temporary TT profile. The [load probe](load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for register routing, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The external manager has no explicit licence in the reviewed tree. It is fetched separately. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.

# Operation and interpretation

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

## Before testing

Use Python 3.11+, Bash, systemd, one AMDGPU render node on PCI device 1002:13fe on bus 01, UMR, libdrm, Mesa with RadeonSI, EGL and Vulkan, an active TT service and effective cooling. A running fan service does not prove actual fan rotation. Check cooling locally and close GPU applications. The first check downloads three SHA-256 verified scripts, saves the TOML under `/var/lib/bc250-cu-autotest` and reads registers. The application leaves the kernel, BIOS, Secure Boot, TPM, IOMMU and CPU voltage alone.

On Bazzite review missing packages and the proposed transaction before layering packages. Possible host packages follow.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Reboot only after successful staging and repeat the check. Stop if packages are unavailable, UMR is blocked, the governor differs or sensor data is unreliable. Package availability on the target image is unconfirmed. Keep security features enabled. The scan requires Secure Boot and an identity group. Detected boot profiles from this project or the original manager block testing. Check any other local startup scripts separately.

## Fan control and sensor comparison

The test requires no specific fan service. Before testing, verify that hardware, firmware or software cooling remains effective while TT is stopped. The manager does not write PWM settings. Independent temperature limits always apply. If bc250-fancurve.service is active, the scan additionally monitors its state. A failed service or an enabled but stopped service blocks testing. An absent service or a deliberately disabled inactive service is allowed.

Run `./start.sh fan-check` to compare temperature paths without GPU load, UMR or TT. Supply another service name to inspect it, for example `./start.sh fan-check fancontrol.service`. This selection only affects the comparison. Reading process information may require sudo. For six seconds the tool samples open temperature files held by the service and its direct children. Only known sensor names from recognizable scripts are shown. A matching path proves that a channel was open. It cannot prove how the controller uses the value. Brief reads, other interfaces and dynamic paths may escape detection. An unverified result does not imply a mismatch.

New boot profiles require the detected fan service only if it was active during installation. They do not start it. Updates leave installed boot profiles untouched. To replace one, use `remove` and confirm the new profile after a fresh full scan.

## Select commands as needed

```bash
./start.sh check
./start.sh quick
./start.sh report
./start.sh full --clocks 1500,1700,1850,2000 --cpu 90 --gpu 85
./start.sh resume
./start.sh single 0.1.4
```

The following applies to quick and full. Quick uses 1500 MHz and a 30-second final load. Full runs at least 15 minutes of final load per clock. The estimate excludes Vulkan, compilation and additional combinations. The first step must be at most 1500 MHz. Temperature limits can be lowered. TT must have safe points covering the target. The test uses the next higher point's voltage as TT does and retains thermal control. A systemd drop-in under `/run` binds the profile for TT only. The service restarts on every change. Inconsistent clock readings, lost sensors, thermal limits or known competing governors stop the test.

## Combined WGP and undervolting scan

`./start.sh sensors` shows the detected paths, readings and limits without sudo, UMR or load. See the [BC-250 sensor guide](https://elektricm.github.io/amd-bc250-docs/system/sensors/) and [k10temp documentation](https://docs.kernel.org/next/hwmon/k10temp.html).

| Driver and label | Meaning | Stop at |
| --- | --- | --- |
| k10temp / Tctl | CPU control value, may differ from Tdie | 90 °C |
| amdgpu / edge | GPU edge on PCI device 1002:13fe | 85 °C |

An independent monitor samples both channels roughly every 250 ms during tests, clock transitions, pauses and rollback. An error, changed mapping, limit violation or more than two seconds without a sample stops the test. The terminal displays temperatures, frequency and voltage during load. The report includes peaks. [Eight-core telemetry](https://github.com/higorprado/bc250-8core-telemetry-report) can give misleading per-core readings. The test uses neither these values nor a maximum across all sensors. Extra channels such as VRAM and hotspot have no separate cut-off here. A frozen kernel or a killed process can prevent software monitoring. Keep independent fan control running.

1. Try `./start.sh tune --dry-run` without hardware. Then run `./start.sh sensors` and `./start.sh check`. The combined test requires an enabled TT service, compatible safe-points TOML and VDDGFX telemetry. Only a live test can verify write support.
2. Run `./start.sh tune`. Only this mode temporarily stops TT. The WGP scan uses the existing voltage for each frequency according to the [TT source](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) and the GPU pp_od_clk_voltage interface. TT cannot throttle while stopped. Fan control remains active. Keep other clock tools closed.
3. With the best passing mask the tool also checks intermediate points between the starting and target clock. It reduces voltage in 10 mV steps by up to 40 mV. A calculation error ends the search at that point. It retests the last passing value with 10 mV headroom up to the original voltage. These are experimental parameters. Missing telemetry or a median deviation above 8 mV or 3% frequency under load stops the run.
4. TT then checks the temporary draft under varying loads for at least 15 minutes. Its maximum frequency is that of the best WGP mask. Points below the starting frequency remain unchanged. The draft is stored at `/var/lib/bc250-cu-autotest/state.draft.toml`. Normal completion restores the original mask and governor. The test leaves the original TOML untouched.
5. Review `./start.sh report`. Only a confirmed `./start.sh accept-curve` replaces the TOML and restarts TT. The safe-point table is regenerated and may lose comments. WGP activation requires separate confirmation. After a combined scan, `apply` and `persist` require the tested curve. To revert, use `remove` if necessary, then `stock` and `./start.sh undo-curve`. Rollback checks the backup and refuses to overwrite subsequent manual changes.

After a killed process reboot if clocks are uncertain or reset TT with `./start.sh recover`. Resume skips interrupted voltage search points. An interrupted voltage reference or final test may require a new run. Beta 0.1 reports remain readable but require a new test before applying results.

## Results and recovery

`state.json` and `state.txt` sit next to the TOML backup. New runs archive previous JSON. Single-WGP retests replace the active report and cannot authorize application. Simulation uses a separate `.simulation.json` inside the clone. D denotes stock WGPs. The four masks cover SE0.SH0 through SE1.SH1, bits 0 through 4 correspond to WGPs 0 through 4.

1. The 24-CU reference must pass. OpenGL samples are checked against Python. Vulkan checks calculations against the CPU and repeated rendered frames for discrepancies.
2. Each additional WGP must improve throughput individually. The threshold is over 2% per additional WGP and more than three times the sum of median absolute deviations. The final group is compared against controls with each member removed in turn. This evidence is indirect. Driver behaviour, thermal control and background activity affect results.
3. PASS covers only the tested load. FAIL indicates two verification failures. SUSPECT includes inconclusive throughput and interrupted attempts. TIMEOUT, CRASH and THERMAL stop the run. UNTESTED means no test. No result proves a physical defect. Missing power and voltage values may be null.
4. Normal cancellation restores saved registers. After a freeze reboot, read `report` and use `resume`. If a killed process left a TT profile, use `recover` first and reboot if registers are uncertain. Start a new run after a system change. No tests start on boot. State is committed atomically before switching masks and before rollback.

## Applying, reverting and removing

`apply` activates the best result live. `persist` separately saves it for the next boot. Both require a completed full test at the maximum TT safe point and explicit confirmation. Neither permanently changes the governor. The service checks kernel and TOML, then sets a persistent interlock before writing. It clears after 120 seconds of successful runtime. Later crashes are outside this window. For boot trouble temporarily append `systemd.mask=bc250-cu-autotest.service` at the boot menu. Run `./start.sh remove` and `./start.sh stock`. The English upstream `editor` allows manual changes outside the test logic.

To uninstall, remove the service, use `recover` if necessary, restore 24 CUs and delete the clone. Results and backups remain in `/var/lib/bc250-cu-autotest`. Archive them before removal. If needed, use `rpm-ostree uninstall` only for packages layered for these tests and reboot.

## Validation · 01.01.2027

Beta 0.21 adds sensor comparison and makes the fan service optional. Run `python3 -B -m unittest -v` and `bash test_bridge.sh /path/to/bc250-cu-live-manager.sh`. The latter checks the original file hash and simulates PCI, driver topology and UMR. Linux services, real GPU loads, power loss and boot behaviour await target verification. See the [project introduction](#english) for sources and licence.

# Deutsch

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.21

Das Werkzeug sucht eine WGP-Belegung für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Eine Live-Änderung kann den Rechner vollständig blockieren.** Sichere offene Arbeiten und halte einen Rückweg bereit.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Du kannst das Repository ohne GitHub-Anmeldung klonen. Starte als normaler Desktop-Benutzer. Probiere zuerst `./start.sh --dry-run` für die Simulation und dann `./start.sh check` ohne Registerschreibzugriffe. Lies vor dem ersten Lasttest die [Betriebsanleitung](#betrieb-und-auswertung). Beginne mit `./start.sh quick` vor `./start.sh full`. Mit `--lang de` wählst du Deutsch. Das Update erfolgt mit `git pull --ff-only`.

Mit `./start.sh tune --dry-run` simulierst du den Kombitest. Prüfe vor der Last die Temperaturkanäle mit `./start.sh sensors`.

Die [Testplanung](core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.

# Betrieb und Auswertung

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

## Vor dem ersten Test

Vorausgesetzt sind Python ab 3.11, Bash, systemd, ein einzelner AMDGPU-Renderknoten am PCI-Gerät 1002:13fe auf Bus 01, UMR, libdrm, Mesa mit RadeonSI, EGL und Vulkan, ein aktiver TT-Dienst und eine funktionierende Kühlung. Ein laufender Lüfterdienst belegt keine tatsächliche Drehzahl. Prüfe die Kühlung vor Ort. Schließe GPU-Anwendungen. Der erste Systemcheck lädt drei per SHA-256 geprüfte Skripte und sichert die TOML unter `/var/lib/bc250-cu-autotest`. Die Register werden dabei gelesen. Das Programm ändert weder Kernel, BIOS, Secure Boot, TPM, IOMMU noch CPU-Spannung.

Wenn auf Bazzite Werkzeuge fehlen, prüfe die fehlenden Pakete und die vorgeschlagene Transaktion. Für die Systemschicht kommen folgende Pakete infrage.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Nur bei erfolgreicher Vormerkung neu starten und erneut prüfen. Bei fehlenden Paketen, blockiertem UMR, abweichendem Governor oder falschen Sensordaten anhalten. Die Verfügbarkeit der Pakete im Zielimage ist offen. Keine Schutzfunktion abschalten. Der Test verlangt Secure Boot und eine Identity-Gruppe. Erkannte Startprofile des Originalmanagers oder dieses Projekts sperren Tests. Prüfe andere lokale Startskripte separat.

## Lüftersteuerung und Sensorabgleich

Der Test benötigt keinen speziellen Lüfterdienst. Prüfe vor dem Start, dass deine Hardware-, BIOS- oder Softwaresteuerung auch bei angehaltenem TT wirksam bleibt. Der CU-Manager schreibt keine PWM-Werte. Die unabhängigen Temperaturgrenzen gelten immer. Ist bc250-fancurve.service aktiv, überwacht der Test zusätzlich den Dienststatus. Bei Ausfall oder einem aktivierten, aber gestoppten Dienst sperrt er den Lasttest. Ein fehlender oder bewusst deaktivierter, inaktiver Dienst ist zulässig.

Mit `./start.sh fan-check` vergleichst du die Temperaturpfade ohne GPU-Last, UMR oder TT. Für einen anderen Dienst kannst du dessen Unit-Namen als Argument angeben, etwa `./start.sh fan-check fancontrol.service`. Die Auswahl gilt nur für den Abgleich. Zum Lesen der Prozessinformationen kann sudo erforderlich sein. Sechs Sekunden lang prüft das Werkzeug offene Temperaturdateien des Dienstes und seiner direkten Kindprozesse. Es gibt nur bekannte Sensornamen aus erkennbaren Skripten aus. Ein identischer Dateipfad belegt einen geöffneten Kanal. Ob dessen Wert tatsächlich in die Regelung einfließt, lässt sich damit nicht feststellen. Kurze Zugriffe, andere Schnittstellen und dynamische Pfade können unentdeckt bleiben. „Offen“ ist kein Beleg für abweichende Sensoren.

Neu eingerichtete Startprofile setzen den erkannten Lüfterdienst nur voraus, wenn er bei der Einrichtung aktiv war. Sie starten ihn nicht selbst. Bereits installierte Startprofile werden beim Update nicht geändert. Für ein neues Profil zuerst `remove` verwenden und nach einem neuen Volltest erneut bestätigen.

## Befehle nach Bedarf

```bash
./start.sh check
./start.sh quick
./start.sh report
./start.sh full --clocks 1500,1700,1850,2000 --cpu 90 --gpu 85
./start.sh resume
./start.sh single 0.1.4
```

Für quick und full gilt Folgendes. Der Schnelltest nutzt 1500 MHz und 30 Sekunden Abschlusslast. Der Volltest prüft je Takt mindestens 15 Minuten Abschlusslast. Die Restzeit schätzt die noch geplante Last ohne Vulkan, Kompilierung und zusätzliche Kombinationen. Die erste Stufe darf höchstens 1500 MHz betragen. Die Obergrenzen lassen sich absenken. TT muss die Stützpunkte bis zum Zieltakt enthalten. Der Test verwendet die Spannung des nächsthöheren Punktes gemäß TT und lässt die Temperaturregelung bestehen. Ein systemd-Drop-in unter `/run` bindet das Profil ausschließlich für TT ein. Der Dienst startet bei jedem Wechsel neu. Der Test bricht bei unplausibler Taktmessung, Sensorausfall, Temperaturgrenze oder Konflikten mit bekannten Reglern ab.

## WGP-Test und Undervolting in einem Lauf

`./start.sh sensors` zeigt die erkannten Messpfade, Werte und Grenzen ohne sudo, UMR oder Last. Die [BC-250-Sensorübersicht](https://elektricm.github.io/amd-bc250-docs/system/sensors/) und die [k10temp-Dokumentation](https://docs.kernel.org/next/hwmon/k10temp.html) erklären die Zuordnung.

| Treiber und Label | Bedeutung | Abbruch ab |
| --- | --- | --- |
| k10temp / Tctl | CPU-Regelwert, kann von Tdie abweichen | 90 °C |
| amdgpu / edge | GPU Edge am PCI-Gerät 1002:13fe | 85 °C |

Eine unabhängige Überwachung liest beide Kanäle im Abstand von etwa 250 ms, auch bei Taktwechseln, Pausen und Rückstellung. Ein Fehler, eine vertauschte Zuordnung, eine Grenzverletzung oder mehr als zwei Sekunden ohne Messung stoppt den Test. Während der Last erscheinen Temperatur, Takt und Spannung im Terminal. Die Spitzenwerte stehen im Bericht. Die [Achtkern-Telemetrie](https://github.com/higorprado/bc250-8core-telemetry-report) kann bei einzelnen Kernwerten irreführend sein. Der Test verwendet weder diese Werte noch einen Maximalwert aller Sensoren. Zusätzliche Kanäle wie VRAM und Hotspot haben hier keine eigene Abschaltung. Ein blockierter Kernel oder ein beendeter Prozess kann Softwareüberwachung verhindern. Halte die unabhängige Lüfterregelung aktiv.

1. Probiere `./start.sh tune --dry-run` ohne Hardware. Prüfe danach `./start.sh sensors` und `./start.sh check`. Der Kombitest erfordert den aktivierten TT-Dienst, eine passende safe-points-TOML und auslesbare VDDGFX-Werte. Die Schreibfunktion lässt sich erst im Test beurteilen.
2. Starte `./start.sh tune`. Nur dieser Modus stoppt den TT-Dienst vorübergehend. Der Test verwendet für die WGP-Suche die bisherige Spannung je Frequenz gemäß [TT-Quellcode](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) und die GPU-Schnittstelle pp_od_clk_voltage. TT kann in dieser Phase nicht selbst drosseln. Die Lüftersteuerung bleibt aktiv. Keine anderen Taktprogramme starten.
3. Mit der besten bestandenen Maske prüft das Werkzeug auch vorhandene Zwischenpunkte zwischen Start- und Zieltakt. Es senkt die Spannung in Schritten von 10 mV um höchstens 40 mV. Nach einem Rechenfehler endet die Suche an diesem Punkt. Es prüft den letzten bestandenen Wert mit 10 mV Reserve erneut, höchstens bis zur ursprünglichen Spannung. Diese Parameter sind experimentell. Bei fehlender Rückmeldung oder einer Abweichung des Lastmedians über 8 mV bzw. 3 % Takt stoppt der Lauf.
4. Zum Schluss prüft TT den temporären Entwurf mindestens 15 Minuten unter Lastwechseln. Die Obergrenze des Entwurfs ist der Takt der besten WGP-Maske. Niedrigere Punkte unter dem Starttakt bleiben erhalten. Die Testdatei liegt unter `/var/lib/bc250-cu-autotest/state.draft.toml`. Nach normalem Abschluss sind Ausgangsmaske und TT wiederhergestellt. Die Original-TOML bleibt während des Tests unangetastet.
5. Prüfe `./start.sh report`. Nur `./start.sh accept-curve` mit Bestätigung ersetzt die TOML und startet TT neu. Die Tabelle der Stützpunkte wird neu geschrieben, Kommentare darin können entfallen. Die WGP-Maske wird separat bestätigt. Nach einem Kombitest setzen `apply` und `persist` die geprüfte Kurve voraus. Für den Rückweg gegebenenfalls zuerst `remove`, dann `stock` und `./start.sh undo-curve` verwenden. Der Rückweg prüft die Sicherung und verweigert das Überschreiben nachträglicher manueller Änderungen.

Nach hartem Prozessabbruch den Rechner bei unklarer Taktlage neu starten oder mit `./start.sh recover` TT zurücksetzen. Unterbrochene Suchpunkte werden beim Fortsetzen übersprungen. Für einen abgebrochenen Referenz- oder Abschlussversuch der Spannungssuche kann ein neuer Lauf erforderlich sein. Alte Beta-0.1-Berichte bleiben lesbar und müssen für die Übernahme neu geprüft werden.

## Ergebnisse und Wiederaufnahme

`state.json` und `state.txt` liegen neben der TOML-Sicherung. Ein Folgelauf archiviert den vorherigen JSON-Stand. Ein Einzeltest ersetzt die aktive Auswertung und erlaubt keine Übernahme. Die Simulation verwendet getrennt `.simulation.json` im Klon. D bezeichnet die Werks-WGPs. Die vier Masken stehen für SE0.SH0 bis SE1.SH1, Bit 0 bis 4 entspricht WGP 0 bis 4.

1. Die 24-CU-Referenz muss fehlerfrei laufen. Der OpenGL-Test vergleicht Stichproben mit Python. Vulkan prüft Rechenwerte gegen die CPU und wiederholte Grafikbilder auf Abweichungen.
2. Jedes zusätzliche WGP muss einzeln mehr Durchsatz zeigen. Gefordert sind über 2 % pro zusätzlichem WGP und mehr als die dreifache Summe der medianen absoluten Abweichungen. Bei der Endauswahl wird jedes WGP auch einzeln aus der Gruppe entfernt und der Durchsatz verglichen. Das ist ein indirekter Nachweis. Treiber, thermische Regelung und Hintergrundlast beeinflussen die Messung.
3. PASS gilt nur für die geprüfte Last. FAIL bedeutet zweimalige Verifikationsfehler. SUSPECT umfasst unklaren Durchsatz oder einen unterbrochenen Versuch. TIMEOUT, CRASH und THERMAL stoppen den Lauf. UNTESTED bedeutet ungeprüft. Kein Status beweist einen physischen Defekt. Leistung und Spannung können als null fehlen.
4. Bei regulärem Abbruch stellt der Manager die gesicherten Register wieder her. Nach einem Stillstand neu starten, `report` lesen und `resume` nutzen. Nach einem Prozessabbruch mit verbliebenem TT-Profil zuerst `recover` und bei unklarem Registerzustand neu starten. Bei abweichendem Systemstand neuen Test beginnen. Es gibt keinen automatischen Teststart. Der Zustand wird vor dem Maskenwechsel und vor dem Rückweg atomar gespeichert.

## Übernahme, Rückweg und Entfernung

`apply` aktiviert das beste Ergebnis live. `persist` speichert es separat für den nächsten Start. Beide verlangen einen abgeschlossenen Volltest beim maximalen TT-Stützpunkt und eine erneute Bestätigung. Sie ändern den Governor nicht dauerhaft. Der eigene Dienst prüft Kernel und TOML und setzt vor dem Schreiben eine Startsperre. Sie fällt nach 120 Sekunden erfolgreicher Laufzeit weg. Spätere Abstürze erfasst diese Sperre nicht. Bei Startproblemen im Bootmenü einmalig `systemd.mask=bc250-cu-autotest.service` an die Kernelzeile anhängen. Dann `./start.sh remove` und `./start.sh stock` ausführen. Der englische Originaleditor unter `editor` erlaubt manuelle Änderungen außerhalb der Testlogik.

Vor der Deinstallation den eigenen Dienst entfernen, gegebenenfalls `recover` verwenden, 24 CU herstellen und den Klon entfernen. Ergebnisse und Sicherungen bleiben unter `/var/lib/bc250-cu-autotest`. Entferne sie erst nach eigener Archivierung. Nur für diesen Test hinzugefügte Pakete gegebenenfalls mit `rpm-ostree uninstall` entfernen und neu starten.

## Prüfstand · 01.01.2027

Beta 0.21 ergänzt den Sensorabgleich und macht den Lüfterdienst optional. Lokal prüfbar mit `python3 -B -m unittest -v` und `bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh`. Der zweite Test prüft die Originaldatei gegen ihren Hash und simuliert PCI, Treibermaske und UMR. Linux-Dienste, GPU-Last, Stromausfall und Startdienst sind auf dem Ziel noch zu prüfen. Quellen und Lizenz stehen im [Projekteinstieg](#deutsch).
