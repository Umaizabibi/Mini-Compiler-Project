import os
import re
import platform
import shutil
import subprocess
from typing import List, Optional
from .ast import Token


class Lexer:
    def __init__(self,
                 win_exe: str = "components/lexer.exe",
                 nix_exe: str = "components/lexer",
                 l_file:  str = "components/lexer.l"):
        # Initialize lexer with platform-specific paths
        self.win_exe = win_exe
        self.nix_exe = nix_exe
        self.l_file  = l_file

        self.override_cmd: Optional[str] = os.environ.get("LEXER_CMD")
        self.lexer_exe = self.win_exe if platform.system() == "Windows" else self.nix_exe
        self.current_cmd: Optional[str] = None

    def tokenize(self, source_code: str) -> List[Token]:
        # Convert source code string into list of tokens
        cmd = self._resolve_lexer_cmd()
        self.current_cmd = cmd

        if not cmd:
            raise FileNotFoundError(
                "No native lexer binary found.\n"
                f"- Looked for: '{self.win_exe}' (Windows) or '{self.nix_exe}' (Linux/macOS)\n"
                f"- Also checked LEXER_CMD env var.\n"
                "Windows: build with win_flex + gcc to create lexer.exe.\n"
                "Linux/macOS: install flex+gcc, or let this module auto-build."
            )

        return self._tokenize_with_native(cmd, source_code)

    def _resolve_lexer_cmd(self) -> Optional[str]:
        # Find or build the lexer executable for current platform
        if self.override_cmd:
            return self._ensure_executable(self.override_cmd)

        sysname = platform.system()
        if sysname == "Windows":
            return os.path.abspath(self.win_exe) if os.path.exists(self.win_exe) else None

        if os.path.exists(self.nix_exe):
            p = os.path.abspath(self.nix_exe)
            self._chmod_x(p)
            return p

        if os.path.exists(self.l_file) and shutil.which("flex") and shutil.which("gcc"):
            try:
                self._build_nix_lexer()
                if os.path.exists(self.nix_exe):
                    p = os.path.abspath(self.nix_exe)
                    self._chmod_x(p)
                    return p
            except Exception as e:
                print(f"[lexer] auto-build failed: {e}")

        return None

    def _build_nix_lexer(self) -> None:
        # Compile lexer binary from .l specification file
        part_dir = os.path.dirname(self.l_file) or "."

        subprocess.run(["flex", os.path.basename(self.l_file)],
                       cwd=part_dir, check=True)

        subprocess.run(["gcc", "lex.yy.c", "-o", "lexer"],
                       cwd=part_dir, check=True)

    def _chmod_x(self, path: str) -> None:
        # Set executable permission on file
        try:
            mode = os.stat(path).st_mode
            os.chmod(path, mode | 0o111)
        except Exception:
            pass

    def _ensure_executable(self, path: str) -> Optional[str]:
        # Check if path exists and make it executable
        if os.path.exists(path):
            self._chmod_x(path)
            return os.path.abspath(path)
        return None

    def _tokenize_with_native(self, cmd: str, source_code: str) -> List[Token]:
        # Run native lexer binary and extract tokens
        temp_file = "temp_source.txt"
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                f.write(source_code)

            result = subprocess.run(
                [cmd, os.path.abspath(temp_file)],
                capture_output=True,
                text=True,
                timeout=15,
                shell=False
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"Lexer failed (exit {result.returncode}).\nSTDERR:\n{result.stderr}"
                )

            return self._parse_lexer_output(result.stdout)

        except subprocess.TimeoutExpired:
            raise RuntimeError("Lexer execution timed out.")
        except PermissionError as e:
            raise RuntimeError(
                f"Permission error running '{cmd}'.\n"
                f"- On Unix, (re)build and/or chmod +x the binary.\n"
                f"  e.g., `flex components/lexer.l && gcc components/lex.yy.c -o components/lexer && chmod +x components/lexer`\n"
                f"- On Windows, use components/lexer.exe"
            ) from e
        finally:
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception:
                    pass

    def _parse_lexer_output(self, output: str) -> List[Token]:
        # Convert lexer text output to Token objects
        tokens: List[Token] = []
        for raw in output.splitlines():
            if '|' not in raw or 'Line' in raw or '---' in raw:
                continue
            line = re.sub(r'\x1b\[[0-9;]+m', '', raw)
            parts = [p.strip() for p in line.split('|')]
            if len(parts) >= 3:
                try:
                    line_num = int(parts[0])
                    lexeme   = parts[1]
                    tok_type = parts[2]
                    tokens.append(Token(line_num, lexeme, tok_type))
                except Exception:
                    pass
        return tokens


if __name__ == "__main__":
    import sys

    try:
        from ast import Token
    except ImportError:
        pass

    if len(sys.argv) < 2:
        print("Usage: python lexer.py <source_file>")
        print("\nExample: python lexer.py ../input.txt")
        sys.exit(1)

    source_file = sys.argv[1]

    print("\n>> LEXER")

    try:
        with open(source_file, 'r') as f:
            source_code = f.read()

        print("\n>> SOURCE CODE:\n")
        print(source_code)
        print()

        lexer = Lexer()
        tokens = lexer.tokenize(source_code)

        print(f">> TOKENS GENERATED")
        print(f"   Total: {len(tokens)}\n")
        print(f"  {'#':<5} | {'Line':<6} | {'Lexeme':<20} | {'Token Type':<20}")
        print("  " + "-"*60)

        for i, token in enumerate(tokens, 1):
            lexeme_display = token.lexeme if len(token.lexeme) <= 20 else token.lexeme[:17] + "..."
            print(f"  {i:<5} | {token.line:<6} | {lexeme_display:<20} | {token.token_type:<20}")

        print(f"\n>> Lexical analysis completed: {len(tokens)} tokens generated\n")

    except FileNotFoundError:
        print(f"Error: File '{source_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
