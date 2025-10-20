from .ast import (
    ASTNode, ProgramNode, AssignmentNode, IfNode, WhileNode, ForNode,
    ConditionNode, ExpressionNode, FunctionDefNode, ReturnNode, FunctionCallNode
)


class SemanticAnalyzer:
    def __init__(self, symbol_table):
        # Initialize semantic analyzer with symbol table
        self.symbol_table = symbol_table
        self.errors = []
        self.current_function = None

    def analyze_program(self, ast: ProgramNode) -> bool:
        # Validate semantic correctness of entire program
        self.errors = []

        for func in ast.functions:
            success, msg = self.symbol_table.add_function(
                func.name, func.return_type, func.parameters, func.line
            )
            if not success:
                self.errors.append(f"Line {func.line}: {msg}")

        for func in ast.functions:
            self._validate_function_definition(func)

        for stmt in ast.statements:
            self._validate_statement(stmt)

        return len(self.errors) == 0

    def _validate_function_definition(self, func: FunctionDefNode):
        # Validate function body and return statements
        old_function = self.current_function
        self.current_function = func

        for stmt in func.statements:
            self._validate_statement(stmt)

        if func.return_type != 'void':
            has_return = any(isinstance(stmt, ReturnNode) for stmt in func.statements)
            if not has_return:
                self.errors.append(f"Line {func.line}: Non-void function '{func.name}' must have a return statement")

        self.current_function = old_function

    def _validate_statement(self, stmt: ASTNode):
        # Validate statement based on type
        if isinstance(stmt, AssignmentNode):
            self._validate_assignment(stmt)
        elif isinstance(stmt, IfNode):
            self._validate_if_statement(stmt)
        elif isinstance(stmt, WhileNode):
            self._validate_while_loop(stmt)
        elif isinstance(stmt, ForNode):
            self._validate_for_loop(stmt)
        elif isinstance(stmt, ReturnNode):
            self._validate_return_statement(stmt)
        elif isinstance(stmt, FunctionCallNode):
            self._validate_function_call(stmt)

    def _validate_assignment(self, node: AssignmentNode):
        # Check assignment to declared variable
        symbol = self.symbol_table.find_symbol(node.identifier)
        if not symbol:
            self.errors.append(f"Line {node.line}: Variable '{node.identifier}' not declared")
            return

        self._validate_expression(node.expression)

    def _validate_expression(self, expr: ExpressionNode):
        # Validate variables and function calls in expression
        i = 0
        while i < len(expr.tokens):
            token = expr.tokens[i]

            if isinstance(token, str) and token.startswith('__FUNC__'):
                func_name = token.replace('__FUNC__', '')
                if not self.symbol_table.has_function(func_name):
                    self.errors.append(f"Line {expr.line}: Function '{func_name}' not declared")
                    i += 1
                    continue

                if i + 1 < len(expr.tokens) and expr.tokens[i + 1] == '(':
                    arg_count = 0
                    paren_depth = 0
                    j = i + 1
                    has_content = False

                    while j < len(expr.tokens):
                        if expr.tokens[j] == '(':
                            paren_depth += 1
                        elif expr.tokens[j] == ')':
                            paren_depth -= 1
                            if paren_depth == 0:
                                if has_content:
                                    arg_count += 1
                                break
                        elif expr.tokens[j] == ',' and paren_depth == 1:
                            arg_count += 1
                            has_content = False
                            j += 1
                            continue
                        elif paren_depth > 0 and expr.tokens[j] not in ['(', ')']:
                            has_content = True
                        j += 1

                    # Validate argument count
                    func_info = self.symbol_table.find_function(func_name)
                    expected_params = len(func_info['parameters'])
                    if expected_params != arg_count:
                        self.errors.append(
                            f"Line {expr.line}: Function '{func_name}' expects {expected_params} arguments, got {arg_count}"
                        )

                    i = j + 1
                    continue

                i += 1
                continue

            if token.isidentifier():
                if not self.symbol_table.find_symbol(token):
                    if self.current_function:
                        param_names = [p[1] for p in self.current_function.parameters]
                        if token not in param_names:
                            self.errors.append(f"Line {expr.line}: Variable '{token}' not declared")
                    else:
                        self.errors.append(f"Line {expr.line}: Variable '{token}' not declared")

            i += 1

    def _validate_condition(self, cond: ConditionNode):
        # Validate condition expressions
        self._validate_expression(cond.left)
        self._validate_expression(cond.right)

    def _validate_if_statement(self, node: IfNode):
        # Validate if statement
        self._validate_condition(node.condition)
        for stmt in node.if_body:
            self._validate_statement(stmt)
        if node.else_body:
            for stmt in node.else_body:
                self._validate_statement(stmt)

    def _validate_while_loop(self, node: WhileNode):
        # Validate while loop
        self._validate_condition(node.condition)
        for stmt in node.body:
            self._validate_statement(stmt)

    def _validate_for_loop(self, node: ForNode):
        # Validate for loop
        self._validate_assignment(node.init)
        self._validate_condition(node.condition)
        self._validate_assignment(node.increment)
        for stmt in node.body:
            self._validate_statement(stmt)

    def _validate_return_statement(self, node: ReturnNode):
        # Validate return statement type matches function
        if not self.current_function:
            self.errors.append(f"Line {node.line}: Return statement outside function")
            return

        if node.expression and self.current_function.return_type == 'void':
            self.errors.append(f"Line {node.line}: Void function cannot return a value")
        elif not node.expression and self.current_function.return_type != 'void':
            self.errors.append(f"Line {node.line}: Non-void function must return a value")

        if node.expression:
            self._validate_expression(node.expression)

    def _validate_function_call(self, node: FunctionCallNode):
        # Validate function call arguments
        if not self.symbol_table.has_function(node.name):
            self.errors.append(f"Line {node.line}: Function '{node.name}' not declared")
            return

        func_info = self.symbol_table.find_function(node.name)
        expected_params = len(func_info['parameters'])
        actual_args = len(node.arguments)
        if expected_params != actual_args:
            self.errors.append(
                f"Line {node.line}: Function '{node.name}' expects {expected_params} arguments, got {actual_args}"
            )


if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from components.lexer import Lexer
    from components.parser import Parser
    from components import symbols

    if len(sys.argv) < 2:
        print("Usage: python semantic_analyzer.py <source_file>")
        print("\nExample: python semantic_analyzer.py ../input.txt")
        sys.exit(1)

    source_file = sys.argv[1]

    print("\n>> SEMANTIC ANALYZER")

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

        print(f"\n>> SEMANTIC ANALYZER RESULT\n")
        if analyzer.errors:
            print(f"Semantic errors detected: {len(analyzer.errors)}")
            for i, error in enumerate(analyzer.errors, 1):
                print(f"  {i}. {error}")
        else:
            print(f"SUCCESS - No semantic errors detected")

        print("\n>> SYMBOL TABLE")
        sym_table.display_table()

        print(f"\n>> RESULT: {'SUCCESS' if success else 'FAILED'}\n")
        if not success:
            print(f"Semantic analysis failed with {len(analyzer.errors)} error(s)")

    except FileNotFoundError:
        print(f"Error: File '{source_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
