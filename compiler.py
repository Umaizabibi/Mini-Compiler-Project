from components.lexer import Lexer
from components.parser import Parser
from components.semantic import SemanticAnalyzer
from components.tac import TACGenerator
from components.assembly import AssemblyCodeGenerator
from components import symbols
from components.ast import (
    ProgramNode, FunctionDefNode, DeclarationNode,
    AssignmentNode, IfNode, WhileNode, ForNode,
    ReturnNode, FunctionCallNode, ConditionNode, ExpressionNode
)


class MiniCompiler:
    def __init__(self):
        # Initialize compiler components and storage
        self.lexer = Lexer()
        self.symbol_table = symbols.SymbolTable(max_size=50)
        self.parser = None
        self.semantic_analyzer = None
        self.tac_generator = TACGenerator()
        self.code_generator = AssemblyCodeGenerator()

        self.tokens = []
        self.ast = None
        self.tac_code = []
        self.assembly_code = []
        self.errors = []

    def compile_source(self, source_code: str, verbose=True) -> bool:
        # Run all 5 compilation phases and return success status
        success = True

        self.tokens = self.lexer.tokenize(source_code)
        if verbose:
            self._display_tokens()

        if not self.tokens:
            self.errors.append("Lexical analysis failed")
            return False

        self.parser = Parser(self.tokens, self.symbol_table)
        self.ast = self.parser.parse_program()

        if self.parser.errors:
            self.errors.extend(self.parser.errors)
            success = False

        if verbose:
            self._display_ast()
            self._display_symbol_table()

        self.semantic_analyzer = SemanticAnalyzer(self.symbol_table)
        self.semantic_analyzer.analyze_program(self.ast)

        if self.semantic_analyzer.errors:
            self.errors.extend(self.semantic_analyzer.errors)
            success = False

        if verbose:
            self._display_semantic_results()

        self.tac_code = self.tac_generator.generate_tac(self.ast)
        if verbose:
            self._display_tac()
        self._save_tac()

        self.assembly_code = self.code_generator.generate_assembly(self.tac_code, self.symbol_table)
        if verbose:
            self._display_assembly()
        self._save_assembly()

        if verbose:
            print("\n>> COMPILATION RESULT")
            if success and not self.errors:
                print("   Status: SUCCESS\n")
            else:
                print(f"   Status: FAILED ({len(self.errors)} errors)\n")
                for i, error in enumerate(self.errors, 1):
                    print(f"  {i}. {error}")
                print()

        return success and not self.errors

    def _display_tokens(self):
        # Display all tokens from lexical analysis
        print("\n>> PHASE 1: LEXICAL ANALYSIS")
        print(f"   Total Tokens: {len(self.tokens)}\n")

        print(f"  {'Line':<4} | {'Lexeme':<15} | {'Token Type'}")
        print("  " + "-"*42)

        for tok in self.tokens:
            print(f"  {tok.line:3} | {tok.lexeme:15} | {tok.token_type}")

    def _display_ast(self):
        # Display AST structure and syntax analysis results
        print("\n>> PHASE 2: SYNTAX ANALYSIS")

        if self.parser.errors:
            print(f"Syntax Errors: {len(self.parser.errors)}")
            for error in self.parser.errors:
                print(f"  - {error}")
        else:
            print(f"Functions: {len(self.ast.functions)}")
            print(f"Declarations: {len(self.ast.declarations)}")
            print(f"Statements: {len(self.ast.statements)}")

            print("\nAST Tree:\n")
            self._render_tree(self.ast, "", True)

    def _display_symbol_table(self):
        # Display all symbols in the symbol table
        print("\n>> SYMBOL TABLE")
        print(f"   Total Symbols: {self.symbol_table.total_symbols}\n")

        if self.symbol_table.total_symbols > 0:
            print(f"  {'Name':<12} | {'Type':<8} | {'Size':<6} | {'Dim':<5} | {'Line':<6} | {'Address':<8}")
            print("  " + "-"*66)
            for symbol in self.symbol_table.symbols.values():
                print(f"  {symbol.name:<12} | {symbol.type:<8} | {symbol.size:<6} | {symbol.dimension:<5} | {symbol.line_of_code:<6} | {symbol.address:<8}")
        else:
            print("  (empty)")

    def _display_semantic_results(self):
        # Display semantic analysis errors or success
        print("\n>> PHASE 3: SEMANTIC ANALYSIS")

        if self.semantic_analyzer.errors:
            print(f"Errors Found: {len(self.semantic_analyzer.errors)}\n")
            for error in self.semantic_analyzer.errors:
                print(f"  - {error}")
        else:
            print("Status: No errors - Type checking passed")

    def _display_tac(self):
        # Display generated three-address code
        print("\n>> PHASE 4: INTERMEDIATE CODE (TAC)")
        print(f"   Total Instructions: {len(self.tac_code)}\n")

        for i, instruction in enumerate(self.tac_code, 1):
            print(f"  {i:3}. {instruction}")

    def _display_assembly(self):
        # Display generated assembly code
        print("\n>> PHASE 5: ASSEMBLY CODE")

        non_empty = [line for line in self.assembly_code if line.strip()]
        print(f"   Total Instructions: {len(non_empty)}\n")

        for line in self.assembly_code:
            if line.strip():
                print(f"  {line}")

    def _save_tac(self):
        # Save TAC to output.tac file
        try:
            with open('output.tac', 'w') as f:
                for instruction in self.tac_code:
                    f.write(instruction + '\n')
            print("   TAC saved to: output.tac")
        except Exception as e:
            print(f"   Warning: Could not save TAC file - {str(e)}")

    def _save_assembly(self):
        # Save assembly code to output.asm file
        try:
            with open('output.asm', 'w') as f:
                for line in self.assembly_code:
                    f.write(line + '\n')
            print("   Assembly saved to: output.asm")
        except Exception as e:
            print(f"   Warning: Could not save assembly file - {str(e)}")

    def _render_tree(self, node, prefix="", is_last=True):
        # Recursively print AST tree structure
        if node is None:
            return

        connector = "`-- " if is_last else "|-- "
        print(f"{prefix}{connector}{self._get_node_display_name(node)}")

        children = self._get_node_children(node)

        new_prefix = prefix + ("    " if is_last else "|   ")
        for i, child in enumerate(children):
            is_last_child = (i == len(children) - 1)
            self._render_tree(child, new_prefix, is_last_child)

    def _get_node_display_name(self, node):
        # Get display name for AST node
        if isinstance(node, ProgramNode):
            return "Program"
        elif isinstance(node, FunctionDefNode):
            params = ', '.join([f"{t} {n}" for t, n in node.parameters])
            return f"Function: {node.return_type} {node.name}({params})"
        elif isinstance(node, DeclarationNode):
            vars_str = ', '.join(node.identifiers)
            return f"Declaration: {node.var_type} {vars_str}"
        elif isinstance(node, AssignmentNode):
            return f"Assignment: {node.identifier} ="
        elif isinstance(node, IfNode):
            return "If Statement"
        elif isinstance(node, WhileNode):
            return "While Loop"
        elif isinstance(node, ForNode):
            return "For Loop"
        elif isinstance(node, ReturnNode):
            return "Return"
        elif isinstance(node, FunctionCallNode):
            return f"Call: {node.name}()"
        elif isinstance(node, ConditionNode):
            return f"Condition: {node.operator}"
        elif isinstance(node, ExpressionNode):
            if node.tokens:
                expr_str = ' '.join(str(t.lexeme if hasattr(t, 'lexeme') else t) for t in node.tokens[:5])
                if len(node.tokens) > 5:
                    expr_str += "..."
                return f"Expression: {expr_str}"
            return "Expression"
        else:
            return type(node).__name__

    def _get_node_children(self, node):
        # Get child nodes from an AST node
        children = []

        if isinstance(node, ProgramNode):
            children.extend(node.functions)
            children.extend(node.declarations)
            children.extend(node.statements)
        elif isinstance(node, FunctionDefNode):
            children.extend(node.declarations)
            children.extend(node.statements)
        elif isinstance(node, IfNode):
            if node.condition:
                children.append(node.condition)
            children.extend(node.if_body or [])
            children.extend(node.else_body or [])
        elif isinstance(node, WhileNode):
            if node.condition:
                children.append(node.condition)
            children.extend(node.body or [])
        elif isinstance(node, ForNode):
            if node.init:
                children.append(node.init)
            if node.condition:
                children.append(node.condition)
            if node.increment:
                children.append(node.increment)
            children.extend(node.body or [])
        elif isinstance(node, AssignmentNode):
            if node.expression:
                children.append(node.expression)
        elif isinstance(node, ConditionNode):
            if node.left:
                children.append(node.left)
            if node.right:
                children.append(node.right)
        elif isinstance(node, FunctionCallNode):
            children.extend(node.arguments or [])
        elif isinstance(node, ReturnNode):
            if node.expression:
                children.append(node.expression)

        return children


def main():
    # Main entry point for compiler with user interaction
    print("\n>> MINI COMPILER \n")

    print("Choose input mode:")
    print("1. Load from file")
    print("2. Enter code manually")

    choice = input("\nYour choice (1 or 2): ").strip()

    source_code = ""
    source_name = ""

    if choice == '1':
        filename = input("Enter filename (default: input.txt): ").strip()
        if not filename:
            filename = "input.txt"
        try:
            with open(filename, 'r') as f:
                source_code = f.read()
            source_name = filename
        except FileNotFoundError:
            print(f"Error: File '{filename}' not found")
            return
    elif choice == '2':
        print("\nEnter your code (type 'END' on a new line when done):")
        lines = []
        while True:
            try:
                line = input()
                if line.strip() == 'END':
                    break
                lines.append(line)
            except EOFError:
                break
        source_code = '\n'.join(lines)
        source_name = "Manual Input"
    else:
        print("Invalid choice. Please select 1 or 2.")
        return

    if not source_code.strip():
        print("No source code provided")
        return

    print(f"\n>> SOURCE CODE: {source_name}\n")
    for i, line in enumerate(source_code.split('\n'), 1):
        print(f"  {i:3} | {line}")
    print()

    compiler = MiniCompiler()
    compiler.compile_source(source_code, verbose=True)


if __name__ == "__main__":
    main()
