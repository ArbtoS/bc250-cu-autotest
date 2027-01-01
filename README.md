# English

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.31

[**User guide**](#user-guide) · [All 21 menu options](#all-21-functions)

Find a candidate WGP layout for a single BC-250 running Bazzite and the TT governor. Software tests use simulated registers. Hardware validation is pending. **A live change can freeze the entire machine.** Save your work. Keep recovery access available.

<details>
<summary>First run · Download the project</summary>

Open a desktop terminal. You need Git, Bash and Python 3.11 or newer. No GitHub login is required.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

</details>

# Operation and interpretation

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

## User guide

Run `./start.sh` in the project folder. Enter a menu number and press Enter. The menu returns automatically after each action. Choose **0** to exit.

**Try it without hardware** · Choose **21**. Look for `*** SIMULATION ***` above the sample results.

**Before real load** · Save your work. Keep independent fan control running. During **6** and **8**, the TT governor stops temporarily and cannot throttle. If the machine freezes, temperature monitoring may also stop.

<details>
<summary>Prerequisites and missing packages</summary>

Use Python 3.11+, Bash, systemd, one AMDGPU render node on PCI device 1002:13fe on bus 01, UMR, libdrm, Mesa with RadeonSI, EGL and Vulkan, an active TT service and effective cooling. Check cooling locally and close GPU applications. The first check downloads three SHA-256 verified scripts, saves the TOML under `/var/lib/bc250-cu-autotest` and reads registers. The application leaves the kernel, BIOS, Secure Boot, TPM, IOMMU and CPU voltage alone.

On Bazzite review missing packages and the proposed transaction before layering packages. Possible host packages follow.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Reboot only after successful staging and repeat the check. Stop if packages are unavailable, UMR is blocked, the governor differs or sensor data is unreliable. Package availability on the target image is unconfirmed. Keep security features enabled. The scan requires Secure Boot and an identity group. Detected boot profiles from this project or the original manager block testing. Check any other local startup scripts separately.

If `sudo` prompts for your password, enter it even though no characters appear. Check the TT maximum clock, voltage reading and list of extra WGPs. A successful read does not verify writes.

The [planner](core.py) ranks by CU count, then clock. The [Linux adapter](linux.py) uses a temporary TT profile. The [load probe](load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

</details>

- **2 – Temperatures**. Verify plausible CPU (`Tctl`) and GPU (`edge`) readings. Stop if missing. The stop limits are 90 °C for CPU and 85 °C for GPU.
- **1 – System check**. Resolve errors first. Verify 24 active CUs and a usable TT profile up to its maximum clock.
- **3 – Reference** starts real load after confirmation with `YES` (German `JA`). Check for `PASS` with **14**. Investigate any other result first.
- Choose **4 – Quick scan** or **8 – Complete run**. In **8**, Enter selects 15 minutes for the final load alone. The entire test takes longer.
- **14 – Results**. Stop here for testing only. Install the curve separately with **10** and the mask with **15** for this session or **17** for next boot.

## After an interruption

Press `Ctrl+C` and wait for restoration. Reboot after a freeze or unverified rollback. After a reboot, reopen the menu with `./start.sh`.

**9** shows the last attempt. Check results with **14** and sensors with **2**. Resolve the cause before resuming with **12**. `ARCHIVE` sets the pending run aside for a new scan.

<details>
<summary>Recovery and interrupted tests</summary>

1. Reboot after a freeze and inspect **9**. It shows the phase, extra WGPs, mask, targets and latest available sample with UTC time. Under load samples are saved about every five seconds. Unknowns appear as `?`. A pending test does not prove a crash or defect.
2. Check **14** and sensors. If clocks are uncertain after a killed process, reboot or reset TT with **19**.
3. Run **12** after investigating the cause. After confirmation an interrupted voltage baseline, reserve test or final TT load restarts from the beginning of that phase. Completed checks remain saved. Interrupted voltage search points are skipped. A failed mandatory check cannot authorize adoption. Interrupted individual WGPs are excluded as suspect. Tests never resume automatically at boot.

</details>

## All 21 functions

<details>
<summary>Show options 1 to 21</summary>

| No. | Menu | Input and effect |
| --- | --- | --- |
| 1 | Check system | Reads registers, downloads test scripts and backs up TT settings. Resolve errors before applying load. |
| 2 | Show temperature channels | Shows sensor paths, readings and limits without load or root privileges. |
| 3 | 24-CU reference without switching | Tests the active stock mask for at least 60 seconds without switching. |
| 4 | Quick scan | Tests individual WGPs and combinations at 1500 MHz with a 30-second final load. |
| 5 | Automatic full scan | Finds the best mask with the existing curve. At least 15 minutes of final load per clock. |
| 6 | Undervolt verified mask only | Uses a verified mask from 5 or 8. Enter minutes. Inspect the draft with 14 before installation. |
| 7 | Endurance test | Choose `1` for active 24 CUs or `2` for the verified mask, then enter minutes. |
| 8 | Complete run with undervolting and endurance test | Tests reference, WGPs, combinations, voltage and TT endurance. Enter minutes. |
| 9 | Show last interruption | Shows the last attempt and readings. Investigate before resuming. |
| 10 | Install tested TT draft | Replaces `/etc/cyan-skillfish-governor-tt/config.toml` after confirmation and restarts TT. Revert with 11. |
| 11 | Restore previous TT curve | Restores the backed-up TT curve. First remove the boot service with 18 and restore 24 CUs with 16. |
| 12 | Resume scan | Uses the saved plan after confirmation. Omit new clocks and durations. |
| 13 | Retest one WGP | Enter an ID from 1 as `SE.SH.WGP`, for example `0.1.4`. Tests the reference and that WGP. |
| 14 | Show results | Reads the current hardware report. Also check 9 after interruption. |
| 15 | Apply best result live | Activates the verified mask immediately. Revert with 16. |
| 16 | Restore 24 CU | Restores 24 CUs live. Boot settings remain in effect. |
| 17 | Persist best result | Configures the verified mask for next boot. After a combined scan use 10 first. Revert with 18. |
| 18 | Remove autotest boot service | Removes only this project's boot service. Also use 16 for the live session. |
| 19 | Recover TT profile | Removes a leftover temporary TT profile. Reboot if register state is uncertain. |
| 20 | Open upstream WGP editor | Manual changes outside test logic. Move with arrows or `hjkl`, toggle with Space, review with Enter or `a`. Press `y` to confirm or `q` to quit. |
| 21 | Simulate without hardware | Simulates a quick scan. Results apply only to the simulation. |

Each WGP contains two compute units (CUs). The mask selects active WGPs. TT means the Cyan Skillfish TT governor.

</details>

<details>
<summary>Duration, clocks and verified masks</summary>

The stock mask must already be active for **3**, **7** (choice 1) and the start of **8**. Initial load uses the current TT profile and can reach its maximum clock. Check the sensors and profile first. The WGP search then starts at 1500 MHz by default.

**7** accepts 1–1440 minutes. For the final TT load in **8** and **6**, choose 15–1440 minutes. The default is 15 minutes. Test blocks run to completion, so total time can be longer. The complete run includes individual checks and omits the redundant quick scan. No result is applied automatically.

`state.verified.json` stores the last completed full or combined result separately. **7** (choice 2) and **6** require a matching test from this version. After installing a new curve run another full scan before lowering voltages again. The active report and approval commands refer to the current run.

Quick uses 1500 MHz and a 30-second final load. Full runs at least 15 minutes of final load per clock. The estimate excludes Vulkan, compilation and additional combinations. The first step must be at most 1500 MHz. Temperature limits can be lowered. TT must have safe points covering the target. The test uses the next higher point's voltage as TT does and retains thermal control. A systemd drop-in under `/run` binds the profile for TT only. The service restarts on every change. Inconsistent clock readings, lost sensors, thermal limits or known competing governors stop the test.

</details>

<details>
<summary>Sensors, complete run and undervolting</summary>

**2** shows the detected paths, readings and limits without sudo, UMR or load. See the [BC-250 sensor guide](https://elektricm.github.io/amd-bc250-docs/system/sensors/) and [k10temp documentation](https://docs.kernel.org/next/hwmon/k10temp.html).

| Driver and label | Meaning | Stop at |
| --- | --- | --- |
| k10temp / Tctl | CPU control value, may differ from Tdie | 90 °C |
| amdgpu / edge | GPU edge on PCI device 1002:13fe | 85 °C |

An independent monitor samples both channels roughly every 250 ms during tests, clock transitions, pauses and rollback. An error, changed mapping, limit violation or more than two seconds without a sample stops the test. The terminal displays temperatures, frequency and voltage during load. The report includes peaks. [Eight-core telemetry](https://github.com/higorprado/bc250-8core-telemetry-report) can give misleading per-core readings. The test uses neither these values nor a maximum across all sensors. Extra channels such as VRAM and hotspot have no separate cut-off here. A frozen kernel or a killed process can prevent software monitoring. Keep independent fan control running.

1. Run **2** and **1**. The combined test requires an enabled TT service, compatible safe-points TOML and VDDGFX telemetry. Only a live test can verify write support.
2. Run **8**. Both **8** and **6** temporarily stop TT. The WGP scan uses the existing voltage for each frequency according to the [TT source](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) and the GPU pp_od_clk_voltage interface. TT cannot throttle while stopped. Keep other clock tools closed.
3. With the best passing mask the tool also checks intermediate points between the starting and target clock. It reduces voltage in 10 mV steps by up to 40 mV. A calculation error ends the search at that point. It retests the last passing value with 10 mV headroom up to the original voltage. These are experimental parameters. Missing telemetry or a median deviation above 8 mV or 3% frequency under load stops the run.
4. TT then checks the temporary draft under varying loads for at least 15 minutes. Its maximum frequency is that of the best WGP mask. Points below the starting frequency remain unchanged. The draft is stored at `/var/lib/bc250-cu-autotest/state.draft.toml`. Normal completion restores the original mask and governor. The test leaves the original TOML untouched.
5. Review **14**. Only a confirmed **10** replaces the TOML and restarts TT. The safe-point table is regenerated and may lose comments. WGP activation requires separate confirmation. After a combined scan, **15** and **17** require the tested curve. To revert, use **18** if necessary, then **16** and **11**. Rollback checks the backup and refuses to overwrite subsequent manual changes.

</details>

<details>
<summary>Read and interpret results</summary>

`state.json` and `state.txt` sit next to the TOML backup. New runs archive previous JSON. Single-WGP retests replace the active report and cannot authorize application. Simulation uses a separate `.simulation.json` inside the clone. D denotes stock WGPs. The four masks cover SE0.SH0 through SE1.SH1, bits 0 through 4 correspond to WGPs 0 through 4.

Example of one report row

```text
1500 MHz      0     1     2     3     4
SE0.SH1       D     D     D    --  PASS
```

Column 4 of `SE0.SH1` gives ID `0.1.4` for option 13. This WGP passed at 1500 MHz. Column 3 has no individual result. The row says nothing about other clocks.

1. The 24-CU reference must pass. OpenGL samples are checked against Python. Vulkan checks calculations against the CPU and repeated rendered frames for discrepancies.
2. Each additional WGP must improve throughput individually. The threshold is over 2% per additional WGP and more than three times the sum of median absolute deviations. The final group is compared against controls with each member removed in turn. This evidence is indirect. Driver behaviour, thermal control and background activity affect results.
3. PASS covers only the tested load. FAIL indicates two verification failures. SUSPECT includes inconclusive throughput and interrupted attempts. TIMEOUT, CRASH and THERMAL stop the run. UNTESTED means no test. No result proves a physical defect. Missing power and voltage values may be null.
4. Normal cancellation restores saved registers. After a freeze reboot, read **14** and use **12**. If a killed process left a TT profile, use **19** first and reboot if registers are uncertain. Start a new run after a system change. No tests start on boot. State is committed atomically before switching masks and before rollback.

</details>

<details>
<summary>Apply, revert and uninstall</summary>

**15** activates the best result live. **17** separately saves it for the next boot. Both require a completed full test at the maximum TT safe point and explicit confirmation. Neither permanently changes the governor. The service checks kernel and TOML, then sets a persistent interlock before writing. It clears after 120 seconds of successful runtime. Later crashes are outside this window. For boot trouble temporarily append `systemd.mask=bc250-cu-autotest.service` at the boot menu. Run **18** and **16**. The English upstream **20** allows manual changes outside the test logic.

To uninstall, remove the service, use **19** if necessary, restore 24 CUs and delete the clone. Results and backups remain in `/var/lib/bc250-cu-autotest`. Archive them before removal. If needed, use `rpm-ostree uninstall` only for packages layered for these tests and reboot.

</details>

<details>
<summary>Updates and validation</summary>

Finish running tests and any planned resume before changing versions. Save results you need. Run `git pull --ff-only` in the project folder. Reopen `./start.sh`, verify the version and repeat options 2 and 1.

## Validation · 01.01.2027

Beta 0.31 returns to the menu after each action. Direct commands still run once. Beta 0.3 reports remain readable. Resuming or applying results requires the same program version as the test. The manager reads temperatures directly and leaves fan control entirely independent. Updates leave installed boot profiles untouched. To remove old dependencies from an existing CU boot profile, use **18** and optionally **17** after a fresh full scan. Run `python3 -B -m unittest -v` and `bash test_bridge.sh /path/to/bc250-cu-live-manager.sh`. The latter checks the original file hash and simulates PCI, driver topology and UMR. Linux services, real GPU loads, power loss and boot behaviour await target verification. See the [project introduction](#english) for sources and licence.

</details>

<details>
<summary>Optional · Commands and language</summary>

The menu uses the terminal language (`LANG`). Values starting with `de` select German, all others select English. Use `--lang de` or `--lang en` only to override the language for one run. The upstream editor always uses English.

Append the command to `./start.sh`. For option 13 with a WGP ID use `./start.sh single 0.1.4`. Option **8** also accepts `tune`.

1 `check` · 2 `sensors` · 3 `reference` · 4 `quick` · 5 `full` · 6 `undervolt` · 7 `long` · 8 `all` · 9 `last` · 10 `accept-curve` · 11 `undo-curve` · 12 `resume` · 13 `single` · 14 `report` · 15 `apply` · 16 `stock` · 17 `persist` · 18 `remove` · 19 `recover` · 20 `editor` · 21 `demo`

Preview the complete run and report without hardware

```bash
./start.sh all --dry-run
./start.sh report --dry-run
```

**Real load** — only after preflight checks pass. These are separate examples. The second requires a verified mask.

```bash
./start.sh full --clocks 1500,1700,1850,2000 --cpu 85 --gpu 80
./start.sh long --best --minutes 60
```

Use `--clocks` with `quick`, `single`, `full` and `all`. List increasing MHz values without spaces or duplicates, starting at 500–1500 MHz and ending at most at 2000 MHz within the TT profile. `--cpu` (1–90 °C) and `--gpu` (1–85 °C) set integer stop thresholds. The example lowers both. See `./start.sh --help` for options.

</details>

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for register routing, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The external manager has no explicit licence in the reviewed tree. It is fetched separately. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.

# Deutsch

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.31

[**Anleitung**](#anleitung) · [Alle 21 Menüpunkte](#alle-21-funktionen)

Das Werkzeug sucht eine WGP-Belegung für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Eine Live-Änderung kann den Rechner vollständig blockieren.** Sichere offene Arbeiten und halte einen Rückweg bereit.

<details>
<summary>Erster Start · Projekt herunterladen</summary>

Öffne im Desktop-Modus ein Terminal. Du brauchst Git, Bash und Python ab 3.11. Eine GitHub-Anmeldung ist nicht erforderlich.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

</details>

# Betrieb und Auswertung

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

<a name="technische-bedienungsanleitung"></a>

## Anleitung

Starte im Projektordner `./start.sh`. Gib die Menünummer ein und drücke die Eingabetaste. Nach jeder Aktion erscheint das Menü automatisch wieder. Mit **0** beendest du es.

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

Die [Testplanung](core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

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

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
