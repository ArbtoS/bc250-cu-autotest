[English](README.md) · [Deutsch](README.de.md)

# BC-250 CU Autotest · Beta 0.1

Find a candidate WGP layout for a single BC-250 running Bazzite and the TT governor. Software tests use simulated registers. Hardware validation is pending. **A live change can freeze the entire machine.** Save your work. Keep recovery access available.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

You can clone this repository without signing in to GitHub. Run as your desktop user. Start with `./start.sh --dry-run` (simulation), then `./start.sh check` (no register writes). Only proceed after reading the [operating guide](Dokumentation/README.en.md). Use `./start.sh quick` before `./start.sh full`. Choose English with `--lang en`. Update with `git pull --ff-only`.

The [planner](core.py) ranks by CU count, then clock. The [Linux adapter](linux.py) uses a temporary TT profile. The [load probe](load.py) infers WGP activity from throughput. It cannot identify a physical WGP. A pass cannot guarantee stability in games.

## Acknowledgements

Thanks to [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) for register routing, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) and [duggasco](https://github.com/duggasco/bc250-40cu-unlock) for Vulkan verification, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) for clock control and the [Mesa](https://www.mesa3d.org/) contributors for the graphics stack.

**Developed with support from [OpenAI Codex](https://openai.com/codex/)**

## Sources and licences

[Non-commercial terms for original code and text](LICENSE). The external manager has no explicit licence in the reviewed tree. It is fetched separately. The [verifier repository licence](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) applies within its scope. No third-party scripts or drivers are distributed here.
