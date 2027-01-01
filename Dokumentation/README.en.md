[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Project](https://github.com/ArbtoS/bc250-cu-autotest#english)

# Operation and interpretation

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

Beta 0.3 adds standalone modes, a complete run and interruption reporting. The manager reads temperatures directly and leaves fan control entirely independent. Updates leave installed boot profiles untouched. To remove old dependencies from an existing CU boot profile, use “remove” and optionally “persist” after a fresh full scan. Run `python3 -B -m unittest -v` and `bash test_bridge.sh /path/to/bc250-cu-live-manager.sh`. The latter checks the original file hash and simulates PCI, driver topology and UMR. Linux services, real GPU loads, power loss and boot behaviour await target verification. See the [project introduction](https://github.com/ArbtoS/bc250-cu-autotest#english) for sources and licence.
