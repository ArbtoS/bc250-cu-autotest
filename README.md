# English

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.52

[**User guide**](#user-guide) · [All 26 menu options](#all-26-functions)

Test CPU undervolting, WGP layout and GPU clocks for a single BC-250 running Bazzite and the TT governor. Software tests use simulated registers. Hardware validation is pending. **Live changes can freeze the machine and permanently damage hardware.** Save your work. Keep recovery access available.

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

**Before real load** · Save your work. Keep independent fan control running. During **6**, **8** and **24**, the TT governor stops temporarily and cannot throttle. If the machine freezes, temperature monitoring may also stop. **Never confirm `STOCK` with a custom CPU undervolt.** Stop if unsure.

<details>
<summary>Prerequisites and missing packages</summary>

Use Python 3.11+, Bash, systemd, one AMDGPU render node on PCI device 1002:13fe on bus 01, UMR, libdrm, Mesa with RadeonSI, EGL and Vulkan, an active TT service and effective cooling. Check cooling locally and close GPU applications. The first check downloads three SHA-256 verified scripts, saves the TOML under `/var/lib/bc250-cu-autotest` and reads registers. The application leaves the kernel, BIOS, Secure Boot, TPM and IOMMU alone.

On Bazzite review missing packages and the proposed transaction before layering packages. Possible host packages follow.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Reboot only after successful staging and repeat the check. Stop if packages are unavailable, UMR is blocked, the governor differs or sensor data is unreliable. Package availability on the target image is unconfirmed. Keep security features enabled. The scan requires Secure Boot and an identity group. Detected boot profiles from this project or the original manager block testing. Check any other local startup scripts separately.

If `sudo` prompts for your password, enter it even though no characters appear. Check the TT maximum clock, voltage reading and list of extra WGPs. A successful read does not verify writes.

The [planner](core.py) ranks by CU count, then clock. The [Linux adapter](linux.py) uses a temporary TT profile. The [load probe](load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

</details>

- **2 – Temperatures**. Verify plausible CPU (`Tctl`) and GPU (`edge`) readings. Stop if missing. Single tests stop at 80 °C CPU or 75 °C GPU.
- **1 – System check**. Resolve errors first. With custom CPU undervolting, look for “CPU profile detected” and `Backup SHA256 OK`.
- **3 – Reference** starts real load after confirmation with `YES` (German `JA`). Check for `PASS` with **14**. Investigate any other result first.
- **24 – Complete run** tests CPU undervolting, extra CUs, GPU clocks and combined load. **8** runs GPU tests only. **23** is optional CPU overclocking.
- **14 – Results**. Use **25** to run a passing combined profile under supervision until `Ctrl+C`. Installation is never automatic.

## After an interruption

Press `Ctrl+C` and wait for restoration. Reboot after a freeze or unverified rollback. After a reboot, reopen the menu with `./start.sh`.

Read **9** and **14**. Resolve the cause of a crash lock first. Use **19**, **18**, **16** and **11** as needed. **26** archives prior approvals and clears the lock after confirmation. Retest afterwards. **12** resumes eligible unlocked GPU tests.

<details>
<summary>Recovery and interrupted tests</summary>

1. Reboot after a freeze and inspect **9**. It shows the phase, extra WGPs, mask, targets and latest available sample with UTC time. Under load samples are saved about every five seconds. Unknowns appear as `?`. A pending test does not prove a crash or defect.
2. Check **14** and sensors. If clocks are uncertain after a killed process, reboot or reset TT with **19**.
3. For an unlocked, resumable GPU run, use **12** after investigating the cause. After confirmation an interrupted voltage baseline, reserve test or final TT load restarts from the beginning of that phase. Completed checks remain saved. Interrupted voltage search points are skipped. A failed mandatory check cannot authorize adoption. Interrupted individual WGPs are excluded as suspect. Tests never resume automatically at boot.

</details>

<a name="all-21-functions"></a>

## All 26 functions

<details>
<summary>Show options 1 to 26</summary>

| No. | Menu | Input and effect |
| --- | --- | --- |
| 1 | Check system | Detects initial settings and backs up supported profiles without applying load or changing clocks. |
| 2 | Show temperature channels | Shows sensor paths, readings and limits without load or root privileges. |
| 3 | 24-CU reference at 1500 MHz | Test the active 24 CUs for at least 60 seconds. |
| 4 | Quick scan | Tests individual WGPs and combinations at 1500 MHz with a 30-second final load. |
| 5 | Automatic full scan | Test WGPs with TT defaults and 15 minutes of final load per step. |
| 6 | Undervolt verified mask only | Uses a verified mask from 5 or 8. Enter minutes. Inspect the draft with 14 before installation. |
| 7 | Endurance test | Choose `1` for active 24 CUs or `2` for the verified mask, then enter minutes. |
| 8 | GPU scan with undervolting | Tests reference, WGPs, combinations, voltage and TT endurance. Enter minutes. |
| 9 | Show last interruption | Shows the last attempt and readings. Investigate before resuming. |
| 10 | Install tested TT draft | Install the GPU draft with a dedicated monitoring service. Undo with 11. |
| 11 | Restore previous TT curve | Restores the backed-up TT curve. First remove the boot service with 18 and restore 24 CUs with 16. |
| 12 | Resume scan | Uses the saved plan after confirmation. Omit new clocks and durations. |
| 13 | Retest one WGP | Enter an ID from 1 as `SE.SH.WGP`, for example `0.1.4`. Tests the reference and that WGP. |
| 14 | Show results | Reads the current hardware report. Also check 9 after interruption. |
| 15 | Apply best result live | Use a monitored GPU mask for this session. End with 16. |
| 16 | Restore 24 CU | Restores 24 CUs live. Boot settings remain in effect. |
| 17 | Persist best result | Configures the verified mask for next boot. After GPU scan 8 use 10 first. Revert with 18. |
| 18 | Remove autotest boot service | Removes only this project's boot service. Also use 16 for the live session. |
| 19 | Recover TT profile | Removes a leftover temporary TT profile. Reboot if register state is uncertain. |
| 20 | Open upstream WGP editor | Manual changes outside test logic. Move with arrows or `hjkl`, toggle with Space, review with Enter or `a`. Press `y` to confirm or `q` to quit. |
| 21 | Simulate without hardware | Simulates a quick scan. Results apply only to the simulation. |
| 22 | Test CPU undervolting | Reduce the CPU curve at 3500 MHz. If too warm, step down to 3200 MHz. |
| 23 | Test CPU overclock with undervolting | Optional CPU OC only after verified undervolting. |
| 24 | Complete run with CPU UV, CU, GPU clocks and mixed load | Optimize CPU first, then GPU and mixed load. No CPU OC. |
| 25 | Use verified profile until Ctrl+C | Temporarily use the last compatible profile. Restore with Ctrl+C. |
| 26 | Review and acknowledge crash lock | Inspect the lock. Acknowledge only after investigation, then retest. |

Each WGP contains two compute units (CUs). The mask selects active WGPs. TT means the Cyan Skillfish TT governor.

</details>

<details>
<summary>CPU undervolting, thermal headroom and combined validation</summary>

**Requirements.** Options 22–25 require `/usr/bin/stress-ng` with `--verify`. On Bazzite, review the transaction proposed by `rpm-ostree install stress-ng` before proceeding. Reboot and check **1**. The first CPU access downloads ten SHA-256-verified Python modules from [bc250-collective](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951). Resolve blocked PCI access, competing SMU controllers or missing sensors before testing. Keep protections enabled.

1. **Baseline** · Compatible extra CUs are temporarily reset. Initial load uses 24 CUs with a GPU cap of 1500 MHz. The manager uses [TT default points](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/default-config.toml) within 1000–2000 MHz, including 800 mV at 1500 MHz from the next higher point. Custom clock and voltage points are excluded from the baseline. The original TOML is backed up. BIOS, CPU core count and fan control remain unchanged.
2. **CPU profile and backup** · Option **1** detects supported 3500 MHz profiles using a successful systemd invocation of `bc250-apply` or `bc250_apply.py` during this boot. Check the service, file and scale. Confirm the test with `YES`. Without a verified profile, `STOCK` is for an unmodified CPU only. Stop for custom scripts, ambiguous profiles or manual changes. Instantaneous voltage does not identify the curve.

   Before changes, the manager verifies files under `/var/lib/bc250-cu-autotest/Sicherungen/`. The backup covers TT, any detected CPU configuration, Linux clock limits, governor names and GPU registers. Unchanged backups are reused. After testing or `Ctrl+C`, the manager restores its changes and compares files, CPUFreq settings and registers. The SMU does not expose direct readback of scale. After a hard lock reboot and inspect **9**. Saved tuning values are never blindly replayed at startup.
3. **CPU undervolting** · Start at 3500 MHz and scale 0. Scale decreases by two units per step to the [developer’s 1000 mV example](https://github.com/bc250-collective/bc250_smu_oc#undervolting), then by one unit down to a limit of −50. [950 mV](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/bc250_limits.py) is the lowest target accepted by the tool. Stability depends on the chip. The search ends when the highest reported VID during a 30-second step, excluding the first two seconds, is at most 950 mV. A reference already at or below target or three steps without a new low stop the test without approval.
   - **minimum** shows the last passing search step. **daily** shows the result after at least 15 minutes with two scale units of margin. It can exceed the search target. For UV alone it must stay below the reference.
   - **On a UV verification failure**, the manager moves two scale units toward stock from the last passing step. If the margin or UV endurance check fails first, it backs off two units from that setting. It verifies a higher load VID and restarts the 15-minute test. A second error, insufficient margin, sensor failure or kernel fault stops the run. A frozen system cannot adjust voltage. OC is skipped if the search target was missed. Reported VID and active core clocks are checked. Measured VID at or above 1250 mV stops the test. This provides no electrical voltage clamp.
4. **Temperature** · Both sensors stay active. At 78 °C CPU or an early critical rise during CPU-only load, the workload stops early. After cooling, 3400, 3300 and 3200 MHz are tried only if supported by [CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html). Each step restarts from scale 0. Original Linux caps are restored. No target below 3200 MHz is allowed. Idle clocks can be lower. Missing support, inconsistent readings or actual limit violations stop the run.
5. **Option 24** · The verified CPU undervolt stays active. At 1500 MHz, the program tests 24 CUs, individual WGPs and a progressively larger group. Higher GPU stages only use passing units. A failing higher reference falls back to a passing stage. Three consecutive verification errors stop the run. Where possible, the manager retests 50 MHz below the best mask’s peak clock, then tests GPU undervolting and at least 15 minutes of concurrent CPU and GPU load. A failed mixed test blocks combined approval.
6. **Headroom** · Single tests stop at CPU 80 °C or GPU 75 °C. Mixed and monitored operation stop at 85 and 80 °C respectively. Before stages requiring cooldown, both readings must stay below 75 and 70 °C for five seconds. The cooldown timeout is 180 seconds. Margins track custom limits. A rapid temperature rise can stop the load sooner.
7. **Option 23 only** · Optional CPU overclocking in 25 MHz steps up to 3600 MHz following a verified voltage reduction. Insufficient headroom skips OC. The daily clock is one step below the best OC result, bounded by the successful baseline.

<details>
<summary>Beta 0.52 · How the complete run selects a gaming profile</summary>

**Choose 24.** Allow several hours. Remaining time estimates planned load phases. Cooldowns, additional masks, Vulkan verification and retries can extend the run.

1. Before CPU endurance testing, three cycles alternate two seconds at rest with six seconds of verified load. Limited CPU headroom lowers the GPU-only stop threshold by up to 3 °C. Both sensors remain active. Fan control stays independent.
2. **CU expansion** starts at 24 CUs. Each extra WGP adds two CUs. Only passing units enter the group. Smaller passing masks also compete. Each candidate needs its own endurance test. Control runs check individual WGP contributions.
3. A synthetic offscreen OpenGL test renders 1920 × 1080 frames with CPU pixel checks. Long stages use up to three sampling windows. The reference uses 24 CUs at 1500 MHz with the same CPU setting. FPS describe this shader. Game performance and power consumption can differ. Within 2 %, or up to 5 % with noise or limited thermal headroom, prefer more thermal margin. Remaining ties favor lower clocks and then fewer CUs.
4. With at most 8 K of mixed-load headroom or a gap of at most 5 % to the next lower proven stage, the manager cross-checks that stage with the same mask if it passed endurance and has a verified curve point. Dynamic TT and mixed tests each run for at least 15 minutes. Any failure blocks combined approval.
5. The summary shows initial settings, the recommendation, synthetic performance change, GPU test temperature differences and margins. Initial TT frequency is the configured ceiling. **YES** runs the verified profile until Ctrl+C. Enter returns to the menu. **14** shows details. **25** rechecks the profile for later use.

**History and restart.** Local `history-*.json` files retain failed points by BIOS, PCI ID and factory mask. After investigation, **26** records an unfinished test point as suspect. Automatic runs also avoid more aggressive variants. An entry does not prove a hardware defect. Hard freezes cannot trigger automatic recovery. Comparable runs with the same profile, system and version show changes. Check ambient temperature and cooling if peaks rise by 5 °C or more.

For approved persistent GPU profiles installed with this version, the first 60 seconds of service startup check sensors, kernel and any applied CU mask. **14** shows the last startup status. After reboot, **25** adds a one-minute GPU load check for combined profiles. Boot IDs cannot distinguish warm and cold starts. CPU tuning never starts automatically at boot. Previously installed services remain unchanged.

</details>

**Results.** Under `/var/lib/bc250-cu-autotest`, `cpu-last.json` records the run and `processor.json` holds CPU approval. **25** rechecks the match and includes the GPU draft for a passed combined run. Use `Ctrl+C` to restore. No CPU autostart. Use **8** for independent GPU adoption. After a combined run crashes, investigate before unlocking and restarting.

</details>

<details>
<summary>Duration, clocks and verified masks</summary>

All tests start at 24 CUs, 1500 MHz GPU and 3500 MHz CPU. A known CPU undervolt is temporarily reset. The search follows a passing reference.

**7** accepts 1–1440 minutes. For the final TT load in **8** and **6**, choose 15–1440 minutes. The default is 15 minutes. Test blocks run to completion, so total time can be longer. The complete run includes individual checks and omits the redundant quick scan. No result is applied automatically.

`state.verified.json` stores the last completed full or combined result separately. **7** (choice 2) and **6** require a matching test from this version. After installing a new curve run another full scan before lowering voltages again. Option 24 uses separate approval. The active GPU report refers to the current run.

Quick uses 1500 MHz and a 30-second final load. Full runs at least 15 minutes of final load per clock. The estimate excludes Vulkan, compilation and additional combinations. The first step must be 1500 MHz. Temperature limits can be lowered. The temporary TT curve contains standard points up to the target. The test uses the next higher point's voltage as TT does and retains thermal control. A systemd drop-in under `/run` binds the profile for TT only. The service restarts on every change. Inconsistent clock readings, lost sensors, thermal limits or known competing governors stop the test.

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
2. Run **8**. Both **8** and **6** temporarily stop TT. The WGP scan uses the standard voltage for each frequency according to the [TT source](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) and the GPU pp_od_clk_voltage interface. TT cannot throttle while stopped. Keep other clock tools closed.
3. With the best passing mask the tool also checks intermediate points between the starting and target clock. It reduces voltage in 5 mV steps by up to 40 mV. A calculation error ends the search at that point. It retests the last passing value with 10 mV headroom up to the original voltage. These are experimental parameters. The search at this clock ends when the measured median voltage stops falling. Added headroom must also be measurable. Missing or faulty VDDGFX readings and any single sample more than 8 mV above target stop the run. Transitions between test points temporarily use the higher maximum. At target load the 8 mV tolerance applies in both directions. Median clock must reach at least 97% of target. Monitoring polls roughly every 250 ms and can miss shorter spikes.
4. TT then checks the temporary draft under varying loads for at least 15 minutes. Its maximum frequency is that of the best WGP mask. Points below the starting frequency use TT defaults. The draft is stored at `/var/lib/bc250-cu-autotest/state.draft.toml`. Normal completion restores the original mask and governor. The test leaves the original TOML untouched.
5. Review **14**. For a standalone GPU run, only a confirmed **10** replaces the TOML and restarts TT. The safe-point table is regenerated and may lose comments. WGP activation requires separate confirmation. After a combined scan, **15** and **17** require the tested curve. To revert, use **18** if necessary, then **16** and **11**. Rollback checks the backup and refuses to overwrite subsequent manual changes.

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
3. PASS covers only the tested load. FAIL indicates a verification failure. SUSPECT includes inconclusive throughput and interrupted attempts. TIMEOUT, CRASH and THERMAL stop the run. UNTESTED means no test. No result proves a physical defect. Missing power and voltage values may be null.
4. Normal cancellation restores saved registers. After a freeze reboot and check **9**. If a killed process left a TT profile, use **19** first and reboot if registers are uncertain. Start a new run after a system change. No tests start on boot. State is committed atomically before switching masks and before rollback.

</details>

<details>
<summary>Apply, revert and uninstall</summary>

**15** activates the best result live. **17** separately saves it for the next boot. Both require a completed full test at the maximum TT safe point and explicit confirmation. Neither permanently changes the governor. The service checks kernel and TOML, then sets a persistent interlock before writing. The boot marker stays until orderly shutdown. The dedicated monitors attempt to restore the stock mask or the backed-up, unmodified TT configuration on a detected failure. For boot trouble temporarily append `systemd.mask=bc250-cu-autotest.service` at the boot menu. Run **18** and **16**. **10** installs `bc250-autotest-curve.service` and **15** starts `bc250-autotest-live` for this session. Undo these profiles with **18**, **16** and **11** before further tests. The English upstream **20** allows manual changes outside the test logic.

To uninstall, use **18**, **16** and **11** for an installed curve, use **19** if necessary, restore 24 CUs and delete the clone. Results and backups remain in `/var/lib/bc250-cu-autotest`. Archive them before removal. If needed, use `rpm-ostree uninstall` only for packages layered for these tests and reboot.

</details>

<details>
<summary>Updates and validation</summary>

Finish running tests and any planned resume before changing versions. Save results you need. Run `git pull --ff-only` in the project folder. Reopen `./start.sh`, verify the version and repeat options 2 and 1.

## Validation · 02.01.2027

**Beta 0.52** · GPU tests are capped at 2000 MHz. Voltage tuning uses 5 mV steps. Vulkan and OpenGL provide synthetic comparisons. In-game frame rates can differ. On Ctrl+C the manager waits for load processes to exit. A stop blocks delayed CPU load. Temperature monitoring remains active during GPU and TT rollback. Linux CPU clock limits are restored even if the VID read fails. If a CPU curve write fails, the lower clock cap stays in place. Failed sensors cannot provide temperature evidence. Check **9** after a lock. A frozen system can prevent rollback.

Option **10** enables `bc250-autotest-recover.service` before writing the curve. TT requires this service at every start. It checks the backup and restores only an unchanged manager draft after an interrupted installation. If the check fails, TT cannot start. Avoid load and check the backup. **11** removes protection services after verified rollback.

**After updating** · Existing services retain their installed code. To get the new protections, remove them as documented and reinstall using fresh test results. Profile detection and backup verification remain active. Direct commands still run once. Beta 0.4 reports remain readable. Resuming or applying results requires the same program version as the test. The manager reads temperatures directly and leaves fan control entirely independent. Updates leave installed boot profiles untouched. To remove old dependencies from an existing CU boot profile, use **18** and optionally **17** after a fresh full scan. Run `python3 -B -m unittest -v` and `bash test_bridge.sh /path/to/bc250-cu-live-manager.sh`. The latter checks the original file hash and simulates PCI, driver topology and UMR. Linux services, real GPU loads, power loss and boot behaviour await target verification. See the [project introduction](#english) for sources and licence.

</details>

<details>
<summary>Optional · Commands and language</summary>

The menu uses the terminal language (`LANG`). Values starting with `de` select German, all others select English. Use `--lang de` or `--lang en` only to override the language for one run. The upstream editor always uses English.

Append the command to `./start.sh`. For option 13 with a WGP ID use `./start.sh single 0.1.4`. Option **8** also accepts `tune`.

`./start.sh suite --dry-run`

1 `check` · 2 `sensors` · 3 `reference` · 4 `quick` · 5 `full` · 6 `undervolt` · 7 `long` · 8 `all` · 9 `last` · 10 `accept-curve` · 11 `undo-curve` · 12 `resume` · 13 `single` · 14 `report` · 15 `apply` · 16 `stock` · 17 `persist` · 18 `remove` · 19 `recover` · 20 `editor` · 21 `demo` · 22 `cpu-uv` · 23 `cpu-oc` · 24 `suite` · 25 `cpu-live` · 26 `unlock`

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

Use `--clocks` with `quick`, `single`, `full` and `all`. List increasing MHz values without spaces or duplicates, starting at 1500 MHz and ending at most at 2000 MHz within the TT profile. `--cpu` (1–90 °C) and `--gpu` (1–85 °C) set integer stop thresholds. The example lowers both. See `./start.sh --help` for options.

</details>

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for register routing, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

Thanks to mrfrakes and the contributors to [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) for SMU access and to the team behind [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The external manager has no explicit licence in the reviewed tree. It is fetched separately. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.

# Deutsch

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.52

[**Anleitung**](#anleitung) · [Alle 26 Menüpunkte](#alle-26-funktionen)

Das Werkzeug prüft CPU-Undervolting, WGP-Belegung und GPU-Takt für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Live-Änderungen können den Rechner blockieren und Hardware dauerhaft beschädigen.** Sichere offene Arbeiten und halte einen Rückweg bereit.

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

**Vor echter Last** · Sichere offene Arbeiten. Lass die unabhängige Lüftersteuerung laufen. Bei **6**, **8** und **24** stoppt der TT-Governor zeitweise und kann dann nicht drosseln. Bei einem Systemstillstand kann auch die Temperaturüberwachung ausfallen. **Bei bestehendem CPU-UV niemals `STOCK` bestätigen.** Bei unbekanntem Profil abbrechen.

<details>
<summary>Voraussetzungen und fehlende Pakete</summary>

Vorausgesetzt sind Python ab 3.11, Bash, systemd, ein einzelner AMDGPU-Renderknoten am PCI-Gerät 1002:13fe auf Bus 01, UMR, libdrm, Mesa mit RadeonSI, EGL und Vulkan, ein aktiver TT-Dienst und eine funktionierende Kühlung. Prüfe die Kühlung vor Ort. Schließe GPU-Anwendungen. Der erste Systemcheck lädt drei per SHA-256 geprüfte Skripte und sichert die TOML unter `/var/lib/bc250-cu-autotest`. Die Register werden dabei gelesen. Das Programm ändert weder Kernel, BIOS, Secure Boot, TPM noch IOMMU.

Wenn auf Bazzite Werkzeuge fehlen, prüfe die fehlenden Pakete und die vorgeschlagene Transaktion. Für die Systemschicht kommen folgende Pakete infrage.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Nur bei erfolgreicher Vormerkung neu starten und erneut prüfen. Bei fehlenden Paketen, blockiertem UMR, abweichendem Governor oder falschen Sensordaten anhalten. Die Verfügbarkeit der Pakete im Zielimage ist offen. Keine Schutzfunktion abschalten. Der Test verlangt Secure Boot und eine Identity-Gruppe. Erkannte Startprofile des Originalmanagers oder dieses Projekts sperren Tests. Prüfe andere lokale Startskripte separat.

Bei einer `sudo`-Abfrage gib dein Benutzerpasswort ein. Dabei erscheinen normalerweise keine Zeichen. Prüfe den TT-Höchsttakt, die Spannungsanzeige und die Liste der zusätzlichen WGPs. Ein erfolgreicher Lesetest bestätigt noch keinen Schreibzugriff.

Die [Testplanung](core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

</details>

- **2 – Temperaturen** prüfen. CPU (`Tctl`) und GPU (`edge`) müssen plausible Werte liefern. Bei fehlenden Werten aufhören. Einzeltests stoppen bei 80 °C CPU oder 75 °C GPU.
- **1 – System** prüfen. Bei Fehlern anhalten. Bei eigenem CPU-UV müssen „CPU-Profil erkannt“ und `Backup SHA256 OK` erscheinen.
- **3 – Referenz** startet echte Last nach Bestätigung mit `JA` (englisch `YES`). Prüfe mit **14**, ob `PASS` angezeigt wird. Andernfalls zuerst die Ursache klären.
- **24 – Gesamtlauf** prüft CPU-UV, zusätzliche CU, GPU-Takt und die gemeinsame Last. **8** ist der reine GPU-Lauf. **23** testet CPU-OC nur auf ausdrückliche Auswahl.
- **14 – Ergebnisse** prüfen. Ein bestandenes Kombiprofil lässt sich mit **25** bis `Strg+C` überwacht nutzen. Es wird nicht automatisch installiert.

## Nach einer Unterbrechung

Drücke `Strg+C` und warte die Rückstellung ab. Bei Stillstand oder ungeprüfter Rückstellung neu starten. Öffne das Menü nach einem Neustart mit `./start.sh`.

**9** und **14** lesen. Bei Absturzsperre erst die Ursache klären, nach Bedarf **19**, **18**, **16** und **11** verwenden. **26** archiviert alte Freigaben und hebt die Sperre nach Bestätigung auf. Danach neu testen. **12** ist für fortsetzbare GPU-Tests ohne Sperre vorgesehen.

<details>
<summary>Wiederherstellung und unterbrochene Prüfschritte</summary>

1. Starte nach einem Stillstand neu und prüfe **9**. Die Anzeige enthält Phase, zusätzliche WGPs, Maske, Sollwerte und die letzte verfügbare Messung mit UTC-Zeit. Die Lastmessung wird etwa alle fünf Sekunden gespeichert. Unbekannte Werte erscheinen als `?`. Ein offener Versuch beweist keinen Absturz und keinen Defekt.
2. Prüfe **14** und die Sensoren. Bei unklarer Taktlage nach einem Prozessabbruch zuerst neu starten oder TT mit **19** zurücksetzen.
3. Nur bei einem fortsetzbaren GPU-Lauf ohne Sperre gilt Folgendes. Starte **12** erst nach Klärung der Ursache. Nach Bestätigung wird eine unterbrochene Spannungsreferenz, Reserveprüfung oder TT-Abschlusslast jeweils vollständig wiederholt. Zuvor abgeschlossene Prüfpunkte bleiben erhalten. Ein unterbrochener Spannungssuchpunkt wird ausgelassen. Ein tatsächlich fehlgeschlagener Pflichtversuch erhält keine Freigabe. Unterbrochene Einzel-WGPs werden als verdächtig ausgeschlossen. Der Test startet niemals automatisch beim Booten.

</details>

<a name="alle-21-funktionen"></a>

## Alle 26 Funktionen

<details>
<summary>Menüpunkte 1 bis 26 anzeigen</summary>

| Nr. | Menü | Bedienung und Wirkung |
| --- | --- | --- |
| 1 | System prüfen | Erkennt die Ausgangswerte und sichert unterstützte Profile ohne Testlast oder Änderung der Takte. |
| 2 | Temperaturkanäle anzeigen | Zeigt Sensorpfade, Messwerte und Grenzen ohne Last oder Root-Rechte. |
| 3 | 24-CU-Referenz bei 1500 MHz | 24 aktive CU mindestens 60 Sekunden prüfen. |
| 4 | Schnelltest | Prüft einzelne WGPs und Kombinationen bei 1500 MHz mit 30 Sekunden Abschlusslast. |
| 5 | Automatischer Volltest | Prüft WGPs mit TT-Standardwerten und 15 Minuten Dauerlast je Stufe. |
| 6 | Nur Undervolting mit geprüfter Maske | Verwendet die geprüfte Maske aus 5 oder 8. Minuten eingeben. Entwurf vor der Übernahme mit 14 prüfen. |
| 7 | Langzeittest | `1` für aktive 24 CU oder `2` für die geprüfte Maske wählen, dann Minuten eingeben. |
| 8 | GPU-Gesamtlauf mit Undervolting | Prüft Referenz, WGPs, Kombinationen, Spannung und TT-Dauerlast. Minuten eingeben. |
| 9 | Letzten Abbruch anzeigen | Zeigt letzten Versuch und Messwerte. Vor dem Fortsetzen Ursache prüfen. |
| 10 | Geprüften TT-Entwurf übernehmen | GPU-Entwurf mit eigenem Überwachungsdienst installieren. Rückweg über 11. |
| 11 | Vorherige TT-Kurve wiederherstellen | Stellt die gesicherte TT-Kurve wieder her. Zuerst eigene Startautomatik mit 18 entfernen und mit 16 auf 24 CU gehen. |
| 12 | Test fortsetzen | Verwendet nach Bestätigung den gespeicherten Testplan. Keine neuen Takte oder Zeiten eingeben. |
| 13 | Ein WGP erneut testen | Kennung aus 1 als `SE.SH.WGP` eingeben, etwa `0.1.4`. Prüft Referenz und dieses WGP. |
| 14 | Ergebnisse anzeigen | Liest den aktuellen echten Bericht. Bei Abbruch zusätzlich 9 prüfen. |
| 15 | Bestes Ergebnis live anwenden | Überwachte GPU-Maske für die Sitzung. Mit 16 beenden. |
| 16 | 24 CU wiederherstellen | Stellt live 24 CU her. Eine Startautomatik bleibt bestehen. |
| 17 | Bestes Ergebnis für den Start speichern | Richtet die geprüfte Maske für den nächsten Start ein. Nach GPU-Lauf 8 zuerst 10. Rückweg über 18. |
| 18 | Eigene Startautomatik entfernen | Entfernt nur den eigenen Startdienst. Für die laufende Sitzung zusätzlich 16 wählen. |
| 19 | Temporäres TT-Profil entfernen | Entfernt ein verbliebenes temporäres TT-Profil. Bei unklarer Registerlage neu starten. |
| 20 | Originalen WGP-Editor öffnen | Manueller Eingriff außerhalb der Testlogik. Pfeile oder `hjkl` bewegen, Leertaste schaltet um, Enter oder `a` zeigt die Auswahl zur Prüfung. `y` bestätigt, `q` beendet. |
| 21 | Simulation ohne Hardware | Simuliert den Schnelltest. Das Ergebnis gilt nur für die Simulation. |
| 22 | CPU-Undervolting testen | CPU-Kurve bei 3500 MHz absenken. Bei zu wenig Reserve schrittweise bis 3200 MHz. |
| 23 | CPU-Takt mit Undervolting testen | Optionales CPU-OC nur nach geprüftem UV. |
| 24 | Gesamtlauf mit CPU-UV, CU, GPU-Takt und Mischlast | CPU zuerst optimieren, dann GPU und Mischlast. Kein CPU-OC. |
| 25 | Geprüftes Profil bis Strg+C verwenden | Letztes passendes Profil vorübergehend nutzen. Mit Strg+C zurückstellen. |
| 26 | Absturzsperre prüfen und quittieren | Sperrgrund prüfen. Erst nach Klärung quittieren und neu testen. |

Ein WGP umfasst zwei Compute Units (CU). Die Maske legt die aktiven WGPs fest. TT ist der Cyan Skillfish TT-Governor.

</details>

<details>
<summary>CPU-UV, thermische Reserve und gemeinsamer Test</summary>

**Voraussetzungen.** Für 22 bis 25 wird `/usr/bin/stress-ng` mit `--verify` benötigt. Prüfe auf Bazzite die von `rpm-ostree install stress-ng` vorgeschlagene Änderung, bevor du sie übernimmst. Nach dem Neustart mit **1** prüfen. Der erste CPU-Zugriff lädt zehn SHA-256-geprüfte Python-Module von [bc250-collective](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951). Blockierte PCI-Zugriffe, fremde SMU-Regler oder fehlende Sensoren zuerst klären. Keine Schutzfunktionen abschalten.

1. **Ausgangszustand** · Kompatible zusätzliche CU werden vorübergehend zurückgesetzt. Die erste Last läuft mit 24 CU und 1500 MHz GPU-Obergrenze. Der Manager verwendet [TT-Standardstützpunkte](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/default-config.toml) im Bereich 1000 bis 2000 MHz. Bei 1500 MHz gelten 800 mV gemäß nächsthöherem Stützpunkt. Eigene Takt- und Spannungspunkte sind keine Testbasis. Die bestehende TOML wird gesichert. BIOS, CPU-Kernzahl und Lüftersteuerung bleiben unverändert.
2. **CPU-Profil und Sicherung** · Menü **1** erkennt ein unterstütztes 3500-MHz-Profil über einen erfolgreichen systemd-Start von `bc250-apply` oder `bc250_apply.py` im aktuellen Boot. Der Manager zeigt Dienst, Datei und Scale an. Für den Test genügt danach `JA`. Ohne Profilnachweis ist `STOCK` ausschließlich für eine tatsächlich unveränderte CPU vorgesehen. Bei einem eigenen Skript, mehreren möglichen Profilen oder manuellen Änderungen abbrechen. Die momentane Spannung verrät den Kurvenwert nicht.

   Vor der ersten Änderung prüft das Programm die Dateien unter `/var/lib/bc250-cu-autotest/Sicherungen/`. Gesichert werden TT-Datei, erkannte CPU-Konfiguration, Linux-Taktgrenzen, Governor-Namen und GPU-Register. Unveränderte Sicherungen werden wiederverwendet. Nach Testende oder `Strg+C` stellt der Manager die selbst geänderten Werte zurück und vergleicht Dateien, CPUFreq-Einstellungen und Register. Die SMU erlaubt kein direktes Zurücklesen des Scale-Werts. Nach einem harten Stillstand zuerst neu starten und **9** prüfen. Es werden keine gesicherten Tuningwerte blind beim Start eingespielt.
3. **CPU-UV** · Start bei 3500 MHz und Scale 0. Bis zum [1000-mV-Beispiel des Entwicklers](https://github.com/bc250-collective/bc250_smu_oc#undervolting) sinkt Scale in Zweierschritten, danach in Einzelschritten bis höchstens −50. [950 mV](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/bc250_limits.py) ist die unterste Zielvorgabe des Werkzeugs. Ob sie stabil ist, hängt vom Chip ab. Sie endet, sobald die höchste gemeldete VID einer 30-Sekunden-Stufe nach den ersten zwei Sekunden bei höchstens 950 mV liegt. Liegt schon die Referenz dort oder sinkt der bisherige Bestwert drei Stufen lang nicht, stoppt der Test ohne Freigabe.
   - **minimum** zeigt die letzte bestandene Suchstufe. **daily** zeigt das Ergebnis nach mindestens 15 Minuten mit zwei Scale-Einheiten Reserve. Es darf über dem Suchziel liegen. Bei reinem UV muss es unter der Referenz bleiben.
   - **Bei einem UV-Rechenfehler** geht der Manager von der letzten bestandenen Stufe zwei Scale-Einheiten Richtung Standard. Scheitert erst die Reserve- oder UV-Langprüfung, geht er von dieser Stufe zwei Einheiten zurück. Er prüft die höhere Last-VID und startet den 15-Minuten-Test neu. Bei erneutem Fehler, fehlender Reserve oder einem Sensor- oder Kernelproblem bricht er ab. Bei einem Systemstillstand kann das Skript keine Spannung mehr ändern. Ohne erreichtes Suchziel entfällt OC. Der Manager prüft die gemeldete VID und den Takt der aktiven Kerne. Ab 1250 mV gemessener VID bricht er ab. Das ist keine elektrische Spannungsbegrenzung.
4. **Temperatur** · Beide Sensoren bleiben aktiv. Bei 78 °C CPU oder frühem kritischem Anstieg während reiner CPU-Last endet die Last vorzeitig. Nach Abkühlung werden 3400, 3300 und 3200 MHz nur bei passender [CPUFreq-Unterstützung](https://docs.kernel.org/admin-guide/pm/cpufreq.html) versucht. Pro Stufe beginnt die Suche wieder bei Scale 0. Die bisherigen Linux-Obergrenzen werden zurückgeschrieben. Unter 3200 MHz gibt es kein Testziel. Der Leerlauftakt darf niedriger sein. Fehlende Stufen, unpassende Messwerte und echte Grenzverletzungen führen zum Stopp.
5. **Menü 24** · Das geprüfte CPU-UV bleibt aktiv. Bei 1500 MHz prüft das Programm erst 24 CU, dann einzelne WGPs und die wachsende Gruppe. Höhere GPU-Stufen verwenden nur bestandene Einheiten. Bei einem Fehler der höheren Referenz geht es auf die bestandene Stufe zurück. Ab drei aufeinanderfolgenden Rechenfehlern endet der Lauf. Der Manager prüft nach Möglichkeit 50 MHz unter dem höchsten Takt der besten Maske erneut, danach GPU-UV und schließlich mindestens 15 Minuten CPU- und GPU-Last zusammen. Bei einer fehlgeschlagenen Mischlast gibt es keine Kombifreigabe.
6. **Temperaturreserve** · Einzeltests stoppen bei 80 °C CPU oder 75 °C GPU, Mischlast und Überwachung bei 85 bzw. 80 °C. Vor Stufenwechseln mit Abkühlpause müssen beide Kanäle fünf Sekunden unter 75 bzw. 70 °C bleiben. Nach 180 Sekunden endet das Warten mit Abbruch. Die Abstände gelten relativ zu den eingestellten Grenzen. Bei schnellem Anstieg kann die Last früher enden.
7. **Nur Menü 23** · Optionaler CPU-OC-Versuch in 25-MHz-Schritten bis 3600 MHz nach bestätigter Spannungsabsenkung. Die niedrigste bestandene Kurvenstufe erhält Reserve. Bei unzureichender Reserve entfällt OC. Die Alltagseinstellung bleibt eine Stufe unter dem besten OC-Ergebnis, mindestens beim Ausgangstakt der erfolgreichen Reihe.

<details>
<summary>Beta 0.52 · Wie der Gesamtlauf das Gaming-Profil auswählt</summary>

**Menü 24 genügt.** Plane mehrere Stunden ein. Die Restzeit ist eine Schätzung für die noch geplanten Lastphasen. Abkühlpausen, zusätzliche Masken, Vulkan-Prüfungen und Wiederholungen können den Lauf verlängern.

1. Vor dem CPU-Langtest wechseln dreimal zwei Sekunden Pause mit sechs Sekunden verifizierter Last. Bei wenig CPU-Reserve sinkt die GPU-Stoppgrenze im separaten GPU-Test um bis zu 3 °C. Beide Sensoren bleiben aktiv. Der Manager verändert die Lüftersteuerung nicht.
2. **CU-Erweiterung** beginnt bei 24 CU. Ein zusätzliches WGP entspricht zwei CU. Nur bestandene Einheiten kommen in die Gruppe. Der Manager vergleicht auch kleinere bestandene Masken. Für die Auswahl braucht jede Maske einen eigenen Langtest. Gegenproben prüfen den Beitrag der einzelnen WGPs.
3. Der synthetische OpenGL-Test zeichnet 1920 × 1080 Pixel ohne Fenster und vergleicht Stichproben mit der CPU. Lange Stufen verwenden bis zu drei Messfenster. Verglichen wird mit 24 CU bei 1500 MHz unter der gleichen CPU-Einstellung. Die FPS gelten für diesen Shader. Spieleleistung und Stromverbrauch können abweichen. Bei bis zu 2 % Unterschied, bei Streuung oder wenig thermischer Reserve bis zu 5 %, hat mehr Abstand zur Temperaturgrenze Vorrang. Bei Gleichstand gewinnt der niedrigere Takt, danach die kleinere Maske.
4. Bei höchstens 8 K Abstand zur Abschaltgrenze unter Mischlast oder bis zu 5 % Rückstand der nächsten niedrigeren geprüften Stufe folgt bei gleicher CU-Maske eine Gegenprobe. Sie benötigt einen eigenen bestandenen Dauerlauf und einen geprüften Kurvenpunkt. TT-Lastwechsel und Mischlast dauern jeweils mindestens 15 Minuten. Jeder Fehler sperrt die Kombifreigabe.
5. Die Kurzansicht zeigt Eingangswerte, Empfehlung, synthetische Mehrleistung, Temperaturdifferenz der GPU-Tests und Reserven. Die TT-Angabe am Eingang ist die konfigurierte Obergrenze. **JA** startet das geprüfte Profil bis Strg+C. Enter führt zum Menü. **14** zeigt Details, **25** startet das Profil später nach erneuter Prüfung.

**Verlauf und Neustart.** Lokale Dateien `history-*.json` speichern fehlgeschlagene Stufen je BIOS, PCI-Kennung und Werksmaske. Bei einer offenen Teststufe übernimmt **26** nach deiner Prüfung den unterbrochenen Punkt als Verdachtsfall. Die Automatik meidet auch riskantere Varianten. Ein Eintrag belegt keinen Hardwaredefekt. Nach hartem Stillstand gibt es keinen automatischen Wiederanlauf. Bei vergleichbarem Profil, System und Programmstand zeigt ein Folgelauf Änderungen an. Ab 5 °C Anstieg auch Raumtemperatur und Kühlung prüfen.

Die Startprüfung überwacht bei bereits bestätigten GPU-Startprofilen aus dieser Version die ersten 60 Sekunden des Dienstes, darunter Sensoren, Kernel und gegebenenfalls die CU-Maske. **14** zeigt den letzten Startstatus. Nach einem Neustart prüft **25** das Kombiprofil zusätzlich mit einer Minute GPU-Last. Die Bootkennung unterscheidet keine Warm- und Kaltstarts. Die CPU wird beim Systemstart nie automatisch umgestellt. Ältere installierte Dienste bleiben unverändert.

</details>

**Auswertung.** Unter `/var/lib/bc250-cu-autotest` enthält `cpu-last.json` den Ablauf und `processor.json` die CPU-Freigabe. **25** prüft die Zuordnung erneut und aktiviert bei einem bestandenen Gesamtlauf auch den zugehörigen GPU-Entwurf. Mit `Strg+C` zurückstellen. Kein CPU-Autostart. Für die unabhängige GPU-Übernahme **8** verwenden. Bei einem abgestürzten Gesamtlauf erst die Ursache prüfen und nach Freigabe neu beginnen.

</details>

<details>
<summary>Testdauer, Takte und geprüfte Masken</summary>

Alle Tests beginnen bei 24 CU, 1500 MHz GPU und 3500 MHz CPU. Ein bekanntes CPU-UV wird vorübergehend zurückgesetzt. Erst nach bestandener Referenz folgt die Suche.

**7** erlaubt 1 bis 1440 Minuten, **8** und **6** erlauben für die TT-Abschlusslast 15 bis 1440 Minuten. Standard sind 15 Minuten. Laufende Prüfblöcke werden beendet, die Gesamtdauer kann länger sein. Ein Gesamtlauf enthält die Einzelprüfungen und führt den Schnelltest nicht zusätzlich aus. Es erfolgt keine automatische Übernahme.

`state.verified.json` bewahrt das Ergebnis des letzten abgeschlossenen Voll- oder Gesamttests separat. **7** (Auswahl 2) und **6** benötigen einen passenden Prüfstand derselben Programmversion. Nach einer übernommenen Spannungsänderung ist vor einer weiteren Absenkung ein neuer Volltest erforderlich. Menü 24 hat eine getrennte Freigabe. Die GPU-Auswertung bezieht sich auf den aktiven Lauf.

Der Schnelltest nutzt 1500 MHz und 30 Sekunden Abschlusslast. Der Volltest prüft je Takt mindestens 15 Minuten Abschlusslast. Die Restzeit schätzt die noch geplante Last ohne Vulkan, Kompilierung und zusätzliche Kombinationen. Die erste Stufe muss 1500 MHz betragen. Die Obergrenzen lassen sich absenken. Die temporäre TT-Kurve enthält die Standardpunkte bis zum Zieltakt. Der Test verwendet die Spannung des nächsthöheren Punktes gemäß TT und lässt die Temperaturregelung bestehen. Ein systemd-Drop-in unter `/run` bindet das Profil ausschließlich für TT ein. Der Dienst startet bei jedem Wechsel neu. Der Test bricht bei unplausibler Taktmessung, Sensorausfall, Temperaturgrenze oder Konflikten mit bekannten Reglern ab.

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
2. Starte **8**. Die Modi **8** und **6** stoppen den TT-Dienst vorübergehend. Der Test verwendet für die WGP-Suche die Standardspannung je Frequenz gemäß [TT-Quellcode](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs) und die GPU-Schnittstelle pp_od_clk_voltage. TT kann in dieser Phase nicht selbst drosseln. Keine anderen Taktprogramme starten.
3. Mit der besten bestandenen Maske prüft das Werkzeug auch vorhandene Zwischenpunkte zwischen Start- und Zieltakt. Es senkt die Spannung in Schritten von 5 mV um höchstens 40 mV. Nach einem Rechenfehler endet die Suche an diesem Punkt. Es prüft den letzten bestandenen Wert mit 10 mV Reserve erneut, höchstens bis zur ursprünglichen Spannung. Diese Parameter sind experimentell. Sinkt der gemessene Spannungsmedian nicht weiter, endet die Suche an diesem Takt. Eine hinzugefügte Reserve muss auch messbar sein. Fehlende oder fehlerhafte VDDGFX-Werte und einzelne Messungen mehr als 8 mV über dem Sollwert stoppen den Lauf. Beim Umschalten zwischen Testpunkten gilt vorübergehend der höhere Maximalwert. Unter Ziellast gilt die Toleranz von 8 mV in beide Richtungen. Der mittlere Takt (Median) darf höchstens 3 % unter dem Ziel liegen. Die Überwachung fragt etwa alle 250 ms ab und kann kürzere Spitzen übersehen.
4. Zum Schluss prüft TT den temporären Entwurf mindestens 15 Minuten unter Lastwechseln. Die Obergrenze des Entwurfs ist der Takt der besten WGP-Maske. Unter dem Starttakt gelten die TT-Standardpunkte. Die Testdatei liegt unter `/var/lib/bc250-cu-autotest/state.draft.toml`. Nach normalem Abschluss sind Ausgangsmaske und TT wiederhergestellt. Die Original-TOML bleibt während des Tests unangetastet.
5. Prüfe **14**. Für den eigenständigen GPU-Lauf gilt Folgendes. Nur **10** mit Bestätigung ersetzt die TOML und startet TT neu. Die Tabelle der Stützpunkte wird neu geschrieben, Kommentare darin können entfallen. Die WGP-Maske wird separat bestätigt. Nach einem Kombitest setzen **15** und **17** die geprüfte Kurve voraus. Für den Rückweg gegebenenfalls zuerst **18**, dann **16** und **11** verwenden. Der Rückweg prüft die Sicherung und verweigert das Überschreiben nachträglicher manueller Änderungen.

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
3. PASS gilt nur für die geprüfte Last. FAIL bedeutet einen Verifikationsfehler. SUSPECT umfasst unklaren Durchsatz oder einen unterbrochenen Versuch. TIMEOUT, CRASH und THERMAL stoppen den Lauf. UNTESTED bedeutet ungeprüft. Kein Status beweist einen physischen Defekt. Leistung und Spannung können als null fehlen.
4. Bei regulärem Abbruch stellt der Manager die gesicherten Register wieder her. Nach einem Stillstand neu starten und **9** prüfen. Nach einem Prozessabbruch mit verbliebenem TT-Profil zuerst **19** und bei unklarem Registerzustand neu starten. Bei abweichendem Systemstand neuen Test beginnen. Es gibt keinen automatischen Teststart. Der Zustand wird vor dem Maskenwechsel und vor dem Rückweg atomar gespeichert.

</details>

<details>
<summary>Übernahme, Rückweg und Deinstallation</summary>

**15** aktiviert das beste Ergebnis live. **17** speichert es separat für den nächsten Start. Beide verlangen einen abgeschlossenen Volltest beim maximalen TT-Stützpunkt und eine erneute Bestätigung. Sie ändern den Governor nicht dauerhaft. Der eigene Dienst prüft Kernel und TOML und setzt vor dem Schreiben eine Startsperre. Sie bleibt bis zum geordneten Dienstende bestehen. Bei erkanntem Fehler versuchen die eigenen Wächter, die Werksmaske bzw. die gesicherte TT-Datei wiederherzustellen. Manuelle Änderungen werden nicht überschrieben. Bei Startproblemen im Bootmenü einmalig `systemd.mask=bc250-cu-autotest.service` an die Kernelzeile anhängen. Dann **18** und **16** ausführen. **10** richtet `bc250-autotest-curve.service` ein, **15** startet `bc250-autotest-live` für die Sitzung. Für neue Tests die eigenen Profile zuerst mit **18**, **16** und **11** zurücknehmen. Der englische Originaleditor unter **20** erlaubt manuelle Änderungen außerhalb der Testlogik.

Vor der Deinstallation **18**, **16** und bei übernommener Kurve **11** verwenden, gegebenenfalls **19** verwenden, 24 CU herstellen und den Klon entfernen. Ergebnisse und Sicherungen bleiben unter `/var/lib/bc250-cu-autotest`. Entferne sie erst nach eigener Archivierung. Nur für diesen Test hinzugefügte Pakete gegebenenfalls mit `rpm-ostree uninstall` entfernen und neu starten.

</details>

<details>
<summary>Aktualisierung und Prüfstand</summary>

Beende laufende Tests. Sichere benötigte Ergebnisse und schließe eine gewünschte Fortsetzung vor dem Versionswechsel ab. Führe im Projektordner `git pull --ff-only` aus. Öffne danach `./start.sh` und prüfe die Version sowie die Punkte 2 und 1 erneut.

## Prüfstand · 02.01.2027

**Beta 0.52** · Die GPU-Tests gehen bis 2000 MHz. Die Feinsuche arbeitet in 5-mV-Schritten. Vulkan und OpenGL liefern synthetische Vergleichswerte. Die Bildrate im Spiel kann abweichen. Bei Strg+C wartet der Manager auf das Ende der Lastprozesse. Nach einem Stopp verhindert die Startsperre eine verspätete CPU-Last. Die Temperaturprüfung bleibt bei der GPU- und TT-Rückstellung aktiv. Ein VID-Lesefehler verhindert die Rückstellung der Linux-Taktgrenzen nicht mehr. Scheitert dagegen das Schreiben der CPU-Kurve, bleibt die niedrigere Taktgrenze bis zur Klärung bestehen. Bei ausgefallenen Sensoren fehlt der Temperaturnachweis. Nach einer Sperre zuerst **9** prüfen. Ein Systemstillstand kann die Rückstellung verhindern.

Menü **10** richtet vor dem Schreiben der eigenen Kurve den Dienst `bc250-autotest-recover.service` ein. TT benötigt diesen Dienst bei jedem Start. Er prüft die Sicherung und stellt bei unterbrochener Installation nur den unveränderten eigenen Entwurf zurück. Bei fehlgeschlagener Vorprüfung kann TT nicht starten. Keine Last starten und die Sicherung prüfen. **11** entfernt die Schutzdienste erst nach geprüfter Rücknahme.

**Nach dem Update** · Bereits installierte Dienste verwenden weiterhin ihre alte Programmkopie. Für die neuen Schutzfunktionen diese nach der bestehenden Anleitung entfernen und mit frisch geprüften Ergebnissen erneut einrichten. Profilerkennung und geprüfte Sicherung bleiben aktiv. Direktbefehle enden weiterhin nach einer Aktion. Berichte aus Beta 0.4 bleiben lesbar. Fortsetzen und Übernehmen erfordern dieselbe Programmversion wie der Test. Der Manager liest die Temperaturen direkt und lässt die Lüftersteuerung vollständig unabhängig. Ein Update ändert bereits installierte Startprofile nicht. Um alte Abhängigkeiten zu entfernen, nutze bei einem vorhandenen CU-Startprofil zuerst **18** und richte es bei Bedarf nach einem neuen Volltest mit **17** wieder ein. Lokal prüfbar mit `python3 -B -m unittest -v` und `bash test_bridge.sh /pfad/zum/bc250-cu-live-manager.sh`. Der zweite Test prüft die Originaldatei gegen ihren Hash und simuliert PCI, Treibermaske und UMR. Linux-Dienste, GPU-Last, Stromausfall und Startdienst sind auf dem Ziel noch zu prüfen. Quellen und Lizenz stehen im [Projekteinstieg](#deutsch).

</details>

<details>
<summary>Optional · Direktbefehle und Sprache</summary>

Das Menü folgt der Spracheinstellung des Terminals (`LANG`). Beginnt sie mit `de`, erscheint das Menü auf Deutsch, sonst auf Englisch. Nur zum Umschalten für einen Aufruf brauchst du `--lang de` oder `--lang en`. Der Originaleditor ist immer englisch.

Hänge den Befehl an `./start.sh` an. Beispiel für Menüpunkt 13 mit WGP-Kennung `./start.sh single 0.1.4`. Für **8** funktioniert auch `tune`.

`./start.sh suite --dry-run`

1 `check` · 2 `sensors` · 3 `reference` · 4 `quick` · 5 `full` · 6 `undervolt` · 7 `long` · 8 `all` · 9 `last` · 10 `accept-curve` · 11 `undo-curve` · 12 `resume` · 13 `single` · 14 `report` · 15 `apply` · 16 `stock` · 17 `persist` · 18 `remove` · 19 `recover` · 20 `editor` · 21 `demo` · 22 `cpu-uv` · 23 `cpu-oc` · 24 `suite` · 25 `cpu-live` · 26 `unlock`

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

`--clocks` gilt für `quick`, `single`, `full` und `all`. Gib MHz aufsteigend ohne Leerzeichen und Wiederholungen an, beginnend bei 1500 MHz und höchstens bis 2000 MHz innerhalb des TT-Profils. `--cpu` (1–90 °C) und `--gpu` (1–85 °C) setzen ganze Gradwerte für den Abbruch. Die Beispiele senken beide Grenzen. Alle Optionen zeigt `./start.sh --help`.

</details>

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

Danke an mrfrakes und die Mitwirkenden von [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) für den SMU-Zugriff sowie an das Team von [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
