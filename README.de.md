[English](https://github.com/ArbtoS/bc250-cu-autotest#english) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# BC-250 CU Autotest · Beta 0.41

[**Anleitung**](https://github.com/ArbtoS/bc250-cu-autotest#anleitung) · [Alle 26 Menüpunkte](https://github.com/ArbtoS/bc250-cu-autotest#alle-26-funktionen)

Das Werkzeug prüft CPU-Undervolting, WGP-Belegung und GPU-Takt für einen einzelnen BC-250 mit Bazzite und TT-Governor. Die Softwaretests verwenden simulierte Register. Die Hardwareprüfung steht aus. **Live-Änderungen können den Rechner blockieren und Hardware dauerhaft beschädigen.** Sichere offene Arbeiten und halte einen Rückweg bereit.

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

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

Danke an mrfrakes und die Mitwirkenden von [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) für den SMU-Zugriff sowie an das Team von [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der externe Manager enthält im geprüften Stand keine ausdrückliche Lizenz und wird separat abgerufen. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
