[English](https://github.com/ArbtoS/bc250-cu-autotest#english) · [Deutsch](https://github.com/ArbtoS/bc250-cu-autotest#deutsch)

# BC-250 CU Autotest · Beta 0.52

[**Anleitung**](https://github.com/ArbtoS/bc250-cu-autotest#anleitung) · [Alle 26 Menüpunkte](https://github.com/ArbtoS/bc250-cu-autotest#alle-26-funktionen) · [Direktbefehle und Sprache](https://github.com/ArbtoS/bc250-cu-autotest#direktbefehle-und-sprache)

Mit dem Autotest kannst du auf deinem BC-250 ausprobieren, wie weit du die CPU-Spannung senken kannst, welche Recheneinheiten der GPU (WGPs) sich nutzen lassen und bei welchem Takt die GPU den Test besteht. Dafür brauchst du Bazzite und den TT-Governor. Bisher liefen die Tests mit simulierten Registern. Der Praxistest am BC-250 steht noch aus.

**Wenn du die Einstellungen im laufenden Betrieb änderst, kann der Rechner einfrieren und die Hardware dauerhaft Schaden nehmen.** Speichere vorher deine Arbeit und kläre, wie du die bisherigen Einstellungen wiederherstellst.

Öffne im Projektordner mit `./start.sh` das Menü. Gib die Nummer der gewünschten Funktion ein und drücke die Eingabetaste. Danach kehrst du automatisch ins Menü zurück. Mit **0** beendest du das Programm.

### Projekt herunterladen und starten

Öffne im Desktop-Modus ein Terminal. Du brauchst Git, Bash und Python ab 3.11. Eine GitHub-Anmeldung ist nicht erforderlich.

```bash
git clone https://github.com/ArbtoS/bc250-cu-autotest.git
cd bc250-cu-autotest
./start.sh
```

## Danksagung

Danke an [WinnieLV / BC-250 CU Live Manager](https://github.com/WinnieLV/bc250-cu-live-manager/tree/a929085d791f126ce76a60eb609610820fb08066) für die Registersteuerung, [mikael2df-ux / bc250-cu-bisect](https://github.com/mikael2df-ux/bc250-cu-bisect/tree/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3) und [duggasco](https://github.com/duggasco/bc250-40cu-unlock) für die Vulkan-Prüfung, [filippor / Cyan Skillfish TT](https://github.com/filippor/cyan-skillfish-governor/tree/5b3ee89d987557ca2b0f270c6677e7358d905802) für die Taktregelung und die Mitwirkenden von [Mesa](https://www.mesa3d.org/) für die Grafiktreiber.

Danke an mrfrakes und die Mitwirkenden von [bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc/tree/17294cb495cf80bbd27254c711af4742c979d951) ([MIT](https://github.com/bc250-collective/bc250_smu_oc/blob/17294cb495cf80bbd27254c711af4742c979d951/LICENSE)) für den SMU-Zugriff sowie an das Team von [stress-ng](https://github.com/ColinIanKing/stress-ng).

**Entwicklung mit Unterstützung von [OpenAI Codex](https://openai.com/codex/)**

## Quellen und Lizenzen

[Nichtgewerbliche Nutzungsbedingungen für eigenen Code und Text](LICENSE). Der Autotest lädt den externen Manager separat herunter. Die geprüfte Fassung des Managers enthält keine ausdrückliche Lizenz. Die [Lizenz des Prüfprojekts](https://github.com/mikael2df-ux/bc250-cu-bisect/blob/e2b23b5539fa2f2910f13ebaf0a2fbef696bb9a3/LICENSE) gilt in ihrem jeweiligen Umfang. Fremdskripte und Treiber sind hier nicht enthalten.
