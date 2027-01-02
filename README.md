# English

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.62

[**User guide**](#user-guide) · [All 31 menu options](#all-31-functions) · [Commands and language](#commands-and-language)

Use the autotest to find out how far you can lower the CPU voltage on your BC-250, which GPU workgroup processors (WGPs) you can use and which GPU clock speeds pass the test. You’ll need Bazzite and the TT governor. So far, the tests have used simulated registers. The software still needs testing on a BC-250.

**Changing settings while the system is running can freeze the computer and permanently damage the hardware.** Save your work and make sure you know how to restore your previous settings.

### Download and run the project

Open a desktop terminal. You need Git, Bash and Python 3.11 or newer. No GitHub login is required.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

# Operation and interpretation

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

## User guide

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

The [test planner](core.py) favours the highest number of passing CUs, then the higher clock speed. The [Linux code](linux.py) uses a temporary TT profile. The [load test](load.py) measures how much more work the GPU does with an extra WGP. It can’t read the physical WGP ID. A game can still crash even if the test passes.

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

The second test checks the original file’s hash and simulates PCI, the driver mask and UMR. Linux services, real GPU loads, power loss and startup behaviour still need testing on a BC-250. See the [project introduction](#english) for sources and licence.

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

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for the register controls, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

Thanks to mrfrakes and the contributors to [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) for SMU access and to the team behind [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The autotest downloads the external manager separately. The version reviewed here has no explicit licence. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.

# Deutsch

[English](#english) · [Deutsch](#deutsch)

## BC-250 CU Autotest · Beta 0.62

[**Anleitung**](#anleitung) · [Alle 31 Menüpunkte](#alle-31-funktionen) · [Direktbefehle und Sprache](#direktbefehle-und-sprache)

Mit dem Autotest kannst du auf deinem BC-250 ausprobieren, wie weit du die CPU-Spannung senken kannst, welche Recheneinheiten der GPU (WGPs) sich nutzen lassen und bei welchem Takt die GPU den Test besteht. Dafür brauchst du Bazzite und den TT-Governor. Bisher liefen die Tests mit simulierten Registern. Der Praxistest am BC-250 steht noch aus.

**Wenn du die Einstellungen im laufenden Betrieb änderst, kann der Rechner einfrieren und die Hardware dauerhaft Schaden nehmen.** Speichere vorher deine Arbeit und kläre, wie du die bisherigen Einstellungen wiederherstellst.

### Projekt herunterladen und starten

Öffne im Desktop-Modus ein Terminal. Du brauchst Git, Bash und Python ab 3.11. Eine GitHub-Anmeldung ist nicht erforderlich.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

# Betrieb und Auswertung

[English](#operation-and-interpretation) · [Deutsch](#betrieb-und-auswertung)

<a name="technische-bedienungsanleitung"></a>

## Anleitung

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

Bei der [Testplanung](core.py) zählt zuerst, wie viele CUs den Test bestehen. Bei gleicher Anzahl entscheidet der höhere Takt. Die [Linux-Anbindung](linux.py) nutzt dafür vorübergehend ein eigenes TT-Profil. Der [Lasttest](load.py) misst, wie viel mehr Arbeit die GPU mit einem zusätzlichen WGP schafft. Die physische WGP-Kennung kann er nicht auslesen. Auch nach einem bestandenen Test kann ein Spiel abstürzen.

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

Der zweite Test vergleicht die Prüfsumme der Originaldatei mit dem erwarteten Wert und simuliert PCI, Treibermaske und UMR. Das Verhalten der Linux-Dienste, echte GPU-Last, Stromausfall und der Startdienst müssen noch am BC-250 geprüft werden. Quellen und Lizenz findest du im [Projekteinstieg](#deutsch).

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

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

Danke an mrfrakes und die Mitwirkenden von [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) für den SMU-Zugriff sowie an das Team von [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der Autotest lädt den externen Manager separat herunter. Die geprüfte Fassung des Managers enthält keine ausdrückliche Lizenz. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
