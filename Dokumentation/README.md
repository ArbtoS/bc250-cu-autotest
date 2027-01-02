[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Projekt](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# Betrieb und Auswertung

<a name="technische-bedienungsanleitung"></a>

## Anleitung

[Alle 31 Funktionen](#alle-31-funktionen) · [Direktbefehle und Sprache](#direktbefehle-und-sprache)

### Projekt herunterladen und starten

Öffne im Desktop-Modus ein Terminal. Du brauchst Git, Bash und Python ab 3.11. Eine GitHub-Anmeldung ist nicht erforderlich.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Öffne im Projektordner mit `./start.sh` das Menü. Gib die Nummer der gewünschten Funktion ein und drücke die Eingabetaste. Danach kehrst du automatisch ins Menü zurück. Mit **0** beendest du das Programm.

Wenn du dir den Ablauf erst einmal ansehen möchtest, wähle **21**. An der Anzeige `*** SIMULATION ***` erkennst du, dass das Programm mit Beispieldaten arbeitet.

**Bevor du einen Belastungstest startest**, speichere deine Arbeit und lass die unabhängige Lüftersteuerung laufen. Bei **6**, **8** und **24** hält das Programm den TT-Governor zeitweise an. In dieser Zeit kann er den Takt nicht drosseln. Wenn der Rechner einfriert, kann auch die Temperaturüberwachung ausfallen.

**Wenn du die CPU-Spannung bereits gesenkt hast, bestätige auf keinen Fall `STOCK`.** Brich ab, wenn du nicht weißt, welches Profil aktiv ist.

### Voraussetzungen und fehlende Pakete

Prüfe direkt am BC-250, ob die Kühlung funktioniert. Schließe alle Programme, die die GPU nutzen. Für den Test brauchst du diese Komponenten.

- Python ab 3.11, Bash und systemd
- genau einen AMDGPU-Renderknoten für das PCI-Gerät 1002:13fe auf Bus 01
- UMR, libdrm, Mesa mit RadeonSI, EGL und Vulkan
- einen laufenden TT-Dienst

Beim ersten Systemcheck lädt das Programm drei Skripte herunter, prüft ihre SHA-256-Prüfsummen und liest die Register aus. Es sichert die TOML-Datei unter `/var/lib/bc250-cu-autotest`. Kernel, BIOS, Secure Boot, TPM und IOMMU bleiben unverändert.

Falls dir unter Bazzite Werkzeuge fehlen, prüfe mit dem ersten Befehl den Systemstand. Der zweite Befehl schlägt die Installation der aufgeführten Pakete vor. Prüfe, welche davon du brauchst und welche Änderungen Bazzite vornehmen will, bevor du zustimmst.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Starte erst neu, wenn Bazzite die Installation erfolgreich vorbereitet hat. Wiederhole danach den Systemcheck. Ob alle Pakete für deine Bazzite-Version verfügbar sind, ist noch offen.

**Brich ab**, wenn Pakete fehlen, UMR keinen Zugriff hat, ein anderer Governor läuft oder die Sensorwerte nicht stimmen. Lass alle Schutzfunktionen eingeschaltet. Der Test setzt Secure Boot und eine Identity-Gruppe voraus. Erkennt das Programm ein Startprofil des Originalmanagers oder des Autotests, blockiert es den Test. Prüfe andere Startskripte separat.

Wenn `sudo` nach deinem Passwort fragt, bleibt die Eingabe im Terminal unsichtbar. Prüfe anschließend den maximalen TT-Takt, die Spannung und die Liste der zusätzlichen WGPs. Ob das Programm auch in die Register schreiben kann, zeigt sich erst beim Test.

Bei der [Testplanung](../core.py) zählt zuerst, wie viele CUs den Test bestehen. Bei gleicher Anzahl entscheidet der höhere Takt. Die [Linux-Anbindung](../linux.py) nutzt dafür vorübergehend ein eigenes TT-Profil. Der [Lasttest](../load.py) misst, wie viel mehr Arbeit die GPU mit einem zusätzlichen WGP schafft. Die physische WGP-Kennung kann er nicht auslesen. Auch nach einem bestandenen Test kann ein Spiel abstürzen.

### Dein erster Test

1. Wähle **2** und prüfe die Temperaturen von CPU (`Tctl`) und GPU (`edge`). Starte keinen Test, wenn ein Wert fehlt oder unplausibel ist. Mit Stufe 1 stoppen Einzeltests spätestens bei 75 °C für die CPU oder 70 °C für die GPU.
2. Wähle **1** für den Systemcheck. Behebe gemeldete Fehler, bevor du weitermachst. Hast du die CPU-Spannung schon gesenkt, müssen „CPU-Profil erkannt“ und `Backup SHA256 OK` erscheinen.
3. Wähle **3** für den Referenztest. Sobald du mit `JA` (auf Englisch `YES`) bestätigst, beginnt der Belastungstest. Öffne anschließend **14**. Mach erst weiter, wenn dort `PASS` steht. Kläre bei jedem anderen Ergebnis zuerst die Ursache.
4. Prüfe unter **29**, ob Stufe 1 gewählt ist. Mit **24** testest du nacheinander eine niedrigere CPU-Spannung, zusätzliche GPU-Recheneinheiten (CUs) und den GPU-Takt. Zum Schluss laufen CPU und GPU unter gemeinsamer Last. Für den reinen GPU-Test wählst du **8**. Wenn du die CPU übertakten möchtest, wähle dafür separat **23**.
5. Schau dir die Ergebnisse unter **14** an. Hat das gemeinsame Profil den Test bestanden, kannst du es mit **25** unter Überwachung nutzen, bis du `Strg+C` drückst. Direkt nach **24** kannst du auch **27** für den nächsten Systemstart wählen. Lies die Warnung und bestätige bewusst. Mit Enter kehrst du ohne Übernahme zurück.

### Gesamtprofil nach dem Einschalten verwenden

**Beta 0.62 ist noch nicht am BC-250 erprobt.** Der Startdienst erzeugt CPU- und GPU-Last ohne Rückfrage. Lass die unabhängige Kühlung laufen. Bei einem Stillstand kann auch die Überwachung ausfallen. Halte den unten beschriebenen Weg über das Bootmenü bereit.

1. Starte **24** mit dieser Version. Prüfe danach unter **14**, ob der gemeinsame Test bestanden ist. Ein reiner GPU-Test, ein alter Bericht oder eine Simulation reicht für den Autostart nicht aus.
2. Mit **25** kannst du das Profil vorab ausprobieren. Beende die Sitzung mit `Strg+C`. Starte vor dem Speichern keinen anderen Test, der den Bericht ersetzt.
3. Wähle **27**. Prüfe das angezeigte Ergebnis. Bestätige `STOCK` nur bei einer tatsächlich unveränderten CPU. Mit `JA` richtest du den Dienst für den nächsten Systemstart ein. Er nutzt die geprüfte CPU-Kurve samt Taktgrenze, die WGP-Maske und die GPU-Kurve. Deine ursprüngliche TT-Datei bleibt erhalten.
4. Bei jedem Start prüft der Dienst den gespeicherten Stand und die Hardware. Er wiederholt die CPU-Prüfungen aus **25** und nach dem Neustart mindestens eine Minute GPU-Last. Das kann mehrere Minuten dauern. Unter **14** siehst du den letzten Status. `ENABLED` bedeutet eingerichtet, `CHECKING` bedeutet Prüfung läuft und `ACTIVE` bedeutet, dass die Überwachung angelaufen ist. Prüfe bei Zweifeln auch den tatsächlichen Dienststatus.

```bash
systemctl status bc250-cu-autotest-suite.service
journalctl -b -u bc250-cu-autotest-suite.service
```

**Autostart entfernen.** Wähle **28** und bestätige mit `JA`. Der Dienst beendet die laufende Sitzung und versucht, die Einstellungen vom Start der Sitzung wiederherzustellen. Damit entfernst du auch die Startautomatik. Verwende **28** vor weiteren Tests, einem Update oder der Deinstallation. Die Menüpunkte **10**, **15** und **17** gelten weiterhin für separat geprüfte GPU-Profile.

**Falls der Rechner beim Start hängen bleibt**, ergänze die Kernelzeile im Bootmenü einmalig um `systemd.mask=bc250-cu-autotest-suite.service`. Starte neu und entferne den Autostart mit **28**. Sieh unter **9** und **14** nach. Eine verbliebene Sperre verhindert den nächsten automatischen Versuch. Kläre zuerst die Ursache. Nutze bei einem verbliebenen TT-Profil **19** und quittiere die Sperre erst danach mit **26**. Nach einem harten Absturz lässt sich die Rückstellung nicht bestätigen. Wenn du das Herunterfahren abgebrochen hast und `TT_STOP_PENDING` siehst, kann TT noch die Testkurve verwenden. Starte keine Last. Entferne den Dienst mit **28**, stelle TT mit **19** zurück und prüfe den Systemzustand, bevor du weitermachst.

## Nach einer Unterbrechung

Um den Test abzubrechen, drücke `Strg+C`. Warte, bis das Programm die vorherigen Einstellungen wiederhergestellt hat. Wenn der Rechner einfriert oder du die Wiederherstellung nicht überprüfen kannst, starte ihn neu. Öffne danach mit `./start.sh` wieder das Menü.

Unter **9** siehst du, wo der Test abgebrochen ist. Unter **14** findest du die Ergebnisse. Wenn das Programm weitere Tests gesperrt hat, kläre zuerst die Ursache.

Mit **19** entfernst du ein verbliebenes temporäres TT-Profil. Wenn du zur vorherigen TT-Kurve zurückkehren möchtest, entferne zuerst mit **18** die Startautomatik des Autotests, stelle mit **16** die 24 CU wieder her und wähle dann **11**.

Erst wenn die Ursache geklärt ist, bestätige **26**. Das Programm archiviert die bisherigen Freigaben und hebt die Sperre auf. Teste danach erneut. Einen unterbrochenen GPU-Test kannst du mit **12** fortsetzen, sofern er dafür geeignet ist und keine Sperre besteht.

### Wiederherstellung und unterbrochene Prüfschritte

1. Wenn der Rechner eingefroren ist, starte ihn neu. Unter **9** findest du die letzte Testphase, zusätzliche WGPs, die Maske, die Sollwerte und die letzte Messung mit Uhrzeit in UTC. Unter Last speichert das Programm etwa alle fünf Sekunden einen Messwert. Ein `?` steht für einen unbekannten Wert. Ein offener Versuch allein belegt weder einen Absturz noch einen Defekt.
2. Prüfe die Ergebnisse unter **14** und die Temperaturen unter **2**. Wenn du nach einem Prozessabbruch nicht sicher bist, welcher Takt aktiv ist, starte neu oder setze TT mit **19** zurück.
3. Wenn du die Ursache kennst und für den GPU-Test keine Sperre besteht, wähle **12**, sofern der Test fortsetzbar ist. Nach deiner Bestätigung beginnt die unterbrochene Phase bei der Spannungsreferenz, der Reserveprüfung oder dem TT-Abschlusstest von vorn. Abgeschlossene Prüfungen bleiben gespeichert. Bei der Spannungssuche überspringt das Programm den unterbrochenen Messpunkt. Einzeln getestete WGPs, deren Test abgebrochen ist, schließt es vorsichtshalber aus. Scheitert eine Pflichtprüfung, kannst du das Ergebnis nicht übernehmen. Beim Hochfahren startet kein Test automatisch.

<a name="alle-21-funktionen"></a>

<a name="alle-26-funktionen"></a>

<a name="alle-28-funktionen"></a>

## Alle 31 Funktionen

Die Nummer links wählst du im Menü. Alternativ kannst du den Befehl aus der dritten Spalte im Projektordner ausführen. Er beendet das Programm nach einer Aktion. Lies vorher, welche Voraussetzungen gelten. **Wenn du die CPU-Spannung bereits gesenkt hast, bestätige niemals `STOCK`.**

| Nr. | Menü | Direktbefehl | Bedienung und Wirkung |
| --- | --- | --- | --- |
| 1 | System prüfen | `./start.sh check` | Beim Systemcheck liest das Programm die aktuellen Einstellungen aus und sichert unterstützte Profile. Es ändert keinen Takt und startet keinen Belastungstest. |
| 2 | Temperaturkanäle anzeigen | `./start.sh sensors` | Hier siehst du die Sensorpfade, Temperaturen und Grenzwerte. Du brauchst keine Root-Rechte. Die Hardware bleibt ohne Testlast. |
| 3 | 24-CU-Referenz bei 1500 MHz | `./start.sh reference` | Der Test läuft mindestens 60 Sekunden mit den 24 ab Werk aktiven CUs. |
| 4 | Schnelltest | `./start.sh quick` | Das Programm testet bei 1500 MHz erst einzelne WGPs und dann mehrere zusammen. Zum Schluss laufen sie 30 Sekunden unter Last. |
| 5 | Automatischer Volltest | `./start.sh full` | Für jede Taktstufe verwendet der Test die TT-Standardwerte und prüft die WGPs mindestens 15 Minuten unter Dauerlast. |
| 6 | Nur Undervolting mit geprüfter Maske | `./start.sh undervolt` | Du brauchst eine geprüfte Maske aus **5** oder **8**. Gib im Menü die Dauer in Minuten ein. Sieh dir den Entwurf unter **14** an, bevor du ihn übernimmst. |
| 7 | Langzeittest | `./start.sh long` | Wähle im Menü `1` für 24 CU oder `2` für die geprüfte Maske. Gib danach die Dauer in Minuten ein. |
| 8 | GPU-Gesamtlauf mit Undervolting | `./start.sh all` | Der Test beginnt mit der Referenz und prüft einzelne WGPs, Kombinationen und Spannungen. Für den abschließenden TT-Test gibst du im Menü die Dauer in Minuten ein. |
| 9 | Letzten Abbruch anzeigen | `./start.sh last` | Hier siehst du den letzten Versuch und die Messwerte. Kläre vor dem Fortsetzen, warum der Test abgebrochen ist. |
| 10 | Geprüften TT-Entwurf übernehmen | `./start.sh accept-curve` | Du installierst die geprüfte GPU-Kurve mit einem eigenen Überwachungsdienst. Mit **11** stellst du die vorherige Kurve wieder her. |
| 11 | Vorherige TT-Kurve wiederherstellen | `./start.sh undo-curve` | Entferne zuerst mit **18** die Startautomatik und stelle mit **16** die 24 CU wieder her. Dann kannst du die gesicherte TT-Kurve zurückholen. |
| 12 | Test fortsetzen | `./start.sh resume` | Wenn du bestätigst, setzt das Programm den gespeicherten Testplan fort. Gib keine neuen Takte oder Zeiten an. |
| 13 | Ein WGP erneut testen | `./start.sh single` | Gib die Kennung aus **1** im Format `SE.SH.WGP` ein, etwa `0.1.4`. Der Test vergleicht dieses WGP mit der Referenz. |
| 14 | Ergebnisse anzeigen | `./start.sh report` | Hier findest du den aktuellen Hardwarebericht. Wenn ein Test abgebrochen ist, sieh auch unter **9** nach. |
| 15 | Bestes Ergebnis live anwenden | `./start.sh apply` | Die geprüfte GPU-Maske bleibt für diese Sitzung aktiv und wird überwacht. Mit **16** kehrst du zu 24 CU zurück. |
| 16 | 24 CU wiederherstellen | `./start.sh stock` | Damit wechselst du sofort zu 24 CU. Eine eingerichtete Startautomatik bleibt aktiv. |
| 17 | Bestes Ergebnis für den Start speichern | `./start.sh persist` | Nach **8** musst du zuerst mit **10** die Kurve übernehmen. Dann kannst du die Maske für den nächsten Start speichern. Mit **18** entfernst du die Startautomatik. |
| 18 | Eigene Startautomatik entfernen | `./start.sh remove` | Du entfernst den Startdienst des Autotests. Für die laufende Sitzung wählst du zusätzlich **16**. |
| 19 | Temporäres TT-Profil entfernen | `./start.sh recover` | Entferne ein temporäres TT-Profil, das nach einem Abbruch übrig geblieben ist. Starte neu, wenn der Zustand der Register unklar ist. |
| 20 | Originalen WGP-Editor öffnen | `./start.sh editor` | Hier änderst du die Maske von Hand, außerhalb des Autotests. Mit den Pfeiltasten oder `hjkl` bewegst du dich, mit der Leertaste schaltest du ein WGP um. Prüfe die Auswahl mit Enter oder `a`. Mit `y` bestätigst du, mit `q` beendest du den Editor. |
| 21 | Simulation ohne Hardware | `./start.sh demo` | Probiere den Schnelltest mit Beispieldaten aus. Das Ergebnis sagt nichts über deine Hardware aus. |
| 22 | CPU-Undervolting testen | `./start.sh cpu-uv` | Die Suche nach einer niedrigeren CPU-Spannung beginnt bei höchstens 3500 MHz. Wird die CPU zu warm, sinkt der Takt schrittweise bis auf 3200 MHz. |
| 23 | CPU-Takt mit Undervolting testen | `./start.sh cpu-oc` | Einen höheren CPU-Takt kannst du erst testen, wenn die CPU mit abgesenkter Spannung den Test bestanden hat. |
| 24 | Gesamtlauf mit CPU-UV, CU, GPU-Takt und Mischlast | `./start.sh suite` | Zuerst testet das Programm die CPU, dann die GPU und zum Schluss beide zusammen. Der CPU-Takt wird dabei nicht über den Ausgangstakt angehoben. |
| 25 | Geprüftes Profil bis Strg+C verwenden | `./start.sh cpu-live` | Du nutzt vorübergehend das letzte passende Profil. Mit Strg+C stellst du die vorherigen Werte wieder her. |
| 26 | Absturzsperre prüfen und quittieren | `./start.sh unlock` | Kläre zuerst, warum der Test gesperrt ist. Bestätige erst danach und starte einen neuen Test. |
| 27 | Gesamtprofil beim Systemstart anwenden | `./start.sh suite-install` | Nur nach bestandenem Test **24**. Prüfe vor dem Bestätigen den Abschnitt zum [Autostart](#gesamtprofil-nach-dem-einschalten-verwenden). |
| 28 | Gesamtprofil stoppen und Autostart entfernen | `./start.sh suite-remove` | Beendet den Dienst und entfernt den Autostart. Prüfe nach einem Fehler **9** und **14**. |
| 29 | Testprofil wählen oder Obergrenzen einstellen | `./start.sh limits` | Lege fest, wie weit der nächste Test gehen darf. |
| 30 | Obergrenzen auf Standard zurücksetzen | `./start.sh limits-reset` | Zeigt dir die sieben Standardwerte und speichert sie nach deiner Bestätigung. |
| 31 | Tuning zurücknehmen und Autostart entfernen | `./start.sh reset-all` | Beendet die eigenen Profildienste, stellt 24 CU wieder her und nimmt die TT-Änderungen des Autotests zurück. |

### Obergrenzen für den Gesamtlauf

Wähle unter **29** eine Stufe und bestätige mit `JA`. Mit **4** änderst du einzelne Werte, mit **0** kehrst du ohne Änderungen zurück. Die Stufen legen fest, wie weit **24** suchen darf. Erst der Test zeigt, welche Einstellungen dein Board schafft.

| Auswahl unter 29 | GPU-Takt | Aktive CUs | CPU-Absenkung | GPU-Absenkung |
|---|---:|---:|---:|---:|
| 1 · Erster Praxistest (Standard) | 1600 MHz | 28 | −10 Scale | 0 mV |
| 2 | 1700 MHz | 32 | −15 Scale | 15 mV |
| 3 | 1850 MHz | 36 | −20 Scale | 20 mV |

Für alle drei Stufen gelten höchstens **3500 MHz CPU-Takt**, **85 °C CPU** und **80 °C GPU**. Bei Stufe 1 bleibt die GPU-Spannung auf den Testwerten der TT-Referenz. Mit 28 CU können zwei zusätzliche WGPs gleichzeitig aktiv sein. Die Suche prüft die verfügbaren WGPs auch einzeln.

**Nach einem Update** bleiben gespeicherte Grenzen erhalten. Wenn du bereits Werte gespeichert hast, wähle für den ersten Lauf **30** oder unter **29** die **1**. Ohne gespeicherte Werte startet das Programm mit Stufe 1. Für eigene Grenzen stehen dir folgende Werte zur Verfügung.

| Einstellung | Standard | Einstellbereich |
|---|---:|---|
| CPU-Temperatur (Tctl) | 85 °C | 16 bis 90 °C |
| GPU-Temperatur (Edge) | 80 °C | 16 bis 85 °C |
| CPU-Takt | 3500 MHz | 3200 bis 3500 MHz in 100er-Schritten, darüber in 25er-Schritten bis 3600 MHz |
| GPU-Takt | 1600 MHz | 1500 bis 2000 MHz in 50er-Schritten |
| Aktive CUs | 28 | 24 bis 40 in Zweierschritten |
| CPU-Absenkung | −10 Scale | −50 bis −3, mit Minuszeichen eingeben |
| GPU-Absenkung | 0 mV | 0 bis 40 mV in 5er-Schritten, 0 lässt die Spannung unverändert gegenüber der Testreferenz |

**Nur 23** darf die CPU über 3500 MHz takten. **24** beginnt bei höchstens 3500 MHz. Für niedrigere Werte muss Linux den gewählten Takt auf allen CPU-Kernen begrenzen können. Andernfalls bricht der Test ab. Die Temperaturreserve bleibt erhalten. Bei 85 °C CPU und 80 °C GPU endet die Einzellast spätestens bei 75 °C bzw. 70 °C. Auch die Direktbefehle können die gespeicherten Grenzen nicht erhöhen.

Die Werte bleiben in `/etc/bc250-cu-autotest-limits.json` gespeichert. Sie gelten für die Tests und die daraus ermittelten Profile. Nach einer Änderung musst du das Gesamtprofil mit **24** neu prüfen, bevor du es mit **25** oder **27** nutzt. Beende vorher eine laufende Sitzung mit Strg+C oder entferne den Autostart mit **28**.

**30** stellt die Werte aus der Tabelle wieder her. **31** lässt diese Grenzen stehen und nimmt das Tuning zurück. Eine von Hand geänderte TT-Datei wird dabei nicht überschrieben. Nach einem Absturz kann das Programm die Rückstellung der CPU nicht bestätigen. Prüfe **9** und **14**. Die Absturzsperre bleibt bestehen.

Ein WGP besteht aus zwei Recheneinheiten (Compute Units, kurz CU). Die Maske legt fest, welche WGPs aktiv sind. TT steht hier für den Cyan Skillfish TT-Governor.

### Wie prüft der Autotest die zusätzlichen CUs?

Die 24 ab Werk aktiven CUs bleiben während der Suche eingeschaltet. Das Programm prüft bei 1500 MHz zunächst jedes der bis zu acht zusätzlichen WGPs einzeln. Ein WGP umfasst zwei CUs. Der [BC-250 Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager#understanding-the-wgp-table) schaltet sie gemeinsam.

Ein Beispiel zeigt, warum sich die Gegenprobe lohnt. Wenn nur eine der beiden Shader Engines ein zusätzliches WGP bekommt, kann die andere den Durchsatz begrenzen. Dann sind 26 aktive CUs womöglich kaum schneller als 24. Mit einem zusätzlichen WGP auf jeder Seite können 28 CU trotzdem mehr leisten. Das ist eine mögliche Erklärung aus [Messungen an anderen BC-250](https://github.com/studebaker8/project-ariel/blob/main/arieltune/docs/bc250-cu-map.md). Wie dein Board reagiert, zeigt erst der Test.

**CHECK** bedeutet, dass die Rechnung stimmte, der Durchsatz allein aber keine klare Aussage erlaubt. Das Programm probiert möglichst ausgewogene Gruppen aus. Für eine Freigabe müssen die Gruppe, der Langtest und die Gegenproben bestehen. Bei einer Gegenprobe nimmt das Programm jeweils ein WGP heraus und vergleicht den Durchsatz. Ein Rechenfehler bleibt ein Fehler.

**Optionaler Blick auf die Ausführung.** Wenn HIP und HIPRTC für gfx1013 verfügbar sind, liest ein zusätzlicher Test für jede Rechnung die Hardwarekennung vor und nach der Ausführung und vergleicht alle 131.072 Ergebnisse mit der CPU. Im Bericht steht für jede geprüfte Maske, wie viele SIMD-Kennungen beobachtet wurden. Die Rohwerte findest du in `state.json` unter `waves`. Die vier Zahlen stehen für Shader Engine, Shader Array, WGP und SIMD. Wechselt die Kennung während der Rechnung, zählt sie nicht für die Abdeckung.

Bei `SIMD N/A` fehlen die Bibliotheken. Dann laufen die bisherigen OpenGL- und Vulkan-Prüfungen mit den neuen Gruppenvergleichen weiter. Bei unvollständiger Abdeckung oder einem Fehler der vorhandenen Laufzeit bricht die Messung ab. Der Test kann weder eine einzelne CU erzwingen noch aus einer SIMD-Nummer zuverlässig einen physischen CU-Defekt ableiten. Die [Registerfelder von GFX10.1](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/amd/include/asic_reg/gc/gc_10_1_0_sh_mask.h) und die [HIP-Laufzeitkompilierung](https://rocm.docs.amd.com/projects/HIP/en/develop/how-to/hip_rtc.html) bilden die Grundlage. Dieser Teil ist am Gerät noch ungeprüft.

### CPU-Spannung, Temperatur und gemeinsamer Belastungstest

Für **22 bis 25** brauchst du `/usr/bin/stress-ng` mit der Option `--verify`. Falls das Programm fehlt, prüfe unter Bazzite mit `rpm-ostree install stress-ng`, welche Änderungen anstehen, bevor du zustimmst. Wiederhole nach dem Neustart den Systemcheck mit **1**.

Beim ersten Zugriff auf die CPU lädt der Autotest zehn Python-Module von [bc250-collective](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) und prüft ihre SHA-256-Prüfsummen. Wenn PCI-Zugriffe blockiert sind, ein anderes Programm die SMU steuert oder Sensoren fehlen, kläre die Ursache vor dem Test. Lass die Schutzfunktionen eingeschaltet.

#### Mit welchen Einstellungen startet der Test?

Der Autotest schaltet unterstützte zusätzliche CUs vorübergehend ab. Die erste Last läuft mit 24 CU und höchstens 1500 MHz GPU-Takt. Als Grundlage dienen die [TT-Standardstützpunkte](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/default-config.toml) von 1000 bis 2000 MHz. Bei 1500 MHz übernimmt das Programm die 800 mV des nächsthöheren Stützpunkts. Es sichert deine TOML-Datei, verwendet für die Referenz aber keine eigenen Takt- oder Spannungswerte. BIOS, CPU-Kernzahl und Lüftersteuerung bleiben unverändert.

#### Prüfe dein CPU-Profil vor dem Start

Unter **1** siehst du, ob das Programm dein 3500-MHz-Profil erkennt. Dazu muss systemd beim aktuellen Systemstart `bc250-apply` oder `bc250_apply.py` erfolgreich ausgeführt haben. Prüfe den angezeigten Dienst, die Datei und den Wert für Scale. Wenn alles stimmt, genügt zum Start `JA`.

**Bestätige `STOCK` nur, wenn die CPU tatsächlich unverändert ist und kein Profil erkannt wurde.** Brich bei eigenen Skripten, mehreren möglichen Profilen oder manuellen Änderungen ab. Aus der momentanen Spannung kannst du den eingestellten Kurvenwert nicht ableiten.

Vor der ersten Änderung prüft das Programm die Sicherungen unter `/var/lib/bc250-cu-autotest/Sicherungen/`. Dort speichert es die TT-Datei, die erkannte CPU-Konfiguration, die Linux-Taktgrenzen, die Namen der Governor und die GPU-Register. Unveränderte Sicherungen verwendet es erneut.

Am Ende des Tests oder bei `Strg+C` stellt das Programm die Werte zurück, die es geändert hat. Es vergleicht Dateien, CPUFreq-Einstellungen und Register. Den Scale-Wert kann es aus der SMU nicht direkt zurücklesen. Wenn der Rechner einfriert, starte ihn neu und prüfe **9**. Beim Hochfahren spielt das Programm keine gesicherten Tuningwerte ungeprüft ein.

#### So sucht das Programm die passende CPU-Spannung

Die Suche beginnt bei höchstens 3500 MHz und Scale 0. Bis zum [1000-mV-Beispiel des Entwicklers](https://github.com/bc250-collective/bc250_smu_oc#undervolting) sinkt Scale pro Schritt um zwei, danach um eins bis zur Grenze aus **29** (Standard −10, manuell bis −50). Der niedrigste Zielwert ist [950 mV](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/bc250_limits.py). Ob deine CPU damit stabil läuft, hängt vom einzelnen Chip ab.

Jede Stufe dauert 30 Sekunden. Die ersten zwei Sekunden zählen nicht. Sobald der höchste gemeldete Spannungswert (VID) der restlichen Zeit bei höchstens 950 mV liegt, endet die Suche. Liegt schon die Referenz so niedrig oder verbessert sich der bisherige Bestwert drei Stufen lang nicht, gibt das Programm kein Profil frei.

- **minimum** ist die letzte Stufe, die den kurzen Test bestanden hat.
- **daily** ist der Wert für den Alltag. Er enthält zwei Scale-Einheiten Reserve und muss mindestens 15 Minuten durchhalten. Er darf über dem Suchziel liegen. Beim reinen Undervolting muss er unter dem Referenzwert bleiben.

Bei einem Rechenfehler geht das Programm von der letzten bestandenen Stufe zwei Scale-Einheiten zurück in Richtung Standardwert. Scheitert erst die Prüfung mit Reserve oder der Langtest, geht es von dieser Einstellung aus zwei Einheiten zurück. Es prüft, ob die VID unter Last steigt, und startet den 15-Minuten-Test erneut. Ein weiterer Fehler, zu wenig Reserve oder ein Problem mit den Sensoren oder dem Kernel beendet den Lauf. Ohne erreichtes Suchziel entfällt der Übertaktungstest.

**Die Software kann die Spannung nicht elektrisch begrenzen.** Sie überwacht die VID und den Takt der aktiven Kerne. Sobald die gemeldete VID 1250 mV erreicht oder überschreitet, stoppt der Test. Friert der Rechner ein, kann sie die Spannung nicht mehr ändern.

#### Wenn die CPU zu warm wird

Das Programm überwacht beide Sensoren. Bei reiner CPU-Last stoppt es bereits bei 73 °C CPU-Temperatur oder früher, wenn die Temperatur zu schnell steigt. Nach dem Abkühlen versucht es nacheinander 3400, 3300 und 3200 MHz, sofern [CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html) diese Stufen unterstützt. Die Suche beginnt jedes Mal bei Scale 0. Anschließend stellt das Programm die bisherigen Linux-Taktgrenzen wieder her.

Unter 3200 MHz testet es nicht. Im Leerlauf darf der Takt niedriger liegen. Fehlt eine benötigte Taktstufe, passen die Messwerte nicht oder wird eine Grenze überschritten, endet der Test.

#### Was bei Menüpunkt 24 passiert

Die geprüfte CPU-Spannung bleibt eingestellt. Bei 1500 MHz testet das Programm zuerst 24 CU. Danach prüft es jedes weitere WGP einzeln und zusammen mit den bisher erfolgreichen WGPs. Nur diese kommen bei höheren Takten infrage. Scheitert die Referenz beim höheren Takt, kehrt das Programm zur letzten bestandenen Stufe zurück. Drei Rechenfehler in Folge beenden den Lauf.

Wenn möglich, prüft das Programm die beste Maske noch einmal 50 MHz unter ihrem höchsten bestandenen Takt. Ab Stufe 2 prüft es auch niedrigere GPU-Spannungen. Zum Schluss belastet es CPU und GPU mindestens 15 Minuten zusammen. Scheitert dieser Test, kannst du das gemeinsame Profil nicht übernehmen.

#### Bei welchen Temperaturen stoppt der Test?

Die folgenden Werte gelten für die Standardeinstellungen. Wenn du die Grenzen änderst, verschieben sich die Schwellen um denselben Betrag. Steigt die Temperatur schnell, kann der Test früher enden.

- Bei Einzeltests reicht es, wenn die CPU 75 °C oder die GPU 70 °C erreicht.
- Bei gemeinsamer Last und im überwachten Betrieb liegen die Grenzen bei 80 °C für die CPU und 75 °C für die GPU.
- Nach einer Abkühlpause geht es erst weiter, wenn die CPU fünf Sekunden unter 70 °C und die GPU gleichzeitig unter 65 °C bleibt. Nach 180 Sekunden Wartezeit bricht das Programm ab.

#### CPU übertakten mit Menüpunkt 23

Für CPU-Takte über 3500 MHz musst du unter **29** mit **4** die Grenze anheben und **23** wählen. Dafür muss die niedrigere Spannung den Test bestanden haben. Das Programm rechnet bei der niedrigsten bestandenen Kurvenstufe eine Reserve ein. Reicht sie nicht, fällt der Versuch aus. Andernfalls steigt der Takt in Schritten von 25 MHz bis höchstens 3600 MHz. Für den Alltag empfiehlt das Programm eine Stufe unter dem besten Ergebnis, mindestens aber den Ausgangstakt der erfolgreichen Testreihe.

<details>
<summary>Beta 0.62 · Wie der Gesamtlauf das Gaming-Profil auswählt</summary>

Wähle **24** und plane mehrere Stunden ein. Die Restzeit im Menü umfasst nur die bisher geplanten Lastphasen. Abkühlpausen, weitere WGP-Kombinationen, Vulkan-Tests und Wiederholungen können den Lauf verlängern.

1. Vor dem CPU-Langtest wechselt das Programm dreimal zwischen zwei Sekunden Pause und sechs Sekunden Last mit Rechenprüfung. Bleibt der CPU wenig Abstand zur Temperaturgrenze, senkt es die GPU-Abschaltgrenze im separaten GPU-Test um bis zu 3 °C. Es überwacht weiterhin beide Sensoren und lässt die Lüftersteuerung unverändert.
2. Der Test beginnt mit 24 CU. Jedes weitere WGP bringt zwei CU mit. Für die Gruppenversuche kommen nur WGPs ohne Rechenfehler infrage. Auch kleinere Kombinationen bleiben im Vergleich. Jede Maske muss ihren eigenen Langtest bestehen. Durch Gegenproben prüft das Programm, welchen Beitrag jedes WGP leistet.
3. Der OpenGL-Test zeichnet ein Bild mit 1920 × 1080 Pixeln im Hintergrund. Die CPU prüft Stichproben. Bei längeren Tests misst das Programm in bis zu drei Zeitfenstern. Als Vergleich dienen 24 CU bei 1500 MHz mit denselben CPU-Einstellungen. Die Bildrate gilt nur für diesen Shader. In Spielen können Bildrate und Stromverbrauch anders ausfallen.

   Liegen zwei Ergebnisse höchstens 2 % auseinander, gewinnt die Einstellung mit mehr Abstand zur Temperaturgrenze. Bei schwankenden Messwerten oder wenig Temperaturreserve gilt das bis 5 %. Bei Gleichstand entscheidet zuerst der niedrigere Takt, dann die kleinere Maske.
4. Das Programm prüft mit derselben Maske auch die nächstniedrigere Stufe, wenn unter gemeinsamer Last höchstens 8 K bis zur Abschaltgrenze bleiben oder diese Stufe höchstens 5 % langsamer war. Sie braucht einen eigenen bestandenen Langtest und einen geprüften Kurvenpunkt. Der TT-Test mit Lastwechseln und der gemeinsame Lasttest dauern jeweils mindestens 15 Minuten. Jeder Fehler verhindert die Freigabe des gemeinsamen Profils.
5. Die Übersicht zeigt dir die Ausgangswerte, die Empfehlung, den Leistungsunterschied im synthetischen Test, die Temperaturdifferenz der GPU-Tests und die verbleibenden Reserven. Der erste TT-Wert ist die eingestellte Taktobergrenze. Mit **JA** nutzt du das geprüfte Profil bis Strg+C. Mit Enter kehrst du ins Menü zurück. Unter **14** findest du die Details. Mit **25** kannst du das Profil später erneut prüfen und starten.

**Nach einem Abbruch** findest du fehlgeschlagene Stufen in den lokalen Dateien `history-*.json`. Das Programm unterscheidet sie nach BIOS, PCI-Kennung und Werksmaske. Wenn du unter **26** eine offene Teststufe geprüft und bestätigt hast, behandelt es diese Stufe als Verdachtsfall. Es meidet auch riskantere Varianten. Der Eintrag allein beweist keinen Hardwaredefekt. Nach einem Stillstand startet der Test nicht von selbst.

Wenn Profil, System und Programmversion vergleichbar sind, zeigt der nächste Lauf die Unterschiede an. Liegt die Temperatur mindestens 5 °C höher, prüfe auch die Raumtemperatur und die Kühlung.

Bei einem bestätigten GPU-Startprofil dieser Version überwacht das Programm in den ersten 60 Sekunden des Dienstes die Sensoren, den Kernel und gegebenenfalls die CU-Maske. Den letzten Startstatus siehst du unter **14**. Nach einem Neustart prüft **25** das gemeinsame Profil zusätzlich eine Minute unter GPU-Last. Die Startkennung unterscheidet nicht zwischen Warm- und Kaltstart. Nur wenn du **27** eingerichtet hast, lädt der Autotest beim Start auch CPU-Einstellungen. Ältere Dienste bleiben unverändert.

</details>

Unter `/var/lib/bc250-cu-autotest` findest du den Testverlauf in `cpu-last.json` und die CPU-Freigabe in `processor.json`. Mit **25** prüfst du erneut, ob das Profil zum System passt. Nach einem bestandenen Gesamtlauf wird auch der zugehörige GPU-Entwurf aktiv. Mit `Strg+C` stellst du die bisherigen Werte wieder her. Für den automatischen Start des Gesamtprofils gibt es **27**.

Wenn du die GPU unabhängig von der CPU einstellen möchtest, verwende **8**. Ist der Gesamtlauf abgestürzt, kläre die Ursache, bevor du die Sperre aufhebst und von vorn beginnst.

<details>
<summary>Testdauer, Takte und geprüfte Masken</summary>

Als Ausgangspunkt dienen 24 CU, 1500 MHz GPU-Takt und höchstens 3500 MHz CPU-Takt. Das Programm setzt eine erkannte Absenkung der CPU-Spannung vorübergehend zurück. Erst wenn die Referenz bestanden ist, beginnt die Suche.

Für **7** kannst du 1 bis 1440 Minuten einstellen, für den abschließenden TT-Test in **8** und **6** sind es 15 bis 1440 Minuten. Voreingestellt sind 15 Minuten. Der laufende Prüfblock wird noch beendet, deshalb kann der Test länger dauern. Der Gesamtlauf enthält die Einzelprüfungen und spart sich den zusätzlichen Schnelltest. Du entscheidest selbst, ob du das Ergebnis übernimmst.

In `state.verified.json` bleibt das Ergebnis des letzten abgeschlossenen Volltests oder GPU-Gesamtlaufs erhalten. Für **7** mit Auswahl 2 und für **6** muss es zu deinem System und zur aktuellen Programmversion passen. Wenn du eine neue Kurve übernommen hast, starte vor einer weiteren Spannungsabsenkung einen neuen Volltest. **24** speichert seine Freigabe separat. Der GPU-Bericht zeigt jeweils den aktuellen Lauf.

Der Schnelltest läuft bei 1500 MHz und endet mit 30 Sekunden Dauerlast. Beim Volltest dauert die Abschlusslast pro Taktstufe mindestens 15 Minuten. Die Restzeit berücksichtigt weder Vulkan-Tests noch die Zeit zum Kompilieren oder für zusätzliche Kombinationen.

Die erste Stufe muss bei 1500 MHz liegen. Du kannst die Temperaturgrenzen senken. Für die temporäre TT-Kurve übernimmt das Programm die Standardpunkte bis zum Zieltakt. Liegt der Takt zwischen zwei Punkten, gilt wie bei TT die Spannung des nächsthöheren Punkts. Die Temperaturregelung bleibt aktiv.

Eine Ergänzung zur systemd-Konfiguration unter `/run` bindet das Profil nur für TT ein. Bei jedem Wechsel startet der Dienst neu. Der Test stoppt bei unplausiblen Takten, fehlenden Sensorwerten, Erreichen der Temperaturgrenze oder Konflikten mit bekannten Reglern.

</details>

<details>
<summary>Sensoren, Gesamtlauf und Undervolting</summary>

Unter **2** siehst du die Sensorpfade, Messwerte und Grenzen. Dafür brauchst du weder sudo noch UMR. Es läuft kein Belastungstest. Die [BC-250-Sensorübersicht](https://elektricm.github.io/amd-bc250-docs/system/sensors/) und die [k10temp-Dokumentation](https://docs.kernel.org/next/hwmon/k10temp.html) erklären, welcher Wert zu welchem Sensor gehört.

Die Tabelle zeigt die voreingestellten Obergrenzen. Die einzelnen Tests stoppen schon früher.

| Treiber und Label | Bedeutung | Abbruch ab |
| --- | --- | --- |
| k10temp / Tctl | CPU-Regelwert, kann von Tdie abweichen | 85 °C |
| amdgpu / edge | GPU Edge am PCI-Gerät 1002:13fe | 80 °C |

Eine unabhängige Überwachung liest beide Sensoren etwa alle 250 ms aus, auch bei Taktwechseln, in Pausen und beim Zurückstellen. Der Test stoppt, wenn eine Messung fehlschlägt, sich die Zuordnung ändert, eine Grenze erreicht ist oder länger als zwei Sekunden kein Messwert eintrifft. Unter Last siehst du Temperatur, Takt und Spannung im Terminal. Die höchsten Werte findest du im Bericht.

Bei der [Achtkern-Telemetrie](https://github.com/higorprado/bc250-8core-telemetry-report) können einzelne Kernwerte irreführend sein. Für die Abschaltung zählen die beiden oben genannten Kanäle. Das Programm bildet kein Maximum über alle Sensoren. Für VRAM und Hotspot gibt es hier keine eigene Abschaltung.

**Lass die unabhängige Lüftersteuerung laufen.** Wenn der Kernel blockiert oder der Überwachungsprozess endet, kann der Softwareschutz ausfallen.

1. Prüfe mit **2** die Sensoren und mit **1** das System. Für den GPU-Gesamtlauf muss TT aktiv sein. Du brauchst eine passende TOML-Datei mit den TT-Stützpunkten (safe-points) und lesbare VDDGFX-Werte für die GPU-Spannung. Ob der Schreibzugriff funktioniert, zeigt sich erst im Test.
2. **Schließe andere Taktprogramme, bevor du Menüpunkt 8 wählst.** Bei **8** und **6** stoppt TT vorübergehend und kann dann nicht drosseln. Für die WGP-Suche nutzt das Programm die GPU-Schnittstelle pp_od_clk_voltage und für jeden Takt die Standardspannung aus dem [TT-Quellcode](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs).
3. Mit der besten bestandenen Maske prüft das Programm auch die Zwischenpunkte bis zum Zieltakt. Bei 0 mV entfällt die Absenkung. Sonst sinkt die Spannung in Schritten von 5 mV bis zur Grenze aus **29**. Die Suche an diesem Takt endet bei einem Rechenfehler oder sobald der Median der gemessenen Spannung nicht mehr sinkt. Dann prüft das Programm den letzten bestandenen Wert mit 10 mV Reserve erneut. Es geht dabei höchstens bis zur ursprünglichen Spannung. Die zusätzliche Reserve muss messbar sein. Diese Einstellungen sind experimentell.

   Fehlt ein VDDGFX-Wert oder ist er fehlerhaft, stoppt der Lauf. Schon ein einzelner Messwert mehr als 8 mV über dem Sollwert reicht für einen Abbruch. Beim Wechsel gilt kurzzeitig der höhere der beiden Maximalwerte. Unter Ziellast darf die Spannung höchstens 8 mV nach oben oder unten abweichen. Der Median des Takts darf höchstens 3 % unter dem Ziel liegen. Zwischen zwei Messungen liegen etwa 250 ms. Kürzere Spitzen können unentdeckt bleiben.
4. Zum Schluss testet TT den Entwurf mindestens 15 Minuten mit wechselnder Last. Die beste WGP-Maske bestimmt den höchsten Takt. Unterhalb des Starttakts gelten die TT-Standardpunkte. Den Entwurf findest du unter `/var/lib/bc250-cu-autotest/state.draft.toml`. Die ursprüngliche TOML-Datei bleibt unangetastet. Nach einem normalen Testende stellt das Programm die Ausgangsmaske und TT wieder her.
5. Lies den Bericht unter **14**. Beim eigenständigen GPU-Lauf ersetzt das Programm die TOML-Datei erst, wenn du **10** bestätigst. Dabei startet TT neu. Die Tabelle der Stützpunkte wird neu geschrieben und kann ihre Kommentare verlieren. Die WGP-Maske bestätigst du separat. Nach dem kombinierten GPU-Test brauchen **15** und **17** die geprüfte Kurve.

   Wenn du die Änderung zurücknehmen möchtest, wähle bei Bedarf **18**, dann **16** und **11**. Das Programm prüft zuerst die Sicherung. Es überschreibt keine nachträglichen manuellen Änderungen.

</details>

<details>
<summary>Bericht lesen und Ergebnisse bewerten</summary>

Neben der TOML-Sicherung liegen die Berichte `state.json` und `state.txt`. Beim nächsten Lauf archiviert das Programm die vorherige JSON-Datei. **3**, **13**, **4** und **7** ersetzen den aktuellen Bericht. Ihre Ergebnisse kannst du nicht direkt übernehmen. Die Simulation speichert ihre Daten separat in `.simulation.json` im Projektordner.

Im Bericht steht D für ein ab Werk aktives WGP. Die vier Masken gehören zu SE0.SH0 bis SE1.SH1. Die Bits 0 bis 4 stehen jeweils für die WGPs 0 bis 4.

Lesebeispiel für eine Zeile im Bericht

```text
1500 MHz      0     1     2     3     4
SE0.SH1       D     D     D    --  PASS
```

Lies die Zeile `SE0.SH1` von links nach rechts. In Spalte 4 steht PASS. Für **13** gibst du also `0.1.4` ein, wenn du dieses WGP noch einmal testen möchtest. Es hat bei 1500 MHz bestanden. Für andere Takte gilt das Ergebnis nicht. Die beiden Striche in Spalte 3 bedeuten, dass dort kein Einzeltest vorliegt.

**Wie kommt das Ergebnis zustande?**

Zuerst muss die Referenz mit 24 CU fehlerfrei laufen. Der OpenGL-Test vergleicht Stichproben mit Werten, die Python berechnet hat. Vulkan vergleicht Rechenergebnisse mit der CPU und prüft, ob wiederholt gezeichnete Bilder voneinander abweichen.

Die Gruppe muss gegenüber 24 CU pro zusätzlichem WGP mehr als 2 % gewinnen. Bei der Gegenprobe muss die vollständige Gruppe mehr als 2 % schneller sein als die verkleinerte. Der Zuwachs muss außerdem größer sein als das Dreifache der Summe der medianen absoluten Abweichungen. So berücksichtigt der Test, wie stark die Messwerte schwanken. Zum Vergleich entfernt das Programm nacheinander jedes WGP aus der Gruppe und misst erneut. Das ist ein indirekter Nachweis. Treiber, Temperaturregelung und Programme im Hintergrund können das Ergebnis beeinflussen.

- **PASS** gilt nur für die geprüfte Last.
- **FAIL** bedeutet, dass die Überprüfung fehlgeschlagen ist.
- **SUSPECT** erscheint, wenn der Durchsatz keine klare Aussage zulässt oder der Versuch abgebrochen ist.
- **TIMEOUT**, **CRASH** und **THERMAL** beenden den Lauf.
- **UNTESTED** bedeutet, dass der Test noch aussteht.

Keine dieser Meldungen beweist einen Hardwaredefekt. Steht bei Leistung oder Spannung `null`, fehlt der Messwert.

Bei einem regulären Abbruch stellt das Programm die gesicherten Register wieder her. Friert der Rechner ein, starte neu und prüfe **9**. Bleibt nach einem Prozessabbruch ein TT-Profil aktiv, wähle zuerst **19**. Starte bei unklarem Registerzustand neu. Wenn sich das System geändert hat, beginne einen neuen Test. Beim Hochfahren laufen nur die ausdrücklich eingerichteten Startprüfungen. Vor jedem Maskenwechsel und vor dem Zurückstellen speichert das Programm den Zustand jeweils in einem unteilbaren Schreibvorgang.

</details>

## Einstellungen übernehmen oder zurücksetzen

Mit **15** nutzt du die beste geprüfte Maske in der laufenden Sitzung. Mit **17** speicherst du sie für den nächsten Start. Beide Schritte verlangen einen abgeschlossenen Volltest am höchsten TT-Stützpunkt und deine erneute Bestätigung. Sie ändern den Governor nicht dauerhaft.

**Wenn der Rechner nicht mehr richtig startet**, ergänze im Bootmenü für diesen einen Start die Kernelzeile um `systemd.mask=bc250-cu-autotest.service`. Wähle danach **18** und **16**.

Der Startdienst prüft Kernel und TOML-Datei. Vor dem Schreiben setzt er eine Sperre, die erst beim geordneten Beenden des Dienstes verschwindet. Bei einem Fehler versuchen die Überwachungsdienste, die Werksmaske oder die gesicherte TT-Datei wiederherzustellen. Manuelle Änderungen bleiben erhalten.

Mit **10** installierst du `bc250-autotest-curve.service`. Mit **15** startest du `bc250-autotest-live` für die aktuelle Sitzung. Nimm die Profile vor neuen Tests mit **18**, **16** und **11** zurück. Im englischen Originaleditor unter **20** änderst du Einstellungen von Hand. Dabei greifen die Prüfungen des Autotests nicht.

### So entfernst du den Autotest

1. Entferne mit **18** die Startautomatik. Stelle mit **16** die 24 CU wieder her. Wenn du eine Kurve übernommen hast, stelle mit **11** die vorherige Kurve wieder her.
2. Entferne bei Bedarf mit **19** ein verbliebenes TT-Profil. Prüfe, ob 24 CU aktiv sind, bevor du den heruntergeladenen Projektordner löschst.
3. Ergebnisse und Sicherungen bleiben unter `/var/lib/bc250-cu-autotest` erhalten. Archiviere sie, bevor du sie löschst.
4. Entferne mit `rpm-ostree uninstall` nur Pakete, die du ausschließlich für diese Tests installiert hast. Starte danach neu.

## Autotest aktualisieren

Beende laufende Tests und sichere die Ergebnisse, die du behalten möchtest. Falls du einen unterbrochenen Test fortsetzen willst, schließe ihn noch mit der bisherigen Version ab. Führe danach im Projektordner diese Befehle aus.

```bash
git pull --ff-only
./start.sh
```

Prüfe die angezeigte Version. Kontrolliere dann mit **2** die Temperaturen und mit **1** das System.

## Stand der Tests vom 02.01.2027

In Beta 0.6 kommen die Gegenproben mit ausgeglichenen Shader Engines, die optionale SIMD-Messung und der überwachte Autostart über **27** und **28** hinzu. Die lokalen Tests prüfen unter anderem den Ablauf von **24** bis zum Startdienst, die Sperre nach einem Abbruch und die Rückstellung. Echte Neustarts, die Hardware-Kennungen und die Temperaturüberwachung am BC-250 stehen noch aus.

Die Simulation mit zwei unterschiedlich ausgelasteten Shader Engines erreichte mit acht fehlerfreien zusätzlichen WGPs 40 CU. Ohne messbaren Gruppengewinn blieb sie bei 24 CU. Diese Zahlen sind keine Messungen an einer echten GPU.

In **Beta 0.62** testet das Programm standardmäßig bis 1600 MHz, mit manueller Einstellung bis 2000 MHz. Bei der Feinsuche ändert es die Spannung in Schritten von 5 mV. Die Vergleiche mit Vulkan und OpenGL zeigen, wie die GPU bei diesen Tests abschneidet. Die Bildrate in deinem Spiel kann anders ausfallen.

Wenn du Strg+C drückst, wartet das Programm, bis alle Lastprozesse beendet sind. Eine Sperre verhindert, dass die CPU-Last danach verspätet startet. Während die GPU und TT auf die vorherigen Einstellungen zurückkehren, läuft die Temperaturüberwachung weiter.

Auch wenn sich die VID nicht lesen lässt, stellt das Programm die Linux-Taktgrenzen wieder her. Kann es die CPU-Kurve nicht schreiben, bleibt die niedrigere Taktgrenze bestehen, bis du die Ursache geklärt hast. Fallen Sensoren aus, fehlen verlässliche Temperaturwerte. **Wenn der Rechner einfriert, kann die Wiederherstellung scheitern.** Prüfe nach einer Sperre zuerst **9**.

Bevor **10** die Kurve schreibt, richtet das Programm `bc250-autotest-recover.service` ein. TT braucht diesen Dienst bei jedem Start. Er prüft die Sicherung. Nach einer unterbrochenen Installation stellt er die vorherige Datei nur wieder her, wenn der installierte Entwurf noch unverändert ist. **Schlägt die Vorprüfung fehl, kann TT nicht starten. Starte keinen Belastungstest und prüfe die Sicherung.** Erst wenn die vorherige Kurve nachweislich wieder aktiv ist, entfernt **11** die Schutzdienste.

### Was du nach dem Update beachten solltest

Installierte Dienste verwenden weiterhin ihre bisherige Programmkopie. Auch Startprofile bleiben erhalten. Damit die neuen Schutzfunktionen greifen, entferne die alten Dienste wie oben beschrieben und richte sie mit frisch geprüften Ergebnissen wieder ein. Wenn du bereits ein CU-Startprofil nutzt, entferne es zuerst mit **18**. Nach einem neuen Volltest kannst du es mit **17** wieder einrichten.

Du kannst Berichte aus Beta 0.4 weiterhin lesen. Wenn du einen Test fortsetzen oder sein Ergebnis übernehmen möchtest, brauchst du dieselbe Programmversion wie beim Test. Das Programm erkennt weiterhin Profile, prüft die Sicherung und liest die Temperaturen direkt aus. Die Lüftersteuerung bleibt unabhängig. Direktbefehle enden nach einer Aktion.

### So prüfst du die Software lokal

Führe den ersten Befehl im Projektordner aus. Ersetze im zweiten den Beispielpfad durch den Pfad zur Originaldatei.

```bash
python3 -B -m unittest -v
bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh
```

Der zweite Test vergleicht die Prüfsumme der Originaldatei mit dem erwarteten Wert und simuliert PCI, Treibermaske und UMR. Das Verhalten der Linux-Dienste, echte GPU-Last, Stromausfall und der Startdienst müssen noch am BC-250 geprüft werden. Quellen und Lizenz findest du im [Projekteinstieg](https://github.com/ArbtoS/bc250-cu-autotest#deutsch).

## Direktbefehle und Sprache

Die Sprache richtet sich nach der Terminaleinstellung `LANG`. Beginnt der Wert mit `de`, erscheint das Menü auf Deutsch, sonst auf Englisch. Mit `--lang de` oder `--lang en` wechselst du die Sprache für einen einzelnen Aufruf. Der Originaleditor bleibt auf Englisch.

Bei Direktaufrufen von **6**, **7** und **8** legst du die Dauer mit `--minutes` fest. Ohne Angabe gelten 15 Minuten. Bei **7** testest du standardmäßig 24 CU. Mit `--best` verwendest du die geprüfte Maske.

Die [Menütabelle](#alle-31-funktionen) enthält alle Direktbefehle. Für **13** die WGP-Kennung angeben, zum Beispiel `./start.sh single 0.1.4`. Für **8** funktioniert auch `./start.sh tune`.

Gesamtlauf ohne Hardware simulieren

```bash
./start.sh suite --dry-run
```

GPU-Lauf simulieren und Bericht anzeigen

```bash
./start.sh all --dry-run
./start.sh report --dry-run
```

**Beide Beispiele belasten deine Hardware.** Führe sie erst nach erfolgreicher Vorprüfung aus. Wähle den Befehl, den du brauchst. Der erste startet einen Volltest mit eigenen Taktstufen.

```bash
./start.sh full --clocks 1500,1600 --cpu 82 --gpu 77
```

Für den zweiten Befehl brauchst du eine geprüfte Maske. Damit testest du sie 60 Minuten lang.

```bash
./start.sh long --best --minutes 60
```

Mit `--clocks` legst du für `quick`, `single`, `full` und `all` die Taktstufen in MHz fest. Beginne bei 1500 MHz und gib die Werte aufsteigend ohne Leerzeichen oder Wiederholungen an. Bleibe innerhalb des TT-Profils und gehe höchstens bis 2000 MHz.

Mit `--cpu` (1–90 °C) und `--gpu` (1–85 °C) setzt du die Abschaltgrenzen in ganzen Grad. Im ersten Beispiel liegen beide Grenzen niedriger als in der Standardeinstellung. Alle Optionen findest du mit `./start.sh --help`.
