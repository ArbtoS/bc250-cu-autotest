[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Project](https://github.com/ArbtoS/bc250-cu-autotest#english)

# Operation and interpretation

## User guide

Run `./start.sh` in the project folder. Enter a menu number and press Enter. The menu returns automatically after each action. Choose **0** to exit.

<details>
<summary>First run · Download the project</summary>

Open a desktop terminal. You need Git, Bash and Python 3.11 or newer. No GitHub login is required.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

</details>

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

The [planner](../core.py) ranks by CU count, then clock. The [Linux adapter](../linux.py) uses a temporary TT profile. The [load probe](../load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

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
