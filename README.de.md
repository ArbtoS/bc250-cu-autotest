[English](https://github.com/ArbtoS/bc250-cu-autotest#english) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# BC-250 CU Autotest · Beta 0.3

Das Werkzeug sucht eine WGP-Belegung für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Eine Live-Änderung kann den Rechner vollständig blockieren.** Sichere offene Arbeiten und halte einen Rückweg bereit.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

Du kannst das Repository ohne GitHub-Anmeldung klonen. Starte als normaler Desktop-Benutzer. Probiere zuerst `./start.sh --dry-run` für die Simulation und dann `./start.sh check` ohne Registerschreibzugriffe. Lies vor dem ersten Lasttest die [Betriebsanleitung](https://github.com/ArbtoS/bc250-cu-autotest#betrieb-und-auswertung). Beginne mit `./start.sh quick` vor `./start.sh full`. Mit `--lang de` wählst du Deutsch. Das Update erfolgt mit `git pull --ff-only`.

Mit `./start.sh reference` prüfst du die aktiven 24 CU. Mit `./start.sh all --dry-run` simulierst du den Kombitest. Prüfe vor der Last die Temperaturkanäle mit `./start.sh sensors`.

Die [Testplanung](core.py) bevorzugt die höhere CU-Anzahl und bei Gleichstand den höheren Takt. Die [Linux-Anbindung](linux.py) verwendet ein temporäres TT-Profil. Der [Lasttest](load.py) schließt aus dem Durchsatz auf den WGP-Beitrag. Er kann die physische WGP-ID nicht auslesen. Auch ein bestandener Test garantiert keine Stabilität in Spielen.

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
