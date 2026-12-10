# alpha-mask-check

[English](README.md) · [简体中文](README.zh-CN.md) · Deutsch

Ich nutze dieses Skript, um einen Freisteller mit seinem Originalbild abzugleichen. Ich habe eine weiße Tasse auf weißem Hintergrund gezeichnet, um zu zeigen, wie ein Freisteller die Farbe jedes sichtbaren Pixels behalten und trotzdem einen Teil des Henkels verlieren kann.

## Die Beispiele ausführen

Ich führe diese Befehle im Wurzelverzeichnis des Repositorys aus, wobei Pillow in der Python-Umgebung installiert ist, die `python3` auswählt. Getestet habe ich Python 3.9 mit Pillow 11.3 und Python 3.11 mit Pillow 12.2.

```sh
python3 compare.py fixtures/source.png fixtures/good.png --reference fixtures/reference.png --check-corners
```

Der JSON-Bericht zählt 486 sichtbare Pixel. Ihre RGB-Werte stimmen alle überein, jeder Alpha-Wert entspricht der Referenz und alle vier Ecken sind transparent. Der Befehl endet mit Status 0.

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png --reference fixtures/reference.png --check-corners --preview my-edge.png --crop 31 7 44 24
```

Dieses Beispiel endet absichtlich mit Status 1. Der Freisteller behält 471 sichtbare Pixel mit passenden Farben. Bei 15 Pixeln ist sein Alpha zu niedrig. Für jede Vorschau verwende ich einen neuen Ausgabedateinamen. Die Crop-Koordinaten messe ich von oben links, die rechte und untere Grenze sind ausgeschlossen. Überschreitet die vergrößerte Vorschau die Bildgrößengrenze von Pillow, wähle ich einen kleineren Ausschnitt.

![Links der Henkel der Referenz, rechts eine Lücke im Henkel des Freistellers](edge-preview.png)

In beiden Feldern habe ich dasselbe Schachbrettmuster und dieselbe achtfache Vergrößerung verwendet. Die fehlende Stelle ist im Eingabebild drei Pixel breit und fünf Pixel hoch.

## Andere Freisteller prüfen

Ich starte mit ausgerichteten 8-Bit-PNGs mit nur einem Frame und gleicher Größe. Die erste Datei enthält RGB-Werte, die zweite RGB mit Straight Alpha. In beiden Dateien verwende ich dieselbe Farbkodierung. Das Skript vergleicht die gespeicherten Kanalwerte direkt.

```sh
python3 compare.py fixtures/source.png fixtures/clipped.png
```

Auch das gibt einen JSON-Bericht aus. Der Befehl endet mit Status 0, weil die RGB-Werte überall dort übereinstimmen, wo das Alpha des Freistellers über null liegt, auch bei teilweise transparenten Pixeln. RGB unter vollständig transparenten Pixeln wird ignoriert. Ohne Referenz kann sogar ein komplett gelöschter Freisteller bestehen. In diesem Fall ist `alpha_vs_reference` gleich `null`, und das linke Feld einer Vorschau zeigt den Ausschnitt des Originals.

Wenn ich die beabsichtigte Deckkraft kenne, füge ich `--reference` mit einer Graustufenmaske hinzu. Jedes Pixel zählt einmal, wenn sein Alpha zu niedrig oder zu hoch ist, selbst wenn es nur um eine Stufe abweicht. Wenn jede Ecke transparent sein soll, füge ich `--check-corners` hinzu. Ein fehlgeschlagener Vergleich endet mit Status 1. Ein ungültiges Argument oder ein Dateifehler endet mit Status 2.

## Die Beispiele reproduzieren

Mit diesen Befehlen zeichne ich die vier Fixture-PNGs neu und führe die Offline-Tests aus. Die Tests prüfen die Berichte gegen `expected.json` und die Vorschau gegen das Bild oben.

```sh
python3 fixtures/make.py
python3 tests/smoke.py -v
```
