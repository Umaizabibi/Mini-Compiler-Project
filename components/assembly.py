from typing import List


class AssemblyCodeGenerator:
    def __init__(self):
        # Initialize assembly code generator
        self.assembly = []
        self.data_section = []
        self.text_section = []
        self.current_function = None
        self.function_params = {}

    def generate_assembly(self, tac_lines: List[str], symbol_table) -> List[str]:
        # Generate complete x86 assembly program
        self.assembly = []
        self.data_section = []
        self.text_section = []

        self._generate_data_section(symbol_table, tac_lines)
        self._generate_text_section(tac_lines)

        self.assembly.append("section .data")
        self.assembly.extend(self.data_section)
        self.assembly.append("")
        self.assembly.append("section .text")
        self.assembly.append("    global _start")
        self.assembly.append("_start:")
        self.assembly.extend(self.text_section)
        self.assembly.append("    ; Exit program")
        self.assembly.append("    mov eax, 1")
        self.assembly.append("    xor ebx, ebx")
        self.assembly.append("    int 0x80")

        return self.assembly

    def _generate_data_section(self, symbol_table, tac_lines: List[str] = None):
        # Create data section with variables and temporaries
        symbol_list = symbol_table.get_all_symbols()

        for index, symbol in symbol_list:
            if symbol.type == 'int':
                self.data_section.append(f"    {symbol.name} dd 0")
            elif symbol.type == 'float':
                self.data_section.append(f"    {symbol.name} dq 0.0")

        if tac_lines:
            import re
            temp_set = set()
            for line in tac_lines:
                temps = re.findall(r'\bT\d+\b', line)
                temp_set.update(temps)

            for temp in sorted(temp_set, key=lambda x: int(x[1:])):
                self.data_section.append(f"    {temp} dd 0")

    def _generate_text_section(self, tac_lines: List[str]):
        # Convert TAC to assembly instructions
        for tac in tac_lines:
            asm_instructions = self._tac_to_assembly(tac)
            self.text_section.extend(asm_instructions)

    def _tac_to_assembly(self, tac: str) -> List[str]:
        # Translate single TAC line to assembly
        instructions = []

        if tac.startswith('FUNC '):
            func_name = tac.replace('FUNC ', '').replace(':', '').strip()
            self.current_function = func_name
            self.function_params[func_name] = []
            instructions.append(f"{func_name}:")
            instructions.append(f"    push ebp")
            instructions.append(f"    mov ebp, esp")
            return instructions

        # Function epilogue
        if tac == 'ENDFUNC':
            instructions.append(f"    pop ebp")
            instructions.append(f"    ret")
            self.current_function = None
            return instructions

        # Function parameter declaration
        if tac.startswith('PARAM '):
            param_info = tac.replace('PARAM ', '').strip()
            parts = param_info.split()
            if len(parts) >= 2:
                param_name = parts[1]
                if self.current_function:
                    self.function_params[self.current_function].append(param_name)
            instructions.append(f"    ; Parameter: {param_info}")
            return instructions

        # Return statement
        if tac.startswith('RETURN'):
            parts = tac.split(maxsplit=1)
            if len(parts) > 1:
                value = parts[1].strip()

                # Handle expressions in return value
                if any(op in value for op in ['+', '-', '*', '/', '<', '>', '==', '!=']):
                    if '+' in value:
                        operands = value.split('+')
                        left = operands[0].strip()
                        right = operands[1].strip()
                        instructions.extend(self._load_operand('eax', left))
                        instructions.extend(self._add_operand('eax', right))
                    elif '-' in value and 'uminus' not in value:
                        operands = value.split('-')
                        left = operands[0].strip()
                        right = operands[1].strip()
                        instructions.extend(self._load_operand('eax', left))
                        instructions.extend(self._sub_operand('eax', right))
                    elif '*' in value:
                        operands = value.split('*')
                        left = operands[0].strip()
                        right = operands[1].strip()
                        instructions.extend(self._load_operand('eax', left))
                        instructions.extend(self._mul_operand('eax', right))
                    elif '/' in value:
                        operands = value.split('/')
                        left = operands[0].strip()
                        right = operands[1].strip()
                        instructions.extend(self._load_operand('eax', left))
                        instructions.append(f"    cdq")
                        instructions.extend(self._div_operand(right))
                    else:
                        # Other operators - load as is
                        instructions.extend(self._load_operand('eax', value))
                elif value.isdigit():
                    instructions.append(f"    mov eax, {value}")
                else:
                    instructions.extend(self._load_operand('eax', value))
            # Jump to function epilogue (handled by ENDFUNC)
            return instructions

        # Push argument onto stack
        if tac.startswith('PUSH '):
            value = tac.replace('PUSH ', '').strip()
            if value.isdigit():
                instructions.append(f"    push {value}")
            elif self._is_parameter(value):
                offset = self._get_param_offset(value)
                instructions.append(f"    push dword [ebp+{offset}]")
            else:
                instructions.append(f"    push dword [{value}]")
            return instructions

        # Clean up stack after function call
        if tac.startswith('POP '):
            bytes_count = tac.replace('POP ', '').strip()
            instructions.append(f"    add esp, {bytes_count}")
            return instructions

        # Function call
        if tac.startswith('CALL '):
            func_name = tac.replace('CALL ', '').strip()
            instructions.append(f"    call {func_name}")
            return instructions

        # Label declaration
        if tac.endswith(':'):
            instructions.append(f"    {tac}")
            return instructions

        # Unconditional jump
        if tac.startswith('goto'):
            label = tac.split()[1]
            instructions.append(f"    jmp {label}")
            return instructions

        # Conditional jump
        if tac.startswith('if'):
            parts = tac.split()
            condition = parts[1]
            label = parts[3]
            instructions.append(f"    mov eax, [{condition}]")
            instructions.append(f"    cmp eax, 0")
            instructions.append(f"    jne {label}")
            return instructions

        # Assignment operations
        if '=' in tac:
            parts = tac.split('=')
            result = parts[0].strip()
            right_side = parts[1].strip()

            if right_side == 'RETVAL':
                instructions.append(f"    mov [{result}], eax")
                return instructions

            # Handle comparisons
            if any(op in right_side for op in ['==', '!=', '<', '>', '<=', '>=']):
                for op in ['==', '!=', '<=', '>=', '<', '>']:
                    if op in right_side:
                        operands = right_side.split(op)
                        left = operands[0].strip()
                        right = operands[1].strip()

                        instructions.append(f"    mov eax, [{left}]")
                        instructions.append(f"    mov ebx, [{right}]")
                        instructions.append(f"    cmp eax, ebx")

                        # Set result based on comparison
                        if op == '==':
                            instructions.append(f"    sete al")
                        elif op == '!=':
                            instructions.append(f"    setne al")
                        elif op == '<':
                            instructions.append(f"    setl al")
                        elif op == '>':
                            instructions.append(f"    setg al")
                        elif op == '<=':
                            instructions.append(f"    setle al")
                        elif op == '>=':
                            instructions.append(f"    setge al")

                        instructions.append(f"    movzx eax, al")
                        instructions.append(f"    mov [{result}], eax")
                        break

            # Handle arithmetic
            elif '+' in right_side:
                operands = right_side.split('+')
                left = operands[0].strip()
                right = operands[1].strip()
                instructions.append(f"    mov eax, [{left}]")
                instructions.append(f"    add eax, [{right}]")
                instructions.append(f"    mov [{result}], eax")

            elif '-' in right_side and 'uminus' not in right_side:
                operands = right_side.split('-')
                left = operands[0].strip()
                right = operands[1].strip()
                instructions.append(f"    mov eax, [{left}]")
                instructions.append(f"    sub eax, [{right}]")
                instructions.append(f"    mov [{result}], eax")

            elif '*' in right_side or 'x' in right_side:
                op = '*' if '*' in right_side else 'x'
                operands = right_side.split(op)
                left = operands[0].strip()
                right = operands[1].strip()
                instructions.append(f"    mov eax, [{left}]")
                instructions.append(f"    imul eax, [{right}]")
                instructions.append(f"    mov [{result}], eax")

            elif '/' in right_side:
                operands = right_side.split('/')
                left = operands[0].strip()
                right = operands[1].strip()
                instructions.append(f"    mov eax, [{left}]")
                instructions.append(f"    cdq")
                instructions.append(f"    idiv dword [{right}]")
                instructions.append(f"    mov [{result}], eax")

            elif 'uminus' in right_side:
                operand = right_side.replace('uminus', '').strip()
                instructions.append(f"    mov eax, [{operand}]")
                instructions.append(f"    neg eax")
                instructions.append(f"    mov [{result}], eax")

            else:
                if right_side.isdigit():
                    instructions.append(f"    mov dword [{result}], {right_side}")
                else:
                    instructions.append(f"    mov eax, [{right_side}]")
                    instructions.append(f"    mov [{result}], eax")

        return instructions

    def _is_parameter(self, var_name: str) -> bool:
        # Check if variable is function parameter
        if not self.current_function or self.current_function not in self.function_params:
            return False
        return var_name in self.function_params[self.current_function]

    def _get_param_offset(self, param_name: str) -> int:
        # Calculate stack offset for parameter (ebp+offset)
        if not self.current_function or self.current_function not in self.function_params:
            return 8
        params = self.function_params[self.current_function]
        if param_name in params:
            index = params.index(param_name)
            return 8 + (index * 4)
        return 8

    def _load_operand(self, register: str, operand: str) -> List[str]:
        # Load operand into register
        instructions = []
        if operand.isdigit():
            instructions.append(f"    mov {register}, {operand}")
        elif self._is_parameter(operand):
            offset = self._get_param_offset(operand)
            instructions.append(f"    mov {register}, [ebp+{offset}]")
        else:
            instructions.append(f"    mov {register}, [{operand}]")
        return instructions

    def _add_operand(self, register: str, operand: str) -> List[str]:
        # Add operand to register
        instructions = []
        if operand.isdigit():
            instructions.append(f"    add {register}, {operand}")
        elif self._is_parameter(operand):
            offset = self._get_param_offset(operand)
            instructions.append(f"    add {register}, [ebp+{offset}]")
        else:
            instructions.append(f"    add {register}, [{operand}]")
        return instructions

    def _sub_operand(self, register: str, operand: str) -> List[str]:
        # Subtract operand from register
        instructions = []
        if operand.isdigit():
            instructions.append(f"    sub {register}, {operand}")
        elif self._is_parameter(operand):
            offset = self._get_param_offset(operand)
            instructions.append(f"    sub {register}, [ebp+{offset}]")
        else:
            instructions.append(f"    sub {register}, [{operand}]")
        return instructions

    def _mul_operand(self, register: str, operand: str) -> List[str]:
        # Multiply register by operand
        instructions = []
        if operand.isdigit():
            instructions.append(f"    imul {register}, {operand}")
        elif self._is_parameter(operand):
            offset = self._get_param_offset(operand)
            instructions.append(f"    imul {register}, [ebp+{offset}]")
        else:
            instructions.append(f"    imul {register}, [{operand}]")
        return instructions

    def _div_operand(self, operand: str) -> List[str]:
        # Divide eax by operand
        instructions = []
        if operand.isdigit():
            instructions.append(f"    mov ebx, {operand}")
            instructions.append(f"    idiv ebx")
        elif self._is_parameter(operand):
            offset = self._get_param_offset(operand)
            instructions.append(f"    idiv dword [ebp+{offset}]")
        else:
            instructions.append(f"    idiv dword [{operand}]")
        return instructions


if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from components.lexer import Lexer
    from components.parser import Parser
    from components.semantic import SemanticAnalyzer
    from components.tac import TACGenerator
    from components import symbols

    if len(sys.argv) < 2:
        print("Usage: python assembly_generator.py <source_file>")
        print("\nExample: python assembly_generator.py ../input.txt")
        sys.exit(1)

    source_file = sys.argv[1]

    print("\n>> ASSEMBLY GENERATOR")

    try:
        with open(source_file, 'r') as f:
            source_code = f.read()

        print("\n>> SOURCE CODE:\n")
        print(source_code)
        print()

        # Lexical phase
        lexer = Lexer()
        tokens = lexer.tokenize(source_code)
        print(f"\n[LEXER] Generated {len(tokens)} tokens")

        # Syntax phase
        sym_table = symbols.SymbolTable(max_size=50)
        parser = Parser(tokens, sym_table)
        ast = parser.parse_program()
        print(f"[PARSER] Parsed {len(ast.declarations)} declarations and {len(ast.statements)} statements")

        # Semantic phase
        analyzer = SemanticAnalyzer(sym_table)
        success = analyzer.analyze_program(ast)
        print(f"[SEMANTIC] Analyzed - {'SUCCESS' if success else f'{len(analyzer.errors)} error(s)'}")

        if not success:
            print("\nSemantic errors detected:")
            for i, error in enumerate(analyzer.errors, 1):
                print(f"  {i}. {error}")
            print("\nCannot proceed to assembly generation due to semantic errors.")
            sys.exit(1)

        # TAC generation phase
        tac_gen = TACGenerator()
        tac_lines = tac_gen.generate_tac(ast)
        print(f"[TAC] Generated {len(tac_lines)} TAC instructions")

        # Assembly generation phase
        asm_gen = AssemblyCodeGenerator()
        assembly = asm_gen.generate_assembly(tac_lines, sym_table)

        print(f"\n>> ASSEMBLY CODE ({len(assembly)} lines)\n")
        for line in assembly:
            print(line)

        print(f"\n>> Assembly generation completed: {len(assembly)} lines generated\n")

    except FileNotFoundError:
        print(f"Error: File '{source_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
