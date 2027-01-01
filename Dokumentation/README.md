[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Projekt](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# Betrieb und Auswertung

<a name="technische-bedienungsanleitung"></a>

## Anleitung

**Erster Start ohne Hardwarezugriff**

1. Öffne im Desktop-Modus ein Terminal. Sichere offene Arbeiten vor einem echten Test. Die Beta wurde bisher nur mit simulierter Hardware geprüft. Eine Live-Änderung kann den Rechner blockieren.
2. Lade das Projekt einmalig mit Git herunter. Eine GitHub-Anmeldung ist nicht erforderlich. Wenn der Ordner schon existiert, wechsle direkt mit `cd bc250-cu-autotest` hinein.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

3. Tippe `21` und drücke die Eingabetaste. Es erscheint `*** SIMULATION ***`, danach die Auswertung mit Beispieldaten. Mit `./start.sh report --dry-run` öffnest du diesen Bericht erneut. Menüpunkt 14 liest dagegen den echten Lauf.
4. **Nach jeder Aktion landest du wieder im Terminal.** Starte `./start.sh` erneut. Mit `0` und Eingabetaste verlässt du das Menü. Das Menü folgt der Spracheinstellung des Terminals (`LANG`). Beginnt sie mit `de`, erscheint das Menü auf Deutsch, sonst auf Englisch. Nur zum Umschalten für einen Aufruf brauchst du `--lang de` oder `--lang en`. Der Originaleditor ist immer englisch.

**Vom ersten Messwert zum Testergebnis**

1. Lies vor dem Hardwarezugriff die Voraussetzungen unten. Lass die unabhängige Lüftersteuerung laufen. Wähle **2** und prüfe `k10temp / Tctl` und `amdgpu / edge` einzeln. Prüfe Messwerte und Abschaltgrenzen getrennt. Bei fehlenden oder unplausiblen Werten hier aufhören.
2. Wähle **1**. Bei einer `sudo`-Abfrage gib dein Benutzerpasswort ein. Dabei erscheinen normalerweise keine Zeichen. Prüfe den TT-Höchsttakt, die Spannungsanzeige und die Liste der zusätzlichen WGPs. Ein erfolgreicher Lesetest bestätigt noch keinen Schreibzugriff.
3. **Jetzt beginnt echte Last.** Prüfe zuerst, dass 24 CU aktiv sind und das vorhandene TT-Profil bis zum Höchsttakt verwendbar ist. Wähle **3**. Lies den angezeigten Plan. Bestätige eine Freigabe nur mit exakt `JA` (englisch `YES`). Jede andere Eingabe bei dieser Abfrage bricht ab. Öffne danach **14**. Bei fehlendem `PASS` zuerst die Ursache klären.
4. Wähle **4** für einen kurzen Versuch oder **8** für den gesamten Ablauf. Bei **8** übernimmt die Eingabetaste `15` Minuten für die Abschlusslast. Das ist nur der letzte Teil des Laufs. Mit **14** prüfst du anschließend Status, Messwerte und Kurvenentwurf. Für eine reine Prüfung bist du hier fertig. Übernahme und Autostart sind separate Entscheidungen.
5. Mit `Strg+C` kannst du einen laufenden Test abbrechen. Warte die Rückstellung ab. Bleibt der Rechner hängen oder ist die Rückkehr ungeprüft, starte neu und lies den Abschnitt zur Unterbrechung. Bei einem offenen Lauf bedeutet `ARCHIVE`, dass du ihn zugunsten eines neuen Laufs archivierst. Für eine Fortsetzung brich die Abfrage ab und wähle **12**.

## Vor dem ersten Test

Vorausgesetzt sind Python ab 3.11, Bash, systemd, ein einzelner AMDGPU-Renderknoten am PCI-Gerät 1002:13fe auf Bus 01, UMR, libdrm, Mesa mit RadeonSI, EGL und Vulkan, ein aktiver TT-Dienst und eine funktionierende Kühlung. Prüfe die Kühlung vor Ort. Schließe GPU-Anwendungen. Der erste Systemcheck lädt drei per SHA-256 geprüfte Skripte und sichert die TOML unter `/var/lib/bc250-cu-autotest`. Die Register werden dabei gelesen. Das Programm ändert weder Kernel, BIOS, Secure Boot, TPM, IOMMU noch CPU-Spannung.

Wenn auf Bazzite Werkzeuge fehlen, prüfe die fehlenden Pakete und die vorgeschlagene Transaktion. Für die Systemschicht kommen folgende Pakete infrage.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Nur bei erfolgreicher Vormerkung neu starten und erneut prüfen. Bei fehlenden Paketen, blockiertem UMR, abweichendem Governor oder falschen Sensordaten anhalten. Die Verfügbarkeit der Pakete im Zielimage ist offen. Keine Schutzfunktion abschalten. Der Test verlangt Secure Boot und eine Identity-Gruppe. Erkannte Startprofile des Originalmanagers oder dieses Projekts sperren Tests. Prüfe andere lokale Startskripte separat.

## Alle 21 Funktionen

Gib im Menü nur die Nummer ein. Im Terminal verwendest du den Befehl hinter `./start.sh`, etwa `./start.sh single 0.1.4`. Ein WGP umfasst zwei Compute Units (CU). Die Maske legt die aktiven WGPs fest. TT ist der Cyan Skillfish TT-Governor.

| Nr. | Menü | Befehl | Bedienung und Wirkung |
| --- | --- | --- | --- |
| 1 | System prüfen | `check` | Liest Register, lädt Prüfskripte und sichert die TT-Konfiguration. Bei Fehlern vor der Last anhalten. |
| 2 | Temperaturkanäle anzeigen | `sensors` | Zeigt Sensorpfade, Messwerte und Grenzen ohne Last oder Root-Rechte. |
| 3 | 24-CU-Referenz ohne Umschaltung | `reference` | Prüft die aktive Werksmaske mindestens 60 Sekunden ohne Umschaltung. |
| 4 | Schnelltest | `quick` | Prüft einzelne WGPs und Kombinationen bei 1500 MHz mit 30 Sekunden Abschlusslast. |
| 5 | Automatischer Volltest | `full` | Sucht die beste Maske mit bestehender Kurve. Mindestens 15 Minuten Abschlusslast je Taktstufe. |
| 6 | Nur Undervolting mit geprüfter Maske | `undervolt` | Verwendet die geprüfte Maske aus 5 oder 8. Minuten eingeben. Entwurf vor der Übernahme mit 14 prüfen. |
| 7 | Langzeittest | `long` | `1` für aktive 24 CU oder `2` für die geprüfte Maske wählen, dann Minuten eingeben. Direktbefehl für 2 mit `--best` ergänzen. |
| 8 | Gesamtlauf mit Undervolting und Langzeittest | `all` | Prüft Referenz, WGPs, Kombinationen, Spannung und TT-Dauerlast. Minuten eingeben. Auch als `tune` verfügbar. |
| 9 | Letzten Abbruch anzeigen | `last` | Zeigt letzten Versuch und Messwerte. Vor dem Fortsetzen Ursache prüfen. |
| 10 | Geprüften TT-Entwurf übernehmen | `accept-curve` | Ersetzt nach Bestätigung `/etc/cyan-skillfish-governor-tt/config.toml` und startet TT neu. Rückweg über 11. |
| 11 | Vorherige TT-Kurve wiederherstellen | `undo-curve` | Stellt die gesicherte TT-Kurve wieder her. Zuerst eigene Startautomatik mit 18 entfernen und mit 16 auf 24 CU gehen. |
| 12 | Test fortsetzen | `resume` | Verwendet nach Bestätigung den gespeicherten Testplan. Keine neuen Takte oder Zeiten eingeben. |
| 13 | Ein WGP erneut testen | `single` | Kennung aus 1 als `SE.SH.WGP` eingeben, etwa `0.1.4`. Prüft Referenz und dieses WGP. |
| 14 | Ergebnisse anzeigen | `report` | Liest den aktuellen echten Bericht. Bei Abbruch zusätzlich 9 prüfen. |
| 15 | Bestes Ergebnis live anwenden | `apply` | Aktiviert die geprüfte Maske sofort. Mit 16 zurücksetzen. |
| 16 | 24 CU wiederherstellen | `stock` | Stellt live 24 CU her. Eine Startautomatik bleibt bestehen. |
| 17 | Bestes Ergebnis für den Start speichern | `persist` | Richtet die geprüfte Maske für den nächsten Start ein. Nach einem Kombitest zuerst 10. Rückweg über 18. |
| 18 | Eigene Startautomatik entfernen | `remove` | Entfernt nur den eigenen Startdienst. Für die laufende Sitzung zusätzlich 16 wählen. |
| 19 | Temporäres TT-Profil entfernen | `recover` | Entfernt ein verbliebenes temporäres TT-Profil. Bei unklarer Registerlage neu starten. |
| 20 | Originalen WGP-Editor öffnen | `editor` | Manueller Eingriff außerhalb der Testlogik. Pfeile oder `hjkl` bewegen, Leertaste schaltet um, Enter oder `a` zeigt die Auswahl zur Prüfung. `y` bestätigt, `q` beendet. |
| 21 | Simulation ohne Hardware | `demo` | Simuliert den Schnelltest. Das Ergebnis gilt nur für die Simulation. |

Für `reference`, `long` ohne `--best` und den Beginn von `all` muss die Werksmaske schon aktiv sein. Die Eingangslast läuft mit dem vorhandenen TT-Profil und kann dessen Höchsttakt erreichen. Prüfe deshalb zuerst die Sensoren und das Profil. Die WGP-Suche beginnt anschließend standardmäßig bei 1500 MHz.

`long` erlaubt 1 bis 1440 Minuten, `all` und `undervolt` erlauben für die TT-Abschlusslast 15 bis 1440 Minuten. Standard sind 15 Minuten. Laufende Prüfblöcke werden beendet, die Gesamtdauer kann länger sein. Ein Gesamtlauf enthält die Einzelprüfungen und führt den Schnelltest nicht zusätzlich aus. Es erfolgt keine automatische Übernahme.

`state.verified.json` bewahrt das Ergebnis des letzten abgeschlossenen Voll- oder Gesamttests separat. `long --best` und `undervolt` benötigen einen passenden Prüfstand derselben Programmversion. Nach einer übernommenen Spannungsänderung ist vor einer weiteren Absenkung ein neuer Volltest erforderlich. Die aktuelle Auswertung und die Freigabe zur Übernahme beziehen sich jeweils auf den aktiven Lauf.

Der Schnelltest nutzt 1500 MHz und 30 Sekunden Abschlusslast. Der Volltest prüft je Takt mindestens 15 Minuten Abschlusslast. Die Restzeit schätzt die noch geplante Last ohne Vulkan, Kompilierung und zusätzliche Kombinationen. Die erste Stufe darf höchstens 1500 MHz betragen. Die Obergrenzen lassen sich absenken. TT muss die Stützpunkte bis zum Zieltakt enthalten. Der Test verwendet die Spannung des nächsthöheren Punktes gemäß TT und lässt die Temperaturregelung bestehen. Ein systemd-Drop-in unter `/run` bindet das Profil ausschließlich für TT ein. Der Dienst startet bei jedem Wechsel neu. Der Test bricht bei unplausibler Taktmessung, Sensorausfall, Temperaturgrenze oder Konflikten mit bekannten Reglern ab.

### Befehle und Grenzen

Gesamtlauf und Bericht ohne Hardware ausprobieren

```bash
./start.sh all --dry-run
./start.sh report --dry-run
```

**Echte Last** — nur nach erfolgreicher Vorprüfung. Die Beispiele sind getrennte Aufrufe. Der zweite setzt eine geprüfte Maske voraus.

```bash
./start.sh full --clocks 1500,1700,1850,2000 --cpu 85 --gpu 80
./start.sh long --best --minutes 60
```

`--clocks` gilt für `quick`, `single`, `full` und `all`. Gib MHz aufsteigend ohne Leerzeichen und Wiederholungen an, beginnend bei 500 bis 1500 MHz und höchstens bis 2000 MHz innerhalb des TT-Profils. `--cpu` (1–90 °C) und `--gpu` (1–85 °C) setzen ganze Gradwerte für den Abbruch. Die Beispiele senken beide Grenzen. Alle Optionen zeigt `./start.sh --help`.

## Nach einer Unterbrechung

1. Starte nach einem Stillstand neu und prüfe `./start.sh last`. Die Anzeige enthält Phase, zusätzliche WGPs, Maske, Sollwerte und die letzte verfügbare Messung mit UTC-Zeit. Die Lastmessung wird etwa alle fünf Sekunden gespeichert. Unbekannte Werte erscheinen als `?`. Ein offener Versuch beweist keinen Absturz und keinen Defekt.
2. Prüfe `./start.sh report` und die Sensoren. Bei unklarer Taktlage nach einem Prozessabbruch zuerst neu starten oder TT mit `./start.sh recover` zurücksetzen.
3. Starte `./start.sh resume` erst nach Klärung der Ursache. Nach Bestätigung wird eine unterbrochene Spannungsreferenz, Reserveprüfung oder TT-Abschlusslast jeweils vollständig wiederholt. Zuvor abgeschlossene Prüfpunkte bleiben erhalten. Ein unterbrochener Spannungssuchpunkt wird ausgelassen. Ein tatsächlich fehlgeschlagener Pflichtversuch erhält keine Freigabe. Unterbrochene Einzel-WGPs werden als verdächtig ausgeschlossen. Der Test startet niemals automatisch beim Booten.

## WGP-Test und Undervolting in einem Lauf

`./start.sh sensors` zeigt die erkannten Messpfade, Werte und Grenzen ohne sudo, UMR oder Last. Die [BC-250-Sensorübersicht](https://elektricm.github.io/amd-bc250-docs/system/sensors/) und die [k10temp-Dokumentation](https://docs.kernel.org/next/hwmon/k10temp.html) erklären die Zuordnung.

| Treiber und Label | Bedeutung | Abbruch ab |
| --- | --- | --- |
| k10temp / Tctl | CPU-Regelwert, kann von Tdie abweichen | 90 °C |
| amdgpu / edge | GPU Edge am PCI-Gerät 1002:13fe | 85 °C |

Eine unabhängige Überwachung liest beide Kanäle im Abstand von etwa 250 ms, auch bei Taktwechseln, Pausen und Rückstellung. Ein Fehler, eine vertauschte Zuordnung, eine Grenzverletzung oder mehr als zwei Sekunden ohne Messung stoppt den Test. Während der Last erscheinen Temperatur, Takt und Spannung im Terminal. Die Spitzenwerte stehen im Bericht. Die [Achtkern-Telemetrie](https://github.com/higorprado/bc250-8core-telemetry-report) kann bei einzelnen Kernwerten irreführend sein. Der Test verwendet weder diese Werte noch einen Maximalwert aller Sensoren. Zusätzliche Kanäle wie VRAM und Hotspot haben hier keine eigene Abschaltung. Ein blockierter Kernel oder ein beendeter Prozess kann Softwareüberwachung verhindern. Halte die unabhängige Lüfterregelung aktiv.

1. Probiere `./start.sh all --dry-run` ohne Hardware. Prüfe danach `./start.sh sensors` und `./start.sh check`. Der Kombitest erfordert den aktivierten TT-Dienst, eine passende safe-points-TOML und auslesbare VDDGFX-Werte. Die Schreibfunktion lässt sich erst im Test beurteilen.
2. Starte `./start.sh all`. Die Modi `all` und `undervolt` stoppen den TT-Dienst vorübergehend. Der Test verwendet für die WGP-Suche die bisherige Spannung je Frequenz gemäß [TT-Quellcode](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) und die GPU-Schnittstelle pp_od_clk_voltage. TT kann in dieser Phase nicht selbst drosseln. Keine anderen Taktprogramme starten.
3. Mit der besten bestandenen Maske prüft das Werkzeug auch vorhandene Zwischenpunkte zwischen Start- und Zieltakt. Es senkt die Spannung in Schritten von 10 mV um höchstens 40 mV. Nach einem Rechenfehler endet die Suche an diesem Punkt. Es prüft den letzten bestandenen Wert mit 10 mV Reserve erneut, höchstens bis zur ursprünglichen Spannung. Diese Parameter sind experimentell. Bei fehlender Rückmeldung oder einer Abweichung des Lastmedians über 8 mV bzw. 3 % Takt stoppt der Lauf.
4. Zum Schluss prüft TT den temporären Entwurf mindestens 15 Minuten unter Lastwechseln. Die Obergrenze des Entwurfs ist der Takt der besten WGP-Maske. Niedrigere Punkte unter dem Starttakt bleiben erhalten. Die Testdatei liegt unter `/var/lib/bc250-cu-autotest/state.draft.toml`. Nach normalem Abschluss sind Ausgangsmaske und TT wiederhergestellt. Die Original-TOML bleibt während des Tests unangetastet.
5. Prüfe `./start.sh report`. Nur `./start.sh accept-curve` mit Bestätigung ersetzt die TOML und startet TT neu. Die Tabelle der Stützpunkte wird neu geschrieben, Kommentare darin können entfallen. Die WGP-Maske wird separat bestätigt. Nach einem Kombitest setzen `apply` und `persist` die geprüfte Kurve voraus. Für den Rückweg gegebenenfalls zuerst `remove`, dann `stock` und `./start.sh undo-curve` verwenden. Der Rückweg prüft die Sicherung und verweigert das Überschreiben nachträglicher manueller Änderungen.

## Ergebnisse und Wiederaufnahme

`state.json` und `state.txt` liegen neben der TOML-Sicherung. Ein Folgelauf archiviert den vorherigen JSON-Stand. `reference`, `single`, `quick` und `long` ersetzen die aktive Auswertung und erlauben keine Übernahme. Die Simulation verwendet getrennt `.simulation.json` im Klon. D bezeichnet die Werks-WGPs. Die vier Masken stehen für SE0.SH0 bis SE1.SH1, Bit 0 bis 4 entspricht WGP 0 bis 4.

Lesebeispiel für eine Zeile im Bericht

```text
1500 MHz      0     1     2     3     4
SE0.SH1       D     D     D    --  PASS
```

Spalte 4 in Zeile `SE0.SH1` ergibt die Kennung `0.1.4` für Menüpunkt 13. Dieses WGP hat bei 1500 MHz bestanden. Für Spalte 3 fehlt ein Einzelresultat. Die Zeile sagt nichts über andere Takte aus.

1. Die 24-CU-Referenz muss fehlerfrei laufen. Der OpenGL-Test vergleicht Stichproben mit Python. Vulkan prüft Rechenwerte gegen die CPU und wiederholte Grafikbilder auf Abweichungen.
2. Jedes zusätzliche WGP muss einzeln mehr Durchsatz zeigen. Gefordert sind über 2 % pro zusätzlichem WGP und mehr als die dreifache Summe der medianen absoluten Abweichungen. Bei der Endauswahl wird jedes WGP auch einzeln aus der Gruppe entfernt und der Durchsatz verglichen. Das ist ein indirekter Nachweis. Treiber, thermische Regelung und Hintergrundlast beeinflussen die Messung.
3. PASS gilt nur für die geprüfte Last. FAIL bedeutet zweimalige Verifikationsfehler. SUSPECT umfasst unklaren Durchsatz oder einen unterbrochenen Versuch. TIMEOUT, CRASH und THERMAL stoppen den Lauf. UNTESTED bedeutet ungeprüft. Kein Status beweist einen physischen Defekt. Leistung und Spannung können als null fehlen.
4. Bei regulärem Abbruch stellt der Manager die gesicherten Register wieder her. Nach einem Stillstand neu starten, `report` lesen und `resume` nutzen. Nach einem Prozessabbruch mit verbliebenem TT-Profil zuerst `recover` und bei unklarem Registerzustand neu starten. Bei abweichendem Systemstand neuen Test beginnen. Es gibt keinen automatischen Teststart. Der Zustand wird vor dem Maskenwechsel und vor dem Rückweg atomar gespeichert.

## Übernahme, Rückweg und Entfernung

`apply` aktiviert das beste Ergebnis live. `persist` speichert es separat für den nächsten Start. Beide verlangen einen abgeschlossenen Volltest beim maximalen TT-Stützpunkt und eine erneute Bestätigung. Sie ändern den Governor nicht dauerhaft. Der eigene Dienst prüft Kernel und TOML und setzt vor dem Schreiben eine Startsperre. Sie fällt nach 120 Sekunden erfolgreicher Laufzeit weg. Spätere Abstürze erfasst diese Sperre nicht. Bei Startproblemen im Bootmenü einmalig `systemd.mask=bc250-cu-autotest.service` an die Kernelzeile anhängen. Dann `./start.sh remove` und `./start.sh stock` ausführen. Der englische Originaleditor unter `editor` erlaubt manuelle Änderungen außerhalb der Testlogik.

Vor der Deinstallation den eigenen Dienst entfernen, gegebenenfalls `recover` verwenden, 24 CU herstellen und den Klon entfernen. Ergebnisse und Sicherungen bleiben unter `/var/lib/bc250-cu-autotest`. Entferne sie erst nach eigener Archivierung. Nur für diesen Test hinzugefügte Pakete gegebenenfalls mit `rpm-ostree uninstall` entfernen und neu starten.

### Aktualisieren

Beende laufende Tests. Sichere benötigte Ergebnisse und schließe eine gewünschte Fortsetzung vor dem Versionswechsel ab. Führe im Projektordner `git pull --ff-only` aus. Öffne danach `./start.sh` und prüfe die Version sowie die Punkte 2 und 1 erneut.

## Prüfstand · 01.01.2027

Beta 0.3 ergänzt getrennte Testmodi, Gesamtlauf und Abbruchprotokoll. Der Manager liest die Temperaturen direkt und lässt die Lüftersteuerung vollständig unabhängig. Ein Update ändert bereits installierte Startprofile nicht. Um alte Abhängigkeiten zu entfernen, nutze bei einem vorhandenen CU-Startprofil zuerst „remove“ und richte es bei Bedarf nach einem neuen Volltest mit „persist“ wieder ein. Lokal prüfbar mit `python3 -B -m unittest -v` und `bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh`. Der zweite Test prüft die Originaldatei gegen ihren Hash und simuliert PCI, Treibermaske und UMR. Linux-Dienste, GPU-Last, Stromausfall und Startdienst sind auf dem Ziel noch zu prüfen. Quellen und Lizenz stehen im [Projekteinstieg](https://github.com/ArbtoS/bc250-cu-autotest#deutsch).
