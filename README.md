# Mini Compiler

A compiler for C-like programs implementing all 5 compilation phases.

## Run Full Compiler (All 5 Phases Together)

```bash
python compiler.py
```

Then choose:
- Option 1: Load from file (default: input.txt)
- Option 2: Enter code manually

## Run Individual Components Separately

**Lexical Analysis (Phase 1):**
```bash
python -m components.lexer input.txt
```

**Syntax Analysis (Phase 2):**
```bash
python -m components.parser input.txt
```

**Semantic Analysis (Phase 3):**
```bash
python -m components.semantic input.txt
```

**TAC Generation (Phase 4):**
```bash
python -m components.tac input.txt
```

**Assembly Generation (Phase 5):**
```bash
python -m components.assembly input.txt
```
