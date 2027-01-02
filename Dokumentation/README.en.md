[English](https://github.com/ArbtoS/bc250-cu-autotest#operation-and-interpretation) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung) · [Project](https://github.com/ArbtoS/bc250-cu-autotest#english)

# Operation and interpretation

## User guide

[All 31 functions](#all-31-functions) · [Commands and language](#commands-and-language)

### Download and run the project

Open a desktop terminal. You need Git, Bash and Python 3.11 or newer. No GitHub login is required.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Run `./start.sh` in the project folder. Enter a menu number and press Enter. The menu returns automatically after each action. Choose **0** to exit.

To see how a test works without using the hardware, choose **21**. The banner `*** SIMULATION ***` tells you the results are examples.

**Before you start a load test**, save your work and leave the independent fan controller running. Options **6**, **8** and **24** temporarily stop the TT governor. It can’t throttle the GPU during that time. If the computer freezes, temperature monitoring may stop too.

**If you’ve already lowered the CPU voltage, never confirm `STOCK`.** Stop if you’re unsure which profile is active.

### Prerequisites and missing packages

Check that the cooling works on the BC-250 itself. Close any applications that use the GPU. You’ll need the following components.

- Python 3.11 or later, Bash and systemd
- Exactly one AMDGPU render node for PCI device 1002:13fe on bus 01
- UMR, libdrm, Mesa with RadeonSI, EGL and Vulkan
- A running TT service

The first system check downloads three scripts, verifies their SHA-256 checksums and reads the registers. It backs up the TOML file in `/var/lib/bc250-cu-autotest`. It leaves the kernel, BIOS, Secure Boot, TPM and IOMMU unchanged.

If Bazzite is missing tools, use the first command to check your system. The second proposes installing the packages listed below. Check which ones you need and review the proposed changes before accepting them.

```bash
rpm-ostree status
sudo rpm-ostree install --allow-inactive umr pciutils gcc glslang vulkan-headers vulkan-loader-devel
```

Reboot only after Bazzite has successfully staged the installation. Then repeat the system check. Package availability for your Bazzite version is still unverified.

**Stop here** if packages are missing, UMR can’t access the device, a different governor is running or the readings look wrong. Leave all security features enabled. The test requires Secure Boot and an identity group. If the program detects a startup profile from the original manager or the autotest, it blocks testing. Check any other startup scripts separately.

If `sudo` asks for your password, you won’t see any characters as you type. Check the maximum TT clock, voltage and list of additional WGPs. Reading the registers successfully doesn’t tell you whether the program can write to them.

The [test planner](../core.py) favours the highest number of passing CUs, then the higher clock speed. The [Linux code](../linux.py) uses a temporary TT profile. The [load test](../load.py) measures how much more work the GPU does with an extra WGP. It can’t read the physical WGP ID. A game can still crash even if the test passes.

### Your first test

1. Choose **2** and check the CPU (`Tctl`) and GPU (`edge`) temperatures. Don’t start a test if either reading is missing or looks wrong. Individual tests stop when the CPU reaches 75 °C or the GPU reaches 70 °C.
2. Choose **1** to check your system. Fix any errors before continuing. If you’ve already lowered the CPU voltage, make sure you see both “CPU profile detected” and `Backup SHA256 OK`.
3. Choose **3** for the reference test. The load starts as soon as you confirm with `YES` (`JA` in German). Open **14** and look for `PASS`. If you see any other result, find out why before continuing.
4. Check that level 1 is selected under **29**. Choose **24** to test a lower CPU voltage, additional GPU compute units (CUs) and GPU clock speeds. The final test puts both the CPU and GPU under load. Choose **8** for GPU tests alone. Only **23** tests CPU overclocking.
5. Review the results under **14**. If the combined profile passed, choose **25** to use it with monitoring until you press `Ctrl+C`. Immediately after **24**, you can also choose **27** for the next boot. Read the warning before confirming. Press Enter to return without applying the profile.

### Using the combined profile at startup

**Beta 0.62 hasn’t been tested on a BC-250 yet.** The service runs CPU and GPU load checks at boot without prompting. Keep independent cooling active. A freeze can also stop monitoring. Make sure you can use the boot menu recovery procedure below.

1. Run **24** with this version. Check **14** to confirm that the combined test passed. A standalone GPU test, an old report or a simulation won’t qualify.
2. You can try the profile with **25** first. Press `Ctrl+C` to end the session. Avoid starting another test that replaces the report before you save the profile.
3. Choose **27** and review the result. Confirm `STOCK` only if the CPU is actually at factory settings. Enter `YES` to enable the service for the next boot. It uses the tested CPU curve and clock limit, WGP mask and GPU curve. Your original TT file stays intact.
4. At each boot the service checks the saved files and hardware. It repeats the CPU checks from **25** and runs at least one minute of GPU load after reboot. This can take several minutes. Check the last status under **14**. `ENABLED` means the service is set up, `CHECKING` means checks are in progress and `ACTIVE` means monitoring started. If in doubt, check the current service status too.

```bash
systemctl status bc250-cu-autotest-suite.service
journalctl -b -u bc250-cu-autotest-suite.service
```

**To remove the startup profile**, choose **28** and confirm with `YES`. The service ends the current session and attempts to restore the settings from the start of the session. This also removes the startup service. Use **28** before further tests, updates or uninstallation. Options **10**, **15** and **17** still apply to separately tested GPU profiles.

**If the computer hangs at startup**, append `systemd.mask=bc250-cu-autotest-suite.service` to the kernel command line in the boot menu for one boot. Reboot and remove the startup service with **28**. Check **9** and **14**. A remaining lock prevents another automatic attempt. Find out why the test stopped. Use **19** if a temporary TT profile remains, then acknowledge the lock with **26** only after resolving the cause. Recovery can’t be verified after a hard lock. If you cancelled shutdown and see `TT_STOP_PENDING`, TT may still be using the test curve. Avoid load. Remove the service with **28**, restore TT with **19** and check your system before continuing.

## After an interruption

To stop a test, press `Ctrl+C` and wait for the program to restore your previous settings. If the computer freezes or you can’t verify that the settings were restored, reboot and run `./start.sh` to reopen the menu.

Open **9** to see where the test stopped and **14** to review the results. If the program has blocked further tests, find out why before you continue.

Use **19** to remove a temporary TT profile left behind by a test. To restore your previous TT curve, first remove the autotest startup service with **18**, restore 24 CUs with **16**, then choose **11**.

Once you know what caused the lock, confirm **26** to archive earlier approvals and clear the lock. Run the tests again. If there’s no lock and the interrupted GPU test supports resuming, choose **12** to continue it.

### Recovery and interrupted tests

1. If the computer froze, reboot it. Open **9** to see the last test phase, extra WGPs, mask, targets and latest reading with its UTC timestamp. The program saves a sample about every five seconds under load. A `?` marks an unknown value. An unfinished test alone doesn’t prove the system crashed or the hardware failed.
2. Check the results under **14** and the temperatures under **2**. If a process stopped unexpectedly and you’re unsure which clock is active, reboot or reset TT with **19**.
3. Once you know the cause, use **12** if the GPU test supports resuming and there’s no lock. When you confirm, an interrupted voltage baseline, margin check or final TT load test starts that phase again. Completed checks stay saved. The program skips interrupted voltage search points and excludes individual WGPs whose tests were interrupted. If a required check failed, you can’t apply the result. Tests never resume automatically at boot.

<a name="all-21-functions"></a>

<a name="all-26-functions"></a>

<a name="all-28-functions"></a>

## All 31 functions

Choose the number on the left in the menu, or run the command in the third column from the project folder. Each command exits after one action. Check the requirements before you run it. **Never confirm `STOCK` if you’ve already lowered the CPU voltage.**

| No. | Menu | Command | Input and effect |
| --- | --- | --- | --- |
| 1 | Check system | `./start.sh check` | Check your current settings and back up supported profiles without changing clock speeds or starting a load test. |
| 2 | Show temperature channels | `./start.sh sensors` | Check sensor paths, temperatures and limits without root access or a load test. |
| 3 | 24-CU reference at 1500 MHz | `./start.sh reference` | Test the 24 factory-enabled CUs for at least 60 seconds. |
| 4 | Quick scan | `./start.sh quick` | Test individual WGPs and combinations at 1500 MHz, then run a final 30-second load test. |
| 5 | Automatic full scan | `./start.sh full` | Test WGPs at the default TT settings, with at least 15 minutes of sustained load at each clock speed. |
| 6 | Undervolt verified mask only | `./start.sh undervolt` | Use a mask verified by **5** or **8**. Enter the duration in minutes when prompted. Review the draft under **14** before applying it. |
| 7 | Endurance test | `./start.sh long` | In the menu, choose `1` for 24 CUs or `2` for the verified mask. Then enter the duration in minutes. |
| 8 | GPU scan with undervolting | `./start.sh all` | The GPU run checks the baseline, individual WGPs, combinations and voltages. Enter the duration of the final TT load test in minutes when prompted. |
| 9 | Show last interruption | `./start.sh last` | Review the last attempt and its readings. Find out why the test stopped before resuming. |
| 10 | Install tested TT draft | `./start.sh accept-curve` | Install the tested GPU curve and its monitoring service. Use **11** to restore the previous curve. |
| 11 | Restore previous TT curve | `./start.sh undo-curve` | Remove the startup service with **18** and restore 24 CUs with **16** before restoring the saved TT curve. |
| 12 | Resume scan | `./start.sh resume` | Confirm to resume the saved test plan. Leave the clock speeds and durations unchanged. |
| 13 | Retest one WGP | `./start.sh single` | Enter the ID from **1** as `SE.SH.WGP`, for example `0.1.4`. The test compares that WGP with the baseline. |
| 14 | Show results | `./start.sh report` | Read the latest hardware report. If a test stopped early, check **9** as well. |
| 15 | Apply best result live | `./start.sh apply` | Use the verified GPU mask with monitoring for this session. Choose **16** to return to 24 CUs. |
| 16 | Restore 24 CU | `./start.sh stock` | Switch back to 24 CUs now. Any startup service you installed stays enabled. |
| 17 | Persist best result | `./start.sh persist` | After **8**, apply the curve with **10** first. Then save the mask for the next boot. Use **18** to remove the startup service. |
| 18 | Remove autotest boot service | `./start.sh remove` | Remove the autotest startup service. To reset the current session too, choose **16**. |
| 19 | Recover TT profile | `./start.sh recover` | Remove a temporary TT profile left behind by an interrupted test. Reboot if you’re unsure about the register settings. |
| 20 | Open upstream WGP editor | `./start.sh editor` | Edit the mask manually outside the automated tests. Move with the arrow keys or `hjkl` and press Space to toggle a WGP. Press Enter or `a` to review, `y` to confirm or `q` to quit. |
| 21 | Simulate without hardware | `./start.sh demo` | Try the quick test with sample data. The result tells you nothing about your hardware. |
| 22 | Test CPU undervolting | `./start.sh cpu-uv` | The search for a lower CPU voltage starts at up to 3500 MHz. If the CPU gets too hot, the test steps down to as low as 3200 MHz. |
| 23 | Test CPU overclock with undervolting | `./start.sh cpu-oc` | You can try a higher CPU clock only after the CPU passes the test at a lower voltage. |
| 24 | Complete run with CPU UV, CU, GPU clocks and mixed load | `./start.sh suite` | Test the CPU first, then the GPU, then both together. This run doesn’t overclock the CPU. |
| 25 | Use verified profile until Ctrl+C | `./start.sh cpu-live` | Use the most recent matching profile until you press Ctrl+C to restore your previous settings. |
| 26 | Review and acknowledge crash lock | `./start.sh unlock` | Find out why the lock was set before you acknowledge it. Then start a new test. |
| 27 | Apply combined profile at boot | `./start.sh suite-install` | Only after **24** passes. Read the [startup instructions](#using-the-combined-profile-at-startup) before confirming. |
| 28 | Stop combined profile and remove startup service | `./start.sh suite-remove` | Stops the service and removes automatic startup. Check **9** and **14** after a failure. |
| 29 | Choose a test profile or set limits | `./start.sh limits` | Choose how far the next test can go. |
| 30 | Restore default limits | `./start.sh limits-reset` | Review the seven defaults and confirm to save them. |
| 31 | Undo tuning and remove startup services | `./start.sh reset-all` | Stops the autotest profile services, restores 24 CUs and undoes the autotest’s TT changes. |

### Limits for the complete run

Choose a level under **29** and confirm with `YES`. Use **4** to edit individual values or **0** to go back without saving. Each level sets the search limits for **24**. The test determines what your board can handle.

| Choice under 29 | GPU clock | Active CUs | CPU undervolting | GPU voltage reduction |
|---|---:|---:|---:|---:|
| 1 · First hardware test (default) | 1600 MHz | 28 | −10 scale | 0 mV |
| 2 | 1700 MHz | 32 | −15 scale | 15 mV |
| 3 | 1850 MHz | 36 | −20 scale | 20 mV |

All three levels cap the CPU at **3500 MHz**, with limits of **85 °C for the CPU** and **80 °C for the GPU**. Level 1 keeps the TT reference voltages. At 28 CUs, two extra WGPs can be active together. The scan also checks available WGPs individually.

**Updating** keeps any limits you previously saved. To switch to the new defaults, use **30** or choose **1** under **29**. With no saved settings, the program starts at level 1. The table below lists the available manual settings.

| Setting | Default | Range |
|---|---:|---|
| CPU temperature (Tctl) | 85 °C | 16 to 90 °C |
| GPU temperature (Edge) | 80 °C | 16 to 85 °C |
| CPU clock | 3500 MHz | 3200 to 3500 MHz in 100 MHz steps, then 25 MHz steps up to 3600 MHz |
| GPU clock | 1600 MHz | 1500 to 2000 MHz in 50 MHz steps |
| Active CUs | 28 | 24 to 40 in pairs |
| CPU undervolting | −10 scale | −50 to −3, include the minus sign |
| GPU voltage reduction | 0 mV | 0 to 40 mV in 5 mV steps. Use 0 to keep the test baseline voltage. |

**Only 23** can go above 3500 MHz on the CPU. **24** starts at up to 3500 MHz. Lower settings require Linux to enforce the selected limit on all CPU cores. The test stops if it can’t. Thermal margins still apply. With CPU and GPU limits of 85 °C and 80 °C, individual tests stop at or before 75 °C and 70 °C respectively. Command line options cannot raise the saved limits.

The program saves the limits in `/etc/bc250-cu-autotest-limits.json`. They apply to tests and the resulting profiles. After changing them, repeat **24** before using the combined profile with **25** or **27**. End an active session with Ctrl+C or remove the startup service with **28** first.

**30** restores the table defaults. **31** keeps your limits and undoes tuning. It leaves manually edited TT files alone. After a crash the program can’t verify CPU recovery. Check **9** and **14**. The crash lock stays in place.

Each WGP contains two compute units (CUs). The mask determines which WGPs are active. TT refers to the Cyan Skillfish TT governor.

### How the autotest checks extra CUs

The 24 factory-enabled CUs stay active throughout the search. At 1500 MHz the program first checks each of up to eight extra WGPs individually. Each WGP contains two CUs. The [BC-250 Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager#understanding-the-wgp-table) switches them as a pair.

Here’s why the group check matters. If only one shader engine gains a WGP, the other can limit throughput. In that case 26 active CUs may perform much like 24. Adding one WGP to each engine can still make 28 CUs faster. This is a possible explanation based on [measurements on other BC-250 boards](https://github.com/studebaker8/project-ariel/blob/main/arieltune/docs/bc250-cu-map.md). Your board still needs testing.

**CHECK** means the calculations passed but the throughput comparison alone was inconclusive. The program tries to balance the two engines. Approval requires a passing group test, endurance test and control measurements. For each control, the program removes one WGP and compares throughput. Calculation errors still count as failures.

**Optional execution tracking.** With HIP and HIPRTC available for gfx1013, another test reads the hardware ID before and after each calculation and checks all 131,072 results against the CPU. The report shows how many SIMD IDs appeared for each tested mask. The raw counts are under `waves` in `state.json`. The four numbers identify the shader engine, shader array, WGP and SIMD. A calculation that changes location doesn’t count towards coverage.

If you see `SIMD N/A`, the libraries are missing. The existing OpenGL and Vulkan checks continue with the new group comparisons. Incomplete coverage or an error in an installed runtime stops the measurement. The test can’t target an individual CU or reliably diagnose a physical CU fault from a SIMD number. It uses the [GFX10.1 register fields](https://github.com/torvalds/linux/blob/master/drivers/gpu/drm/amd/include/asic_reg/gc/gc_10_1_0_sh_mask.h) and [HIP runtime compilation](https://rocm.docs.amd.com/projects/HIP/en/develop/how-to/hip_rtc.html). This part still needs testing on the device.

### CPU voltage, temperature and combined load testing

For **22–25**, you need `/usr/bin/stress-ng` with `--verify` support. If it’s missing on Bazzite, review the changes proposed by `rpm-ostree install stress-ng` before accepting them. After rebooting, run **1** again.

The first time the autotest accesses the CPU, it downloads ten Python modules from [bc250-collective](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) and checks their SHA-256 hashes. Resolve blocked PCI access, competing SMU controllers or missing sensors before testing. Leave all protections enabled.

#### Starting settings

The autotest temporarily disables supported extra CUs. The first load runs with 24 CUs and a GPU clock capped at 1500 MHz. It uses the [TT default points](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/default-config.toml) from 1000 to 2000 MHz. At 1500 MHz it takes 800 mV from the next higher point. It backs up your TOML file and leaves custom clocks and voltages out of the baseline. The BIOS, CPU core count and fan control stay unchanged.

#### Check your CPU profile before starting

Open **1** to see whether the program recognises your 3500 MHz profile. For detection to work, systemd must have run `bc250-apply` or `bc250_apply.py` successfully during the current boot. Check the service, file and scale value shown. If they match your settings, enter `YES` to start.

**Only confirm `STOCK` if the CPU really is at factory settings and no profile was detected.** Stop if you use a custom script, several profiles could apply or you changed settings manually. The current voltage can’t tell you the curve setting.

Before making changes, the program checks the backups in `/var/lib/bc250-cu-autotest/Sicherungen/`. It saves the TT file, detected CPU configuration, Linux clock limits, governor names and GPU registers. It reuses backups that still match.

When the test ends or you press `Ctrl+C`, the program restores the settings it changed and compares files, CPUFreq settings and registers. The SMU doesn’t let it read the scale value back directly. If the computer freezes, reboot and check **9**. The program won’t blindly reapply saved tuning settings at startup.

#### How the program finds a CPU voltage

The search starts at up to 3500 MHz with scale set to 0. The program lowers scale by two units per step until it reaches the [developer’s 1000 mV example](https://github.com/bc250-collective/bc250_smu_oc#undervolting), then by one unit until it reaches the limit from **29** (−10 by default, down to −50 manually). The lowest target is [950 mV](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/bc250_limits.py). Whether your CPU runs reliably at that setting depends on the chip.

Each step lasts 30 seconds. The program ignores the first two seconds and checks the highest reported voltage ID (VID) in the remaining time. The search ends when that peak is at most 950 mV. If the baseline already meets that target or three steps pass without a new low, the program won’t approve a profile.

- **minimum** is the last setting that passed the short test.
- **daily** is the setting for everyday use. It includes a margin of two scale units and must pass at least 15 minutes under load. It can exceed the search target, but for undervolting alone it must stay below the baseline.

If a calculation fails, the program moves two scale units towards the default from the last passing setting. If the first failure occurs during the margin check or endurance test, it moves back two units from that setting instead. It checks that VID rises under load and restarts the 15-minute test. Another error, insufficient margin, a sensor failure or a kernel fault ends the run. If the search misses its target, the program skips overclocking.

**Software can’t impose an electrical voltage limit.** The program checks VID and active core clocks and stops at a reported VID of 1250 mV or higher. If the system freezes, the software can no longer adjust the voltage.

#### If the CPU gets too hot

The program watches both sensors. Under CPU-only load, it stops at a CPU temperature of 73 °C or earlier if the temperature rises too quickly. Once the CPU cools, it tries 3400, 3300 and 3200 MHz in turn if [CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html) supports those speeds. Each search starts at scale 0. The program then restores the previous Linux clock limits.

The lowest test target is 3200 MHz. Idle clocks can be lower. A missing clock step, inconsistent readings or a limit violation ends the test.

#### What happens when you choose 24

The verified CPU undervolt stays active. At 1500 MHz, the program tests 24 CUs first. It then tests each additional WGP alone and with the others that passed. Only those WGPs move on to higher clocks. If the baseline fails at a higher clock, the program returns to the last passing speed. Three consecutive calculation errors end the run.

Where possible, the program retests the best mask 50 MHz below its highest passing clock. Levels 2 and 3 also test lower GPU voltages. Finally, the program loads the CPU and GPU together for at least 15 minutes. If that test fails, you can’t apply the combined profile.

#### Temperature limits during testing

These thresholds use the default settings. If you change a limit, the corresponding thresholds shift by the same amount. A rapid temperature rise can stop a test earlier.

- Individual tests stop when the CPU reaches 75 °C or the GPU reaches 70 °C.
- Under combined load and during monitored use, the limits are 80 °C for the CPU and 75 °C for the GPU.
- After a cooling break, the CPU must stay below 70 °C and the GPU below 65 °C at the same time for five seconds. The program gives up after 180 seconds.

#### Overclocking the CPU with option 23

To test above 3500 MHz, raise the CPU limit manually with **4** under **29** and choose **23**. The lower voltage must pass first. The program adds a margin to the lowest passing curve setting. If there isn’t enough room, it skips overclocking. Otherwise it raises the clock in 25 MHz steps up to 3600 MHz. For everyday use, it recommends one step below the best result, without going below the starting clock of the successful run.

<details>
<summary>Beta 0.62 · How the complete run selects a gaming profile</summary>

Choose **24** and allow several hours. The time estimate covers only the load tests currently scheduled. Cooling breaks, extra WGP combinations, Vulkan checks and retries can add time.

1. Before the CPU endurance test, the program repeats three cycles of two seconds at rest and six seconds under load with calculation checks. If the CPU is close to its temperature limit, the separate GPU test lowers its cut-off by up to 3 °C. Both sensors stay active and fan control stays unchanged.
2. The test starts with 24 CUs. Each extra WGP adds two CUs. Only WGPs without calculation errors enter the group tests. Smaller passing combinations stay in the comparison. Each mask must pass its own endurance test. Separate checks measure how much each WGP contributes.
3. The OpenGL test renders a 1920 × 1080 image off screen. The CPU checks samples. Longer tests use up to three measurement windows. The baseline uses 24 CUs at 1500 MHz with the same CPU settings. The frame rate applies only to this shader. Games can run at different frame rates and draw different amounts of power.

   If two results differ by at most 2%, the cooler setting wins. When readings fluctuate or temperatures are close to the limit, that tolerance rises to 5%. Ties go to the lower clock first, then the smaller mask.
4. The program cross-checks the next lower speed with the same mask if the combined load came within 8 K of the cut-off or the lower speed was at most 5% slower. That speed needs its own passing endurance test and a verified curve point. The varying TT load and the combined load each run for at least 15 minutes. Any error blocks approval of the combined profile.
5. The summary shows your starting settings, the recommendation, the change in benchmark performance, the GPU temperature difference between tests and the remaining margins. The initial TT value is the configured clock ceiling. Enter **YES** to use the verified profile until Ctrl+C, or press Enter to return to the menu. Choose **14** for details or **25** to recheck and start the profile later.

**After an interruption**, you can find failed steps in the local `history-*.json` files. The program groups them by BIOS, PCI ID and factory mask. When you review and acknowledge an unfinished step under **26**, the program marks it as suspect and avoids riskier variants too. An entry alone doesn’t prove a hardware fault. Tests don’t restart automatically after a freeze.

If the profile, system and program version are comparable, the next run shows what changed. If temperatures rose by 5 °C or more, check the room temperature and cooling too.

For an approved GPU startup profile installed by this version, the program watches the sensors, kernel and, where applicable, the CU mask during the first 60 seconds of the service. Check **14** for the last startup status. After a reboot, **25** also tests the combined profile under GPU load for one minute. The boot ID can’t distinguish a warm restart from a cold start. Only **27** applies CPU settings at boot. Older services stay unchanged.

</details>

In `/var/lib/bc250-cu-autotest`, you’ll find the test history in `cpu-last.json` and the approved CPU settings in `processor.json`. Choose **25** to check that the profile still matches your system. If the complete run passed, this also activates the matching GPU draft. Press `Ctrl+C` to restore your previous settings. Use **27** to apply the combined profile at boot.

Use **8** if you want to configure the GPU independently of the CPU. If the complete run crashed, investigate the cause before clearing the lock and starting over.

<details>
<summary>Duration, clocks and verified masks</summary>

The baseline uses 24 CUs, a 1500 MHz GPU clock and a CPU clock of up to 3500 MHz. The program temporarily resets a recognised CPU undervolt. The search starts only after the baseline passes.

Choose 1 to 1440 minutes for **7**, or 15 to 1440 minutes for the final TT test in **8** and **6**. The default is 15 minutes. The current block runs to completion, so the test can take longer. The complete run includes the individual checks and skips the extra quick scan. You decide whether to apply the result.

The program keeps the last completed full or combined GPU test in `state.verified.json`. To use **7** with choice 2 or **6**, you need a result that matches your system and program version. If you’ve applied a new curve, run another full test before lowering voltages again. **24** stores its approval separately. The GPU report shows the current run.

The quick test runs at 1500 MHz and finishes with 30 seconds of sustained load. The full test ends each clock step with at least 15 minutes of load. The time estimate excludes Vulkan tests, compilation and additional combinations.

The first step must be 1500 MHz. You can lower the temperature limits. The temporary TT curve uses the default points up to the target clock. Between two points, the test uses the higher point’s voltage, just as TT does. Temperature control stays active.

A systemd drop-in under `/run` makes the profile available only to TT. The service restarts at each change. The test stops if clocks look wrong, a sensor fails, temperatures reach a limit or another known controller interferes.

</details>

<details>
<summary>Sensors, complete run and undervolting</summary>

Choose **2** to see sensor paths, readings and limits without starting a load test. You don’t need sudo or UMR. The [BC-250 sensor guide](https://elektricm.github.io/amd-bc250-docs/system/sensors/) and [k10temp documentation](https://docs.kernel.org/next/hwmon/k10temp.html) explain which readings belong to each sensor.

The table shows the default upper limits. Individual tests stop earlier.

| Driver and label | Meaning | Stop at |
| --- | --- | --- |
| k10temp / Tctl | CPU control value, may differ from Tdie | 85 °C |
| amdgpu / edge | GPU edge on PCI device 1002:13fe | 80 °C |

An independent monitor reads both sensors about every 250 ms, including during clock changes, pauses and recovery. The test stops if a reading fails, the mapping changes, a limit is reached or more than two seconds pass without a sample. During a test you can see temperature, clock speed and voltage in the terminal. The report lists peak values.

[Eight-core telemetry](https://github.com/higorprado/bc250-8core-telemetry-report) can give misleading readings for individual cores. The cut-off uses the two channels above. It doesn’t take the highest reading across all sensors. VRAM and hotspot temperatures have no separate cut-off here.

**Keep independent fan control running.** If the kernel freezes or the monitoring process stops, software protection can fail.

1. Check the sensors with **2** and your system with **1**. The full GPU run needs an active TT service, a matching safe-points TOML file and readable GPU voltage values (VDDGFX). Only the test can confirm write access.
2. **Close other clock utilities before choosing option 8.** Options **8** and **6** temporarily stop TT, so it can’t throttle the GPU during that time. The WGP search uses the GPU’s pp_od_clk_voltage interface and the default voltage for each clock in the [TT source](https://github.com/filippor/cyan-skillfish-governor/blob/5b3ee89d987557ca2b0f270c6677e7358d905802/src/main.rs).
3. With the best passing mask, the program also checks intermediate points up to the target clock. At 0 mV the program skips undervolting. Otherwise it lowers voltage in 5 mV steps up to the limit from **29**. The search at that clock ends if a calculation fails or the median voltage stops falling. The program then retests the last passing setting with a 10 mV margin, capped at the original voltage. The extra margin must show up in the readings. These settings are experimental.

   A missing or invalid VDDGFX reading stops the run. Even one reading more than 8 mV above target is enough to stop it. During a transition, the higher of the two maximum values briefly applies. At target load, the voltage must stay within 8 mV of the target in either direction. The median clock must reach at least 97% of the target. Samples are about 250 ms apart, so shorter spikes can go undetected.
4. TT then tests the draft under changing loads for at least 15 minutes. The best WGP mask determines the highest clock. Below the starting clock, the default TT points apply. You’ll find the draft at `/var/lib/bc250-cu-autotest/state.draft.toml`. The original TOML file stays untouched. When the test finishes normally, the program restores TT and the original mask.
5. Read the report under **14**. For a standalone GPU run, the program replaces the TOML file and restarts TT only when you confirm **10**. Rebuilding the table of curve points can remove its comments. Confirm the WGP mask separately. After a combined GPU test, **15** and **17** require the verified curve.

   To undo the change, use **18** if needed, then **16** and **11**. The program checks the backup first and won’t overwrite manual edits you made later.

</details>

<details>
<summary>Read and interpret results</summary>

You’ll find `state.json` and `state.txt` next to the TOML backup. The next run archives the previous JSON file. Options **3**, **13**, **4** and **7** replace the current report. You can’t apply their results directly. The simulation saves its data separately in `.simulation.json` in the project folder.

In the report, D marks a factory-enabled WGP. The four masks cover SE0.SH0 through SE1.SH1. Bits 0 to 4 correspond to WGPs 0 to 4.

Example of one report row

```text
1500 MHz      0     1     2     3     4
SE0.SH1       D     D     D    --  PASS
```

Read across the `SE0.SH1` row. Column 4 shows PASS. To retest that WGP under **13**, enter `0.1.4`. It passed at 1500 MHz. The result says nothing about other clocks. The two dashes in column 3 mean there’s no individual result for that WGP.

**How the program checks the result**

The 24-CU baseline must pass first. The OpenGL test compares samples with values calculated in Python. Vulkan checks calculations against the CPU and looks for differences between repeated renders of the same frame.

The group must beat the 24-CU baseline by more than 2% per additional WGP. It must also beat each reduced group by more than 2%. The gain must also exceed three times the sum of the median absolute deviations. This accounts for variation in the readings. The program removes each WGP in turn and measures the group again. The evidence is indirect. Drivers, temperature control and background applications can affect the result.

- **PASS** applies only to the load you tested.
- **FAIL** means a verification check failed.
- **SUSPECT** means the throughput comparison was inconclusive or the attempt was interrupted.
- **TIMEOUT**, **CRASH** and **THERMAL** end the run.
- **UNTESTED** means the test hasn’t run.

None of these results proves a hardware fault. A power or voltage value of `null` means the reading is missing.

When you cancel normally, the program restores the saved registers. If the machine freezes, reboot and check **9**. If an interrupted process leaves a TT profile active, use **19** first. Reboot if you’re unsure about the registers. Start a new test after changing the system. Only explicitly configured startup checks run at boot. The program saves the state atomically before switching masks and again before restoring settings.

</details>

## Applying or reverting settings

Use **15** for the best verified mask in this session. Use **17** to save it for the next boot. Both require a completed full test at the highest TT point and a fresh confirmation. Neither permanently changes the governor.

**If the computer has trouble booting**, append `systemd.mask=bc250-cu-autotest.service` to the kernel command line in the boot menu for that boot only. Then choose **18** and **16**.

The startup service checks the kernel and TOML file. Before writing, it sets a lock that remains until the service shuts down cleanly. If a fault occurs, the monitors try to restore the factory mask or the saved TT file. They leave manual changes intact.

Option **10** installs `bc250-autotest-curve.service`. Option **15** starts `bc250-autotest-live` for this session. Undo the profiles with **18**, **16** and **11** before running new tests. The original English editor under **20** lets you make manual changes outside the autotest checks.

### Uninstalling the autotest

1. Remove the startup service with **18** and restore 24 CUs with **16**. If you applied a curve, use **11** to restore the previous one.
2. Use **19** if a temporary TT profile remains. Check that 24 CUs are active before deleting the project folder you downloaded.
3. Results and backups remain in `/var/lib/bc250-cu-autotest`. Archive them before deleting them.
4. Use `rpm-ostree uninstall` only for packages you added exclusively for these tests. Reboot afterwards.

## Updating the autotest

Finish any running tests and save the results you want to keep. If you plan to resume an interrupted test, finish it with the current version first. Then run these commands in the project folder.

```bash
git pull --ff-only
./start.sh
```

Check the version on screen. Then check temperatures with **2** and your system with **1**.

## Test results as of 02.01.2027

Beta 0.6 adds balanced shader engine checks, optional SIMD tracking and monitored startup with **27** and **28**. Local tests cover the path from **24** to the startup service, interruption locks and rollback. Real reboots, hardware IDs and temperature monitoring still need testing on a BC-250.

In the two-engine simulation, eight working extra WGPs reached 40 CUs. With no measurable group gain, the result stayed at 24 CUs. These figures come from software tests.

In **Beta 0.62**, GPU tests go up to 1600 MHz by default or up to 2000 MHz with manual settings. Fine tuning changes the voltage in 5 mV steps. Vulkan and OpenGL measure performance in these particular tests. Frame rates in your games may differ.

When you press Ctrl+C, the program waits for all load processes to exit. A lock prevents a delayed CPU load from starting afterwards. Temperature monitoring continues while the program restores GPU and TT settings.

The program restores Linux clock limits even if it can’t read VID. If it can’t write the CPU curve, the lower clock limit stays in place until you resolve the problem. Failed sensors leave you without reliable temperature readings. **If the computer freezes, recovery can fail.** Check **9** first after a lock.

Before **10** writes the curve, the program installs `bc250-autotest-recover.service`. TT needs this service each time it starts. The service checks the backup. After an interrupted installation, it restores the previous file only if the installed draft still matches the original draft. **If the check fails, TT can’t start. Don’t run a load test. Check the backup first.** Option **11** removes the protection services only after verifying that the previous curve is back in place.

### What to check after updating

Installed services keep their existing copy of the program. Startup profiles also stay in place. To use the new protections, remove the old services as described above and reinstall them with fresh test results. If you already use a CU startup profile, remove it with **18** first. After a new full test, you can set it up again with **17**.

You can still read reports from Beta 0.4. To resume a test or apply its results, use the same program version that ran the test. The program still detects profiles, verifies backups and reads temperatures directly. Fan control remains independent. Each direct command exits after one action.

### Checking the software locally

Run the first command in the project folder. In the second, replace the example path with the path to the original file.

```bash
python3 -B -m unittest -v
bash test_bridge.sh /path/to/bc250-cu-live-manager.sh
```

The second test checks the original file’s hash and simulates PCI, the driver mask and UMR. Linux services, real GPU loads, power loss and startup behaviour still need testing on a BC-250. See the [project introduction](https://github.com/ArbtoS/bc250-cu-autotest#english) for sources and licence.

## Commands and language

The menu follows your terminal’s `LANG` setting. If it starts with `de`, you’ll see German. Otherwise you’ll see English. Use `--lang de` or `--lang en` to switch languages for one run. The original editor always uses English.

For direct commands **6**, **7** and **8**, set the duration with `--minutes`. The default is 15 minutes. Option **7** tests 24 CUs by default. Add `--best` to test the verified mask.

The [menu table](#all-31-functions) lists every command. For **13**, supply a WGP ID, for example `./start.sh single 0.1.4`. Option **8** also accepts `./start.sh tune`.

Simulate the complete run without hardware

```bash
./start.sh suite --dry-run
```

Simulate the GPU run and display the report

```bash
./start.sh all --dry-run
./start.sh report --dry-run
```

**Both examples put your hardware under load.** Use them only after the preliminary checks pass. Choose the command you need. The first runs a full test with custom clock steps.

```bash
./start.sh full --clocks 1500,1600 --cpu 82 --gpu 77
```

The second command requires a verified mask. It tests that mask for 60 minutes.

```bash
./start.sh long --best --minutes 60
```

Use `--clocks` to set the clock steps in MHz for `quick`, `single`, `full` and `all`. Start at 1500 MHz and list the values in ascending order without spaces or duplicates. Stay within your TT profile and never exceed 2000 MHz.

Use `--cpu` (1–90 °C) and `--gpu` (1–85 °C) to set cut-offs in whole degrees. The first example lowers both limits from their defaults. Run `./start.sh --help` to see all options.
