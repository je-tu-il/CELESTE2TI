# Celeste 2 TI Tools

## 1. Editor
Graphical Level Editor.
```bash
python tools/editor.py
```
- Use **File > Import from emu.cpp** to load the map from source.
- Use **File > Save As...** to save as `map.bin`.

## 2. Compiler
Injects `map.bin` into source and compiles the project.
```bash
python tools/compiler.py [source_dir] [map_file]
```
*Defaults:* `source_dir=.`, `map_file=map.bin`

*Example:*
```bash
python tools/compiler.py celeste/source map.bin
```
