# English

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.3

[**User guide**](#user-guide) · [All 21 menu options](#all-21-functions)

Find a candidate WGP layout for a single BC-250 running Bazzite and the TT governor. Software tests use simulated registers. Hardware validation is pending. **A live change can freeze the entire machine.** Save your work. Keep recovery access available.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Choose **21** to simulate first. Before real load, check sensors with **2** and the system with **1**.

Use `./start.sh reference` to test the active 24 CUs. For the combined scan, preview `./start.sh all --dry-run`. Read the temperature channels with `./start.sh sensors` before applying load.

The [planner](core.py) ranks by CU count, then clock. The [Linux adapter](linux.py) uses a temporary TT profile. The [load probe](load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for register routing, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The external manager has no explicit licence in the reviewed tree. It is fetched separately. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.

# Operation and interpretation

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

## User guide

**First run without hardware access**

1. Open a terminal in desktop mode. Save your work before any real test. This beta has only been tested with simulated hardware. A live change can freeze the machine.
2. Download the project once with Git. No GitHub login is required. If you already have the clone, use `cd bc250-cu-autotest` to enter it.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

3. Type `21` and press Enter. Look for `*** SIMULATION ***` followed by sample results. Reopen them with `./start.sh report --dry-run`. Option 14 reads the real run.
4. **Each action returns to the shell.** Run `./start.sh` again. Press `0` and Enter to exit. The menu uses the terminal language (`LANG`). Values starting with `de` select German, all others select English. Use `--lang de` or `--lang en` only to override the language for one run. The upstream editor always uses English.

**From sensor readings to results**

1. Read the prerequisites below before accessing hardware. Keep independent fan control running. Choose **2** and check `k10temp / Tctl` and `amdgpu / edge` individually. Distinguish current readings from shutdown thresholds. Stop here if readings are missing or implausible.
2. Choose **1**. If `sudo` prompts for your password, enter it even though no characters appear. Check the TT maximum clock, voltage reading and list of extra WGPs. A successful read does not verify writes.
3. **Real load starts here.** Verify that 24 CUs are active and the existing TT profile is usable up to its maximum clock. Choose **3**. Review the plan. Type exactly `YES` (German `JA`) to confirm. Any other response to this prompt cancels. Open **14** afterwards. Investigate any result other than `PASS` before proceeding.
4. Choose **4** for a short scan or **8** for the complete run. In **8**, press Enter to use `15` minutes for the final load alone. Use **14** to review status, readings and the draft curve. Stop here for testing only. Applying results and enabling boot changes are separate decisions.
5. Press `Ctrl+C` to interrupt a running test. Wait for restoration. If the machine freezes or rollback is unverified, reboot and follow the interruption section. At the unfinished run prompt, `ARCHIVE` archives that run to begin another. To continue instead, cancel the prompt and choose **12**.

## Before testing

Use Python 3.11+, Bash, systemd, one AMDGPU render node on PCI device 1002:13fe on bus 01, UMR, libdrm, Mesa with RadeonSI, EGL and Vulkan, an active TT service and effective cooling. Check cooling locally and close GPU applications. The first check downloads three SHA-256 verified scripts, saves the TOML under `/var/lib/bc250-cu-autotest` and reads registers. The application leaves the kernel, BIOS, Secure Boot, TPM, IOMMU and CPU voltage alone.

On Bazzite review missing packages and the proposed transaction before layering packages. Possible host packages follow.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Reboot only after successful staging and repeat the check. Stop if packages are unavailable, UMR is blocked, the governor differs or sensor data is unreliable. Package availability on the target image is unconfirmed. Keep security features enabled. The scan requires Secure Boot and an identity group. Detected boot profiles from this project or the original manager block testing. Check any other local startup scripts separately.

## All 21 functions

Enter only the number in the menu. In the shell, append the command to `./start.sh`, e.g. `./start.sh single 0.1.4`. Each WGP contains two compute units (CUs). The mask selects active WGPs. TT means the Cyan Skillfish TT governor.

| No. | Menu | Command | Input and effect |
| --- | --- | --- | --- |
| 1 | Check system | `check` | Reads registers, downloads test scripts and backs up TT settings. Resolve errors before applying load. |
| 2 | Show temperature channels | `sensors` | Shows sensor paths, readings and limits without load or root privileges. |
| 3 | 24-CU reference without switching | `reference` | Tests the active stock mask for at least 60 seconds without switching. |
| 4 | Quick scan | `quick` | Tests individual WGPs and combinations at 1500 MHz with a 30-second final load. |
| 5 | Automatic full scan | `full` | Finds the best mask with the existing curve. At least 15 minutes of final load per clock. |
| 6 | Undervolt verified mask only | `undervolt` | Uses a verified mask from 5 or 8. Enter minutes. Inspect the draft with 14 before installation. |
| 7 | Endurance test | `long` | Choose `1` for active 24 CUs or `2` for the verified mask, then enter minutes. Add `--best` on the command line for 2. |
| 8 | Complete run with undervolting and endurance test | `all` | Tests reference, WGPs, combinations, voltage and TT endurance. Enter minutes. Alias `tune`. |
| 9 | Show last interruption | `last` | Shows the last attempt and readings. Investigate before resuming. |
| 10 | Install tested TT draft | `accept-curve` | Replaces `/etc/cyan-skillfish-governor-tt/config.toml` after confirmation and restarts TT. Revert with 11. |
| 11 | Restore previous TT curve | `undo-curve` | Restores the backed-up TT curve. First remove the boot service with 18 and restore 24 CUs with 16. |
| 12 | Resume scan | `resume` | Uses the saved plan after confirmation. Omit new clocks and durations. |
| 13 | Retest one WGP | `single` | Enter an ID from 1 as `SE.SH.WGP`, for example `0.1.4`. Tests the reference and that WGP. |
| 14 | Show results | `report` | Reads the current hardware report. Also check 9 after interruption. |
| 15 | Apply best result live | `apply` | Activates the verified mask immediately. Revert with 16. |
| 16 | Restore 24 CU | `stock` | Restores 24 CUs live. Boot settings remain in effect. |
| 17 | Persist best result | `persist` | Configures the verified mask for next boot. After a combined scan use 10 first. Revert with 18. |
| 18 | Remove autotest boot service | `remove` | Removes only this project's boot service. Also use 16 for the live session. |
| 19 | Recover TT profile | `recover` | Removes a leftover temporary TT profile. Reboot if register state is uncertain. |
| 20 | Open upstream WGP editor | `editor` | Manual changes outside test logic. Move with arrows or `hjkl`, toggle with Space, review with Enter or `a`. Press `y` to confirm or `q` to quit. |
| 21 | Simulate without hardware | `demo` | Simulates a quick scan. Results apply only to the simulation. |

The stock mask must already be active for `reference`, `long` without `--best` and the start of `all`. Initial load uses the current TT profile and can reach its maximum clock. Check the sensors and profile first. The WGP search then starts at 1500 MHz by default.

`long` accepts 1–1440 minutes. For the final TT load in `all` and `undervolt`, choose 15–1440 minutes. The default is 15 minutes. Test blocks run to completion, so total time can be longer. The complete run includes individual checks and omits the redundant quick scan. No result is applied automatically.

`state.verified.json` stores the last completed full or combined result separately. `long --best` and `undervolt` require a matching test from this version. After installing a new curve run another full scan before lowering voltages again. The active report and approval commands refer to the current run.

Quick uses 1500 MHz and a 30-second final load. Full runs at least 15 minutes of final load per clock. The estimate excludes Vulkan, compilation and additional combinations. The first step must be at most 1500 MHz. Temperature limits can be lowered. TT must have safe points covering the target. The test uses the next higher point's voltage as TT does and retains thermal control. A systemd drop-in under `/run` binds the profile for TT only. The service restarts on every change. Inconsistent clock readings, lost sensors, thermal limits or known competing governors stop the test.

### Commands and limits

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

## After an interruption

1. Reboot after a freeze and inspect `./start.sh last`. It shows the phase, extra WGPs, mask, targets and latest available sample with UTC time. Under load samples are saved about every five seconds. Unknowns appear as `?`. A pending test does not prove a crash or defect.
2. Check `./start.sh report` and sensors. If clocks are uncertain after a killed process, reboot or reset TT with `./start.sh recover`.
3. Run `./start.sh resume` after investigating the cause. After confirmation an interrupted voltage baseline, reserve test or final TT load restarts from the beginning of that phase. Completed checks remain saved. Interrupted voltage search points are skipped. A failed mandatory check cannot authorize adoption. Interrupted individual WGPs are excluded as suspect. Tests never resume automatically at boot.

## Combined WGP and undervolting scan

`./start.sh sensors` shows the detected paths, readings and limits without sudo, UMR or load. See the [BC-250 sensor guide](https://elektricm.github.io/amd-bc250-docs/system/sensors/) and [k10temp documentation](https://docs.kernel.org/next/hwmon/k10temp.html).

| Driver and label | Meaning | Stop at |
| --- | --- | --- |
| k10temp / Tctl | CPU control value, may differ from Tdie | 90 °C |
| amdgpu / edge | GPU edge on PCI device 1002:13fe | 85 °C |

An independent monitor samples both channels roughly every 250 ms during tests, clock transitions, pauses and rollback. An error, changed mapping, limit violation or more than two seconds without a sample stops the test. The terminal displays temperatures, frequency and voltage during load. The report includes peaks. [Eight-core telemetry](https://github.com/higorprado/bc250-8core-telemetry-report) can give misleading per-core readings. The test uses neither these values nor a maximum across all sensors. Extra channels such as VRAM and hotspot have no separate cut-off here. A frozen kernel or a killed process can prevent software monitoring. Keep independent fan control running.

1. Try `./start.sh all --dry-run` without hardware. Then run `./start.sh sensors` and `./start.sh check`. The combined test requires an enabled TT service, compatible safe-points TOML and VDDGFX telemetry. Only a live test can verify write support.
2. Run `./start.sh all`. Both `all` and `undervolt` temporarily stop TT. The WGP scan uses the existing voltage for each frequency according to the [TT source](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) and the GPU pp_od_clk_voltage interface. TT cannot throttle while stopped. Keep other clock tools closed.
3. With the best passing mask the tool also checks intermediate points between the starting and target clock. It reduces voltage in 10 mV steps by up to 40 mV. A calculation error ends the search at that point. It retests the last passing value with 10 mV headroom up to the original voltage. These are experimental parameters. Missing telemetry or a median deviation above 8 mV or 3% frequency under load stops the run.
4. TT then checks the temporary draft under varying loads for at least 15 minutes. Its maximum frequency is that of the best WGP mask. Points below the starting frequency remain unchanged. The draft is stored at `/var/lib/bc250-cu-autotest/state.draft.toml`. Normal completion restores the original mask and governor. The test leaves the original TOML untouched.
5. Review `./start.sh report`. Only a confirmed `./start.sh accept-curve` replaces the TOML and restarts TT. The safe-point table is regenerated and may lose comments. WGP activation requires separate confirmation. After a combined scan, `apply` and `persist` require the tested curve. To revert, use `remove` if necessary, then `stock` and `./start.sh undo-curve`. Rollback checks the backup and refuses to overwrite subsequent manual changes.

## Results and recovery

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
4. Normal cancellation restores saved registers. After a freeze reboot, read `report` and use `resume`. If a killed process left a TT profile, use `recover` first and reboot if registers are uncertain. Start a new run after a system change. No tests start on boot. State is committed atomically before switching masks and before rollback.

## Applying, reverting and removing

`apply` activates the best result live. `persist` separately saves it for the next boot. Both require a completed full test at the maximum TT safe point and explicit confirmation. Neither permanently changes the governor. The service checks kernel and TOML, then sets a persistent interlock before writing. It clears after 120 seconds of successful runtime. Later crashes are outside this window. For boot trouble temporarily append `systemd.mask=bc250-cu-autotest.service` at the boot menu. Run `./start.sh remove` and `./start.sh stock`. The English upstream `editor` allows manual changes outside the test logic.

To uninstall, remove the service, use `recover` if necessary, restore 24 CUs and delete the clone. Results and backups remain in `/var/lib/bc250-cu-autotest`. Archive them before removal. If needed, use `rpm-ostree uninstall` only for packages layered for these tests and reboot.

### Updating

Finish running tests and any planned resume before changing versions. Save results you need. Run `git pull --ff-only` in the project folder. Reopen `./start.sh`, verify the version and repeat options 2 and 1.

## Validation · 01.01.2027

Beta 0.3 adds standalone modes, a complete run and interruption reporting. The manager reads temperatures directly and leaves fan control entirely independent. Updates leave installed boot profiles untouched. To remove old dependencies from an existing CU boot profile, use “remove” and optionally “persist” after a fresh full scan. Run `python3 -B -m unittest -v` and `bash test_bridge.sh /path/to/bc250-cu-live-manager.sh`. The latter checks the original file hash and simulates PCI, driver topology and UMR. Linux services, real GPU loads, power loss and boot behaviour await target verification. See the [project introduction](#english) for sources and licence.

# Deutsch

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.3

[**Anleitung**](#anleitung) · [Alle 21 Menüpunkte](#alle-21-funktionen)

Das Werkzeug sucht eine WGP-Belegung für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Eine Live-Änderung kann den Rechner vollständig blockieren.** Sichere offene Arbeiten und halte einen Rückweg bereit.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Wähle zuerst **21** für die Simulation. Prüfe vor echter Last die Sensoren mit **2** und das System mit **1**.

Mit `./start.sh reference` prüfst du die aktiven 24 CU. Mit `./start.sh all --dry-run` simulierst du den Kombitest. Prüfe vor der Last die Temperaturkanäle mit `./start.sh sensors`.

Die [Testplanung](core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.

# Betrieb und Auswertung

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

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

Beta 0.3 ergänzt getrennte Testmodi, Gesamtlauf und Abbruchprotokoll. Der Manager liest die Temperaturen direkt und lässt die Lüftersteuerung vollständig unabhängig. Ein Update ändert bereits installierte Startprofile nicht. Um alte Abhängigkeiten zu entfernen, nutze bei einem vorhandenen CU-Startprofil zuerst „remove“ und richte es bei Bedarf nach einem neuen Volltest mit „persist“ wieder ein. Lokal prüfbar mit `python3 -B -m unittest -v` und `bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh`. Der zweite Test prüft die Originaldatei gegen ihren Hash und simuliert PCI, Treibermaske und UMR. Linux-Dienste, GPU-Last, Stromausfall und Startdienst sind auf dem Ziel noch zu prüfen. Quellen und Lizenz stehen im [Projekteinstieg](#deutsch).
