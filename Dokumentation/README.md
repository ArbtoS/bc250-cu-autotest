[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Projekt](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# Betrieb und Auswertung

<a name="technische-bedienungsanleitung"></a>

## Anleitung

Starte im Projektordner `./start.sh`. Gib die Menünummer ein und drücke die Eingabetaste. Nach jeder Aktion erscheint das Menü automatisch wieder. Mit **0** beendest du es.

<details>
<summary>Erster Start · Projekt herunterladen</summary>

Öffne im Desktop-Modus ein Terminal. Du brauchst Git, Bash und Python ab 3.11. Eine GitHub-Anmeldung ist nicht erforderlich.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

</details>

**Ohne Hardware ausprobieren** · Wähle **21**. Die Anzeige `*** SIMULATION ***` kennzeichnet Beispieldaten.

**Vor echter Last** · Sichere offene Arbeiten. Lass die unabhängige Lüftersteuerung laufen. Bei **6** und **8** stoppt der TT-Governor zeitweise und kann dann nicht drosseln. Bei einem Systemstillstand kann auch die Temperaturüberwachung ausfallen.

<details>
<summary>Voraussetzungen und fehlende Pakete</summary>

Vorausgesetzt sind Python ab 3.11, Bash, systemd, ein einzelner AMDGPU-Renderknoten am PCI-Gerät 1002:13fe auf Bus 01, UMR, libdrm, Mesa mit RadeonSI, EGL und Vulkan, ein aktiver TT-Dienst und eine funktionierende Kühlung. Prüfe die Kühlung vor Ort. Schließe GPU-Anwendungen. Der erste Systemcheck lädt drei per SHA-256 geprüfte Skripte und sichert die TOML unter `/var/lib/bc250-cu-autotest`. Die Register werden dabei gelesen. Das Programm ändert weder Kernel, BIOS, Secure Boot, TPM, IOMMU noch CPU-Spannung.

Wenn auf Bazzite Werkzeuge fehlen, prüfe die fehlenden Pakete und die vorgeschlagene Transaktion. Für die Systemschicht kommen folgende Pakete infrage.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Nur bei erfolgreicher Vormerkung neu starten und erneut prüfen. Bei fehlenden Paketen, blockiertem UMR, abweichendem Governor oder falschen Sensordaten anhalten. Die Verfügbarkeit der Pakete im Zielimage ist offen. Keine Schutzfunktion abschalten. Der Test verlangt Secure Boot und eine Identity-Gruppe. Erkannte Startprofile des Originalmanagers oder dieses Projekts sperren Tests. Prüfe andere lokale Startskripte separat.

Bei einer `sudo`-Abfrage gib dein Benutzerpasswort ein. Dabei erscheinen normalerweise keine Zeichen. Prüfe den TT-Höchsttakt, die Spannungsanzeige und die Liste der zusätzlichen WGPs. Ein erfolgreicher Lesetest bestätigt noch keinen Schreibzugriff.

Die [Testplanung](../core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](../linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](../load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

</details>

- **2 – Temperaturen** prüfen. CPU (`Tctl`) und GPU (`edge`) müssen plausible Werte liefern. Bei fehlenden Werten aufhören. Die Abbruchgrenzen liegen bei 90 °C für die CPU und 85 °C für die GPU.
- **1 – System** prüfen. Bei Fehlern anhalten. Prüfe, ob 24 CU aktiv sind und das bestehende TT-Profil bis zum Höchsttakt nutzbar ist.
- **3 – Referenz** startet echte Last nach Bestätigung mit `JA` (englisch `YES`). Prüfe mit **14**, ob `PASS` angezeigt wird. Andernfalls zuerst die Ursache klären.
- **4 – Schnelltest** oder **8 – Gesamtlauf** wählen. Bei **8** übernimmt die Eingabetaste 15 Minuten für die Abschlusslast. Der gesamte Test dauert länger.
- **14 – Ergebnisse** prüfen. Für einen reinen Test bist du fertig. Die Kurve übernimmst du erst mit **10**, die Maske separat mit **15** für die laufende Sitzung oder **17** für den nächsten Start.

## Nach einer Unterbrechung

Drücke `Strg+C` und warte die Rückstellung ab. Bei Stillstand oder ungeprüfter Rückstellung neu starten. Öffne das Menü nach einem Neustart mit `./start.sh`.

**9** zeigt den letzten Versuch. Prüfe den Bericht mit **14** und die Sensoren mit **2**. Erst nach Klärung der Ursache mit **12** fortsetzen. `ARCHIVE` legt den offenen Lauf für einen Neustart des Tests ab.

<details>
<summary>Wiederherstellung und unterbrochene Prüfschritte</summary>

1. Starte nach einem Stillstand neu und prüfe **9**. Die Anzeige enthält Phase, zusätzliche WGPs, Maske, Sollwerte und die letzte verfügbare Messung mit UTC-Zeit. Die Lastmessung wird etwa alle fünf Sekunden gespeichert. Unbekannte Werte erscheinen als `?`. Ein offener Versuch beweist keinen Absturz und keinen Defekt.
2. Prüfe **14** und die Sensoren. Bei unklarer Taktlage nach einem Prozessabbruch zuerst neu starten oder TT mit **19** zurücksetzen.
3. Starte **12** erst nach Klärung der Ursache. Nach Bestätigung wird eine unterbrochene Spannungsreferenz, Reserveprüfung oder TT-Abschlusslast jeweils vollständig wiederholt. Zuvor abgeschlossene Prüfpunkte bleiben erhalten. Ein unterbrochener Spannungssuchpunkt wird ausgelassen. Ein tatsächlich fehlgeschlagener Pflichtversuch erhält keine Freigabe. Unterbrochene Einzel-WGPs werden als verdächtig ausgeschlossen. Der Test startet niemals automatisch beim Booten.

</details>

## Alle 21 Funktionen

<details>
<summary>Menüpunkte 1 bis 21 anzeigen</summary>

| Nr. | Menü | Bedienung und Wirkung |
| --- | --- | --- |
| 1 | System prüfen | Liest Register, lädt Prüfskripte und sichert die TT-Konfiguration. Bei Fehlern vor der Last anhalten. |
| 2 | Temperaturkanäle anzeigen | Zeigt Sensorpfade, Messwerte und Grenzen ohne Last oder Root-Rechte. |
| 3 | 24-CU-Referenz ohne Umschaltung | Prüft die aktive Werksmaske mindestens 60 Sekunden ohne Umschaltung. |
| 4 | Schnelltest | Prüft einzelne WGPs und Kombinationen bei 1500 MHz mit 30 Sekunden Abschlusslast. |
| 5 | Automatischer Volltest | Sucht die beste Maske mit bestehender Kurve. Mindestens 15 Minuten Abschlusslast je Taktstufe. |
| 6 | Nur Undervolting mit geprüfter Maske | Verwendet die geprüfte Maske aus 5 oder 8. Minuten eingeben. Entwurf vor der Übernahme mit 14 prüfen. |
| 7 | Langzeittest | `1` für aktive 24 CU oder `2` für die geprüfte Maske wählen, dann Minuten eingeben. |
| 8 | Gesamtlauf mit Undervolting und Langzeittest | Prüft Referenz, WGPs, Kombinationen, Spannung und TT-Dauerlast. Minuten eingeben. |
| 9 | Letzten Abbruch anzeigen | Zeigt letzten Versuch und Messwerte. Vor dem Fortsetzen Ursache prüfen. |
| 10 | Geprüften TT-Entwurf übernehmen | Ersetzt nach Bestätigung `/etc/cyan-skillfish-governor-tt/config.toml` und startet TT neu. Rückweg über 11. |
| 11 | Vorherige TT-Kurve wiederherstellen | Stellt die gesicherte TT-Kurve wieder her. Zuerst eigene Startautomatik mit 18 entfernen und mit 16 auf 24 CU gehen. |
| 12 | Test fortsetzen | Verwendet nach Bestätigung den gespeicherten Testplan. Keine neuen Takte oder Zeiten eingeben. |
| 13 | Ein WGP erneut testen | Kennung aus 1 als `SE.SH.WGP` eingeben, etwa `0.1.4`. Prüft Referenz und dieses WGP. |
| 14 | Ergebnisse anzeigen | Liest den aktuellen echten Bericht. Bei Abbruch zusätzlich 9 prüfen. |
| 15 | Bestes Ergebnis live anwenden | Aktiviert die geprüfte Maske sofort. Mit 16 zurücksetzen. |
| 16 | 24 CU wiederherstellen | Stellt live 24 CU her. Eine Startautomatik bleibt bestehen. |
| 17 | Bestes Ergebnis für den Start speichern | Richtet die geprüfte Maske für den nächsten Start ein. Nach einem Kombitest zuerst 10. Rückweg über 18. |
| 18 | Eigene Startautomatik entfernen | Entfernt nur den eigenen Startdienst. Für die laufende Sitzung zusätzlich 16 wählen. |
| 19 | Temporäres TT-Profil entfernen | Entfernt ein verbliebenes temporäres TT-Profil. Bei unklarer Registerlage neu starten. |
| 20 | Originalen WGP-Editor öffnen | Manueller Eingriff außerhalb der Testlogik. Pfeile oder `hjkl` bewegen, Leertaste schaltet um, Enter oder `a` zeigt die Auswahl zur Prüfung. `y` bestätigt, `q` beendet. |
| 21 | Simulation ohne Hardware | Simuliert den Schnelltest. Das Ergebnis gilt nur für die Simulation. |

Ein WGP umfasst zwei Compute Units (CU). Die Maske legt die aktiven WGPs fest. TT ist der Cyan Skillfish TT-Governor.

</details>

<details>
<summary>Testdauer, Takte und geprüfte Masken</summary>

Für **3**, **7** (Auswahl 1) und den Beginn von **8** muss die Werksmaske schon aktiv sein. Die Eingangslast läuft mit dem vorhandenen TT-Profil und kann dessen Höchsttakt erreichen. Prüfe deshalb zuerst die Sensoren und das Profil. Die WGP-Suche beginnt anschließend standardmäßig bei 1500 MHz.

**7** erlaubt 1 bis 1440 Minuten, **8** und **6** erlauben für die TT-Abschlusslast 15 bis 1440 Minuten. Standard sind 15 Minuten. Laufende Prüfblöcke werden beendet, die Gesamtdauer kann länger sein. Ein Gesamtlauf enthält die Einzelprüfungen und führt den Schnelltest nicht zusätzlich aus. Es erfolgt keine automatische Übernahme.

`state.verified.json` bewahrt das Ergebnis des letzten abgeschlossenen Voll- oder Gesamttests separat. **7** (Auswahl 2) und **6** benötigen einen passenden Prüfstand derselben Programmversion. Nach einer übernommenen Spannungsänderung ist vor einer weiteren Absenkung ein neuer Volltest erforderlich. Die aktuelle Auswertung und die Freigabe zur Übernahme beziehen sich jeweils auf den aktiven Lauf.

Der Schnelltest nutzt 1500 MHz und 30 Sekunden Abschlusslast. Der Volltest prüft je Takt mindestens 15 Minuten Abschlusslast. Die Restzeit schätzt die noch geplante Last ohne Vulkan, Kompilierung und zusätzliche Kombinationen. Die erste Stufe darf höchstens 1500 MHz betragen. Die Obergrenzen lassen sich absenken. TT muss die Stützpunkte bis zum Zieltakt enthalten. Der Test verwendet die Spannung des nächsthöheren Punktes gemäß TT und lässt die Temperaturregelung bestehen. Ein systemd-Drop-in unter `/run` bindet das Profil ausschließlich für TT ein. Der Dienst startet bei jedem Wechsel neu. Der Test bricht bei unplausibler Taktmessung, Sensorausfall, Temperaturgrenze oder Konflikten mit bekannten Reglern ab.

</details>

<details>
<summary>Sensoren, Gesamtlauf und Undervolting</summary>

**2** zeigt die erkannten Messpfade, Werte und Grenzen ohne sudo, UMR oder Last. Die [BC-250-Sensorübersicht](https://elektricm.github.io/amd-bc250-docs/system/sensors/) und die [k10temp-Dokumentation](https://docs.kernel.org/next/hwmon/k10temp.html) erklären die Zuordnung.

| Treiber und Label | Bedeutung | Abbruch ab |
| --- | --- | --- |
| k10temp / Tctl | CPU-Regelwert, kann von Tdie abweichen | 90 °C |
| amdgpu / edge | GPU Edge am PCI-Gerät 1002:13fe | 85 °C |

Eine unabhängige Überwachung liest beide Kanäle im Abstand von etwa 250 ms, auch bei Taktwechseln, Pausen und Rückstellung. Ein Fehler, eine vertauschte Zuordnung, eine Grenzverletzung oder mehr als zwei Sekunden ohne Messung stoppt den Test. Während der Last erscheinen Temperatur, Takt und Spannung im Terminal. Die Spitzenwerte stehen im Bericht. Die [Achtkern-Telemetrie](https://github.com/higorprado/bc250-8core-telemetry-report) kann bei einzelnen Kernwerten irreführend sein. Der Test verwendet weder diese Werte noch einen Maximalwert aller Sensoren. Zusätzliche Kanäle wie VRAM und Hotspot haben hier keine eigene Abschaltung. Ein blockierter Kernel oder ein beendeter Prozess kann Softwareüberwachung verhindern. Halte die unabhängige Lüfterregelung aktiv.

1. Prüfe **2** und **1**. Der Kombitest erfordert den aktivierten TT-Dienst, eine passende safe-points-TOML und auslesbare VDDGFX-Werte. Die Schreibfunktion lässt sich erst im Test beurteilen.
2. Starte **8**. Die Modi **8** und **6** stoppen den TT-Dienst vorübergehend. Der Test verwendet für die WGP-Suche die bisherige Spannung je Frequenz gemäß [TT-Quellcode](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) und die GPU-Schnittstelle pp_od_clk_voltage. TT kann in dieser Phase nicht selbst drosseln. Keine anderen Taktprogramme starten.
3. Mit der besten bestandenen Maske prüft das Werkzeug auch vorhandene Zwischenpunkte zwischen Start- und Zieltakt. Es senkt die Spannung in Schritten von 10 mV um höchstens 40 mV. Nach einem Rechenfehler endet die Suche an diesem Punkt. Es prüft den letzten bestandenen Wert mit 10 mV Reserve erneut, höchstens bis zur ursprünglichen Spannung. Diese Parameter sind experimentell. Bei fehlender Rückmeldung oder einer Abweichung des Lastmedians über 8 mV bzw. 3 % Takt stoppt der Lauf.
4. Zum Schluss prüft TT den temporären Entwurf mindestens 15 Minuten unter Lastwechseln. Die Obergrenze des Entwurfs ist der Takt der besten WGP-Maske. Niedrigere Punkte unter dem Starttakt bleiben erhalten. Die Testdatei liegt unter `/var/lib/bc250-cu-autotest/state.draft.toml`. Nach normalem Abschluss sind Ausgangsmaske und TT wiederhergestellt. Die Original-TOML bleibt während des Tests unangetastet.
5. Prüfe **14**. Nur **10** mit Bestätigung ersetzt die TOML und startet TT neu. Die Tabelle der Stützpunkte wird neu geschrieben, Kommentare darin können entfallen. Die WGP-Maske wird separat bestätigt. Nach einem Kombitest setzen **15** und **17** die geprüfte Kurve voraus. Für den Rückweg gegebenenfalls zuerst **18**, dann **16** und **11** verwenden. Der Rückweg prüft die Sicherung und verweigert das Überschreiben nachträglicher manueller Änderungen.

</details>

<details>
<summary>Bericht lesen und Ergebnisse bewerten</summary>

`state.json` und `state.txt` liegen neben der TOML-Sicherung. Ein Folgelauf archiviert den vorherigen JSON-Stand. **3**, **13**, **4** und **7** ersetzen die aktive Auswertung und erlauben keine Übernahme. Die Simulation verwendet getrennt `.simulation.json` im Klon. D bezeichnet die Werks-WGPs. Die vier Masken stehen für SE0.SH0 bis SE1.SH1, Bit 0 bis 4 entspricht WGP 0 bis 4.

Lesebeispiel für eine Zeile im Bericht

```text
1500 MHz      0     1     2     3     4
SE0.SH1       D     D     D    --  PASS
```

Spalte 4 in Zeile `SE0.SH1` ergibt die Kennung `0.1.4` für Menüpunkt 13. Dieses WGP hat bei 1500 MHz bestanden. Für Spalte 3 fehlt ein Einzelresultat. Die Zeile sagt nichts über andere Takte aus.

1. Die 24-CU-Referenz muss fehlerfrei laufen. Der OpenGL-Test vergleicht Stichproben mit Python. Vulkan prüft Rechenwerte gegen die CPU und wiederholte Grafikbilder auf Abweichungen.
2. Jedes zusätzliche WGP muss einzeln mehr Durchsatz zeigen. Gefordert sind über 2 % pro zusätzlichem WGP und mehr als die dreifache Summe der medianen absoluten Abweichungen. Bei der Endauswahl wird jedes WGP auch einzeln aus der Gruppe entfernt und der Durchsatz verglichen. Das ist ein indirekter Nachweis. Treiber, thermische Regelung und Hintergrundlast beeinflussen die Messung.
3. PASS gilt nur für die geprüfte Last. FAIL bedeutet zweimalige Verifikationsfehler. SUSPECT umfasst unklaren Durchsatz oder einen unterbrochenen Versuch. TIMEOUT, CRASH und THERMAL stoppen den Lauf. UNTESTED bedeutet ungeprüft. Kein Status beweist einen physischen Defekt. Leistung und Spannung können als null fehlen.
4. Bei regulärem Abbruch stellt der Manager die gesicherten Register wieder her. Nach einem Stillstand neu starten, **14** lesen und **12** nutzen. Nach einem Prozessabbruch mit verbliebenem TT-Profil zuerst **19** und bei unklarem Registerzustand neu starten. Bei abweichendem Systemstand neuen Test beginnen. Es gibt keinen automatischen Teststart. Der Zustand wird vor dem Maskenwechsel und vor dem Rückweg atomar gespeichert.

</details>

<details>
<summary>Übernahme, Rückweg und Deinstallation</summary>

**15** aktiviert das beste Ergebnis live. **17** speichert es separat für den nächsten Start. Beide verlangen einen abgeschlossenen Volltest beim maximalen TT-Stützpunkt und eine erneute Bestätigung. Sie ändern den Governor nicht dauerhaft. Der eigene Dienst prüft Kernel und TOML und setzt vor dem Schreiben eine Startsperre. Sie fällt nach 120 Sekunden erfolgreicher Laufzeit weg. Spätere Abstürze erfasst diese Sperre nicht. Bei Startproblemen im Bootmenü einmalig `systemd.mask=bc250-cu-autotest.service` an die Kernelzeile anhängen. Dann **18** und **16** ausführen. Der englische Originaleditor unter **20** erlaubt manuelle Änderungen außerhalb der Testlogik.

Vor der Deinstallation den eigenen Dienst entfernen, gegebenenfalls **19** verwenden, 24 CU herstellen und den Klon entfernen. Ergebnisse und Sicherungen bleiben unter `/var/lib/bc250-cu-autotest`. Entferne sie erst nach eigener Archivierung. Nur für diesen Test hinzugefügte Pakete gegebenenfalls mit `rpm-ostree uninstall` entfernen und neu starten.

</details>

<details>
<summary>Aktualisierung und Prüfstand</summary>

Beende laufende Tests. Sichere benötigte Ergebnisse und schließe eine gewünschte Fortsetzung vor dem Versionswechsel ab. Führe im Projektordner `git pull --ff-only` aus. Öffne danach `./start.sh` und prüfe die Version sowie die Punkte 2 und 1 erneut.

## Prüfstand · 01.01.2027

Beta 0.31 kehrt nach jeder Aktion ins Menü zurück. Direktbefehle enden weiterhin nach einer Aktion. Berichte aus Beta 0.3 bleiben lesbar. Fortsetzen und Übernehmen erfordern dieselbe Programmversion wie der Test. Der Manager liest die Temperaturen direkt und lässt die Lüftersteuerung vollständig unabhängig. Ein Update ändert bereits installierte Startprofile nicht. Um alte Abhängigkeiten zu entfernen, nutze bei einem vorhandenen CU-Startprofil zuerst **18** und richte es bei Bedarf nach einem neuen Volltest mit **17** wieder ein. Lokal prüfbar mit `python3 -B -m unittest -v` und `bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh`. Der zweite Test prüft die Originaldatei gegen ihren Hash und simuliert PCI, Treibermaske und UMR. Linux-Dienste, GPU-Last, Stromausfall und Startdienst sind auf dem Ziel noch zu prüfen. Quellen und Lizenz stehen im [Projekteinstieg](#deutsch).

</details>

<details>
<summary>Optional · Direktbefehle und Sprache</summary>

Das Menü folgt der Spracheinstellung des Terminals (`LANG`). Beginnt sie mit `de`, erscheint das Menü auf Deutsch, sonst auf Englisch. Nur zum Umschalten für einen Aufruf brauchst du `--lang de` oder `--lang en`. Der Originaleditor ist immer englisch.

Hänge den Befehl an `./start.sh` an. Beispiel für Menüpunkt 13 mit WGP-Kennung `./start.sh single 0.1.4`. Für **8** funktioniert auch `tune`.

1 `check` · 2 `sensors` · 3 `reference` · 4 `quick` · 5 `full` · 6 `undervolt` · 7 `long` · 8 `all` · 9 `last` · 10 `accept-curve` · 11 `undo-curve` · 12 `resume` · 13 `single` · 14 `report` · 15 `apply` · 16 `stock` · 17 `persist` · 18 `remove` · 19 `recover` · 20 `editor` · 21 `demo`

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

</details>
