from typing import List
from .ast import (
    ASTNode, ProgramNode, AssignmentNode, IfNode, WhileNode, ForNode, ConditionNode,
    FunctionDefNode, ReturnNode, FunctionCallNode
)


class ExpressionTACGenerator:
    def __init__(self):
        # Initialize TAC generator for expressions
        self.temp_count = 0
        self.code_lines = []
        self.expression_map = {}

        # Operator precedence table
        self.precedence = {
            '+': 4, '-': 4,
            '*': 5, '/': 5, '%': 5,
            'uminus': 6,
            '^': 7
        }
        self.right_associative = {'^'}
        self.operators = set('+-*/%^x')
        self.commutative = {'+', '*'}

    def _create_temporary(self):
        # Generate new temporary variable
        self.temp_count += 1
        return f"T{self.temp_count}"

    def add_code_line(self, result, operator, operand1, operand2=None):
        # Add TAC instruction to output
        if operand2 is None:
            self.code_lines.append(f"{result} = {operator} {operand1}")
        else:
            self.code_lines.append(f"{result} = {operand1} {operator} {operand2}")

    def tokenize(self, expression):
        # Break expression into tokens
        tokens = []
        i = 0
        expression = expression.replace(' ', '')
        length = len(expression)

        while i < length:
            char = expression[i]
            if char.isalnum() or char in '_.':
                start = i
                while i < length and (expression[i].isalnum() or expression[i] in '_.'):
                    i += 1
                tokens.append(expression[start:i])
            elif char in self.operators or char in '()':
                tokens.append(char)
                i += 1
            else:
                i += 1

        return tokens

    def infix_to_postfix(self, tokens):
        # Convert infix expression to postfix notation
        output = []
        stack = []

        for i, token in enumerate(tokens):
            if token == '(':
                stack.append(token)
            elif token == ')':
                while stack and stack[-1] != '(':
                    output.append(stack.pop())
                if stack:
                    stack.pop()
            elif token in self.operators:
                # Handle unary minus
                if token == '-' and (i == 0 or tokens[i - 1] in self.operators or tokens[i - 1] == '('):
                    stack.append('uminus')
                else:
                    actual_token = '*' if token == 'x' else token
                    token_prec = self.precedence.get(actual_token, 5)

                    while (stack and stack[-1] != '(' and stack[-1] in self.precedence):
                        stack_prec = self.precedence[stack[-1]]
                        if stack_prec > token_prec or (stack_prec == token_prec and actual_token not in self.right_associative):
                            output.append(stack.pop())
                        else:
                            break
                    stack.append(token)
            else:
                output.append(token)

        while stack:
            output.append(stack.pop())

        return output

    def generate_tac(self, postfix):
        # Generate TAC from postfix expression
        stack = []

        for token in postfix:
            if token == 'uminus':
                if not stack:
                    raise ValueError("Unary '-' missing operand")
                operand = stack.pop()
                expr_key = f"uminus {operand}"

                existing_temp = self.expression_map.get(expr_key)
                if existing_temp:
                    stack.append(existing_temp)
                else:
                    temp = self._create_temporary()
                    self.add_code_line(temp, 'uminus', operand)
                    self.expression_map[expr_key] = temp
                    stack.append(temp)
            elif token in self.operators:
                if len(stack) < 2:
                    raise ValueError(f"Operator '{token}' missing operand")
                operand2 = stack.pop()
                operand1 = stack.pop()

                compare_op = '*' if token == 'x' else token
                expr_key = f"{operand1} {compare_op} {operand2}"

                # Check for common subexpressions
                existing_temp = self.expression_map.get(expr_key)
                if not existing_temp and compare_op in self.commutative:
                    existing_temp = self.expression_map.get(f"{operand2} {compare_op} {operand1}")

                if existing_temp:
                    stack.append(existing_temp)
                else:
                    temp = self._create_temporary()
                    self.add_code_line(temp, token, operand1, operand2)
                    self.expression_map[expr_key] = temp
                    stack.append(temp)
            else:
                stack.append(token)

        if len(stack) != 1:
            raise ValueError("Malformed expression")

        return stack[0]

    def process_expression(self, expression, verbose=True):
        self.temp_count = 0
        self.code_lines = []
        self.expression_map = {}

        if '=' in expression:
            left_side, right_side = map(str.strip, expression.split('=', 1))
            if '=' in right_side:
                raise ValueError("Only single assignment supported")

            tokens = self.tokenize(right_side)
            postfix = self.infix_to_postfix(tokens)
            result = self.generate_tac(postfix)
            self.code_lines.append(f"{left_side} = {result}")
        else:
            tokens = self.tokenize(expression)
            postfix = self.infix_to_postfix(tokens)
            result = self.generate_tac(postfix)

        return self.code_lines


class TACGenerator:
    def __init__(self):
        # Initialize TAC generator for full programs
        self.expr_generator = ExpressionTACGenerator()
        self.tac_lines = []
        self.label_count = 0
        self.temp_count = 0

    def _create_label(self) -> str:
        # Create new label for jumps
        self.label_count += 1
        return f"L{self.label_count}"

    def _create_temporary(self) -> str:
        # Create new temporary variable
        self.temp_count += 1
        return f"T{self.temp_count}"

    def generate_tac(self, ast: ProgramNode) -> List[str]:
        # Generate TAC for entire program
        self.tac_lines = []
        self.label_count = 0
        self.temp_count = 0

        for func in ast.functions:
            self._generate_function(func)

        for stmt in ast.statements:
            self._generate_statement(stmt)

        return self.tac_lines

    def _generate_statement(self, stmt: ASTNode):
        if isinstance(stmt, AssignmentNode):
            self._generate_assignment(stmt)
        elif isinstance(stmt, IfNode):
            self._generate_if(stmt)
        elif isinstance(stmt, WhileNode):
            self._generate_while(stmt)
        elif isinstance(stmt, ForNode):
            self._generate_for(stmt)
        elif isinstance(stmt, ReturnNode):
            self._generate_return(stmt)
        elif isinstance(stmt, FunctionCallNode):
            self._generate_function_call_stmt(stmt)

    def _generate_assignment(self, node: AssignmentNode):
        expr_str = ' '.join(node.expression.tokens)

        if not expr_str.strip():
            return

        expr_str = self._process_function_calls(expr_str)

        try:
            code_lines = self.expr_generator.process_expression(f"{node.identifier} = {expr_str}", verbose=False)
            self.tac_lines.extend(code_lines)

            # Sync temp counter
            for line in code_lines:
                if line.startswith('T'):
                    temp_num = int(line[1:line.index(' ')])
                    if temp_num > self.temp_count:
                        self.temp_count = temp_num
        except Exception:
            self.tac_lines.append(f"{node.identifier} = {expr_str}")

    def _generate_condition(self, cond: ConditionNode, true_label: str, false_label: str):
        left_expr = ' '.join(cond.left.tokens)
        right_expr = ' '.join(cond.right.tokens)

        temp = self._create_temporary()
        self.tac_lines.append(f"{temp} = {left_expr} {cond.operator} {right_expr}")
        self.tac_lines.append(f"if {temp} goto {true_label}")
        self.tac_lines.append(f"goto {false_label}")

    def _generate_if(self, node: IfNode):
        true_label = self._create_label()
        false_label = self._create_label()
        end_label = self._create_label()

        self._generate_condition(node.condition, true_label, false_label)

        self.tac_lines.append(f"{true_label}:")
        for stmt in node.if_body:
            self._generate_statement(stmt)
        self.tac_lines.append(f"goto {end_label}")

        self.tac_lines.append(f"{false_label}:")
        if node.else_body:
            for stmt in node.else_body:
                self._generate_statement(stmt)

        self.tac_lines.append(f"{end_label}:")

    def _generate_while(self, node: WhileNode):
        start_label = self._create_label()
        true_label = self._create_label()
        end_label = self._create_label()

        self.tac_lines.append(f"{start_label}:")
        self._generate_condition(node.condition, true_label, end_label)

        self.tac_lines.append(f"{true_label}:")
        for stmt in node.body:
            self._generate_statement(stmt)
        self.tac_lines.append(f"goto {start_label}")

        self.tac_lines.append(f"{end_label}:")

    def _generate_for(self, node: ForNode):
        self._generate_assignment(node.init)

        start_label = self._create_label()
        true_label = self._create_label()
        end_label = self._create_label()

        self.tac_lines.append(f"{start_label}:")
        self._generate_condition(node.condition, true_label, end_label)

        self.tac_lines.append(f"{true_label}:")
        for stmt in node.body:
            self._generate_statement(stmt)

        self._generate_assignment(node.increment)
        self.tac_lines.append(f"goto {start_label}")

        self.tac_lines.append(f"{end_label}:")

    def _generate_function(self, func: FunctionDefNode):
        self.tac_lines.append(f"FUNC {func.name}:")

        for param_type, param_name in func.parameters:
            self.tac_lines.append(f"PARAM {param_type} {param_name}")

        for stmt in func.statements:
            self._generate_statement(stmt)

        self.tac_lines.append(f"ENDFUNC")

    def _generate_return(self, node: ReturnNode):
        if node.expression:
            expr_str = ' '.join(node.expression.tokens)
            expr_str = self._process_function_calls(expr_str)
            self.tac_lines.append(f"RETURN {expr_str}")
        else:
            self.tac_lines.append(f"RETURN")

    def _generate_function_call_stmt(self, node: FunctionCallNode):
        for arg in reversed(node.arguments):
            arg_str = ' '.join(arg.tokens)
            self.tac_lines.append(f"PUSH {arg_str}")

        self.tac_lines.append(f"CALL {node.name}")

        if node.arguments:
            bytes_to_clean = len(node.arguments) * 4
            self.tac_lines.append(f"POP {bytes_to_clean}")

    def _process_function_calls(self, expr_str: str) -> str:
        import re

        pattern = r'__FUNC__(\w+)\s*\(\s*([^)]*)\s*\)'
        matches = list(re.finditer(pattern, expr_str))

        for match in reversed(matches):
            func_name = match.group(1)
            args = match.group(2).strip()

            temp = self._create_temporary()

            if args:
                arg_list = [arg.strip() for arg in args.split(',')]
                for arg in reversed(arg_list):
                    self.tac_lines.append(f"PUSH {arg}")

            self.tac_lines.append(f"CALL {func_name}")

            if args:
                arg_count = len([arg.strip() for arg in args.split(',')])
                bytes_to_clean = arg_count * 4
                self.tac_lines.append(f"POP {bytes_to_clean}")

            self.tac_lines.append(f"{temp} = RETVAL")

            expr_str = expr_str[:match.start()] + temp + expr_str[match.end():]

        return expr_str


if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from components.lexer import Lexer
    from components.parser import Parser
    from components import symbols

    if len(sys.argv) < 2:
        print("Usage: python tac.py <source_file>")
        print("\nExample: python tac.py ../input.txt")
        sys.exit(1)

    source_file = sys.argv[1]

    print("\n>> TAC GENERATOR")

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

        # TAC generation phase
        tac_gen = TACGenerator()
        tac_lines = tac_gen.generate_tac(ast)

        print(f"\n>> TAC CODE ({len(tac_lines)} instructions)\n")
        for i, instruction in enumerate(tac_lines, 1):
            print(f"  {i:3}. {instruction}")

        print(f"\n>> TAC generation completed: {len(tac_lines)} instructions generated\n")

    except FileNotFoundError:
        print(f"Error: File '{source_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
