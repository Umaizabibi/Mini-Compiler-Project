from typing import List, Optional, Tuple
from .ast import (
    Token, ASTNode, ProgramNode, DeclarationNode, AssignmentNode,
    IfNode, WhileNode, ForNode, ConditionNode, ExpressionNode,
    FunctionDefNode, ReturnNode, FunctionCallNode
)


class Parser:
    def __init__(self, tokens: List[Token], symbol_table):
        # Initialize parser with tokens and symbol table
        self.tokens = tokens
        self.pos = 0
        self.symbol_table = symbol_table
        self.errors = []

    def current_token(self) -> Optional[Token]:
        # Return token at current position
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def peek_token(self, offset=1) -> Optional[Token]:
        # Look ahead at future token without consuming
        if self.pos + offset < len(self.tokens):
            return self.tokens[self.pos + offset]
        return None

    def advance_token(self):
        # Move to next token in stream
        self.pos += 1

    def expect_token(self, token_type: str, lexeme: str = None) -> bool:
        # Check if current token matches expected type and lexeme
        token = self.current_token()
        if token and token.token_type == token_type:
            if lexeme is None or token.lexeme == lexeme:
                self.advance_token()
                return True
        return False

    def parse_program(self) -> ProgramNode:
        # Entry point to parse entire program
        try:
            return self._parse_program_structure()
        except Exception as e:
            self.errors.append(f"Parse error: {e}")
            return ProgramNode(line=0, declarations=[], statements=[])

    def _parse_program_structure(self) -> ProgramNode:
        # Parse complete program structure
        functions = []
        declarations = []
        statements = []

        while self.current_token() is not None:
            token = self.current_token()

            if token.token_type == 'comment':
                self.advance_token()
                continue

            if token.token_type == 'keyword' and token.lexeme in ['int', 'float', 'void']:
                if self._is_function_definition():
                    func = self._parse_function_definition()
                    if func:
                        functions.append(func)
                else:
                    decl = self._parse_variable_declaration()
                    if decl:
                        declarations.append(decl)
            else:
                stmt = self._parse_statement()
                if stmt:
                    statements.append(stmt)

        return ProgramNode(line=0, functions=functions, declarations=declarations, statements=statements)

    def _parse_variable_declaration(self) -> Optional[DeclarationNode]:
        # Parse variable declaration statement
        type_token = self.current_token()
        var_type = type_token.lexeme
        line = type_token.line
        self.advance_token()

        identifiers = []

        while True:
            if self.current_token() and self.current_token().token_type == 'identifier':
                var_name = self.current_token().lexeme
                identifiers.append(var_name)

                success, msg = self.symbol_table.add_symbol(
                    name=var_name,
                    type_val=var_type,
                    size="4" if var_type == "int" else "8",
                    dimension="0",
                    line_of_code=str(self.current_token().line),
                    address="0x0000"
                )

                if not success and "already exists" in msg:
                    self.errors.append(f"Line {self.current_token().line}: {msg}")

                self.advance_token()

                if self.current_token() and self.current_token().token_type == 'punctuation' and self.current_token().lexeme == ',':
                    self.advance_token()
                    if not (self.current_token() and self.current_token().token_type == 'identifier'):
                        self.errors.append(f"Line {line}: Expected identifier after comma in declaration")
                        break
                    continue
                else:
                    break
            else:
                break

        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after declaration")

        return DeclarationNode(line=line, var_type=var_type, identifiers=identifiers)

    def _parse_statement(self) -> Optional[ASTNode]:
        # Parse any type of statement
        token = self.current_token()

        if not token:
            return None

        if token.token_type == 'comment':
            self.advance_token()
            return None

        if token.token_type == 'keyword' and token.lexeme == 'if':
            return self._parse_if_statement()

        elif token.token_type == 'keyword' and token.lexeme == 'while':
            return self._parse_while_statement()

        elif token.token_type == 'keyword' and token.lexeme == 'for':
            return self._parse_for_statement()

        elif token.token_type == 'keyword' and token.lexeme == 'return':
            return self._parse_return_statement()

        elif token.token_type == 'identifier':
            if self.peek_token() and self.peek_token().token_type == 'parenthesis' and self.peek_token().lexeme == '(':
                func_call = self._parse_function_call()
                return func_call
            else:
                return self._parse_assignment_statement()

        else:
            self.errors.append(f"Line {token.line}: Unexpected token '{token.lexeme}'")
            self.advance_token()
            return None

    def _parse_assignment_statement(self) -> Optional[AssignmentNode]:
        # Parse assignment statement
        var_name = self.current_token().lexeme
        line = self.current_token().line
        self.advance_token()

        if not self.symbol_table.find_symbol(var_name):
            self.errors.append(f"Line {line}: Undeclared variable '{var_name}'")

        if not self.expect_token('assign_op', '='):
            self.errors.append(f"Line {line}: Expected '=' in assignment")
            return None

        expression = self._parse_expression()

        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after assignment")

        return AssignmentNode(line=line, identifier=var_name, expression=expression)

    def _parse_if_statement(self) -> Optional[IfNode]:
        # Parse if-else statement
        line = self.current_token().line
        self.advance_token()

        if not self.expect_token('parenthesis', '('):
            self.errors.append(f"Line {line}: Expected '(' after 'if'")
            return None

        condition = self._parse_condition()

        if not self.expect_token('parenthesis', ')'):
            self.errors.append(f"Line {line}: Expected ')' after condition")

        if not self.expect_token('parenthesis', '{'):
            self.errors.append(f"Line {line}: Expected '{{' after 'if' condition")

        if_body = []
        while self.current_token() and not (self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == '}'):
            stmt = self._parse_statement()
            if stmt:
                if_body.append(stmt)

        if not self.expect_token('parenthesis', '}'):
            self.errors.append(f"Line {line}: Expected '}}' after if body")

        else_body = None
        if self.current_token() and self.current_token().token_type == 'keyword' and self.current_token().lexeme == 'else':
            self.advance_token()

            if not self.expect_token('parenthesis', '{'):
                self.errors.append(f"Line {line}: Expected '{{' after 'else'")

            else_body = []
            while self.current_token() and not (self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == '}'):
                stmt = self._parse_statement()
                if stmt:
                    else_body.append(stmt)

            if not self.expect_token('parenthesis', '}'):
                self.errors.append(f"Line {line}: Expected '}}' after else body")

        return IfNode(line=line, condition=condition, if_body=if_body, else_body=else_body)

    def _parse_while_statement(self) -> Optional[WhileNode]:
        # Parse while loop statement
        line = self.current_token().line
        self.advance_token()

        if not self.expect_token('parenthesis', '('):
            self.errors.append(f"Line {line}: Expected '(' after 'while'")
            return None

        condition = self._parse_condition()

        if not self.expect_token('parenthesis', ')'):
            self.errors.append(f"Line {line}: Expected ')' after condition")

        if not self.expect_token('parenthesis', '{'):
            self.errors.append(f"Line {line}: Expected '{{' after 'while' condition")

        body = []
        while self.current_token() and not (self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == '}'):
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        if not self.expect_token('parenthesis', '}'):
            self.errors.append(f"Line {line}: Expected '}}' after while body")

        return WhileNode(line=line, condition=condition, body=body)

    def _parse_for_statement(self) -> Optional[ForNode]:
        # Parse for loop statement
        line = self.current_token().line
        self.advance_token()

        if not self.expect_token('parenthesis', '('):
            self.errors.append(f"Line {line}: Expected '(' after 'for'")
            return None

        init_var = self.current_token().lexeme
        init_line = self.current_token().line
        self.advance_token()
        self.expect_token('assign_op', '=')
        init_expr = self._parse_expression()
        init = AssignmentNode(line=init_line, identifier=init_var, expression=init_expr)

        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after for initialization")

        condition = self._parse_condition()

        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after for condition")

        incr_var = self.current_token().lexeme
        incr_line = self.current_token().line
        self.advance_token()
        self.expect_token('assign_op', '=')
        incr_expr = self._parse_expression()
        increment = AssignmentNode(line=incr_line, identifier=incr_var, expression=incr_expr)

        if not self.expect_token('parenthesis', ')'):
            self.errors.append(f"Line {line}: Expected ')' after for header")

        if not self.expect_token('parenthesis', '{'):
            self.errors.append(f"Line {line}: Expected '{{' after 'for' header")

        body = []
        while self.current_token() and not (self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == '}'):
            stmt = self._parse_statement()
            if stmt:
                body.append(stmt)

        if not self.expect_token('parenthesis', '}'):
            self.errors.append(f"Line {line}: Expected '}}' after for body")

        return ForNode(line=line, init=init, condition=condition, increment=increment, body=body)

    def _parse_condition(self) -> ConditionNode:
        # Parse conditional expression with relational operator
        line = self.current_token().line if self.current_token() else 0

        left = self._parse_simple_expression()

        operator = None
        if self.current_token() and self.current_token().token_type == 'logical_op':
            operator = self.current_token().lexeme
            self.advance_token()
        else:
            self.errors.append(f"Line {line}: Expected relational operator in condition")
            operator = "=="

        right = self._parse_simple_expression()

        return ConditionNode(line=line, left=left, operator=operator, right=right)

    def _parse_simple_expression(self) -> ExpressionNode:
        # Parse simple expression until relational operator
        line = self.current_token().line if self.current_token() else 0
        tokens = []
        paren_depth = 0

        while self.current_token():
            token = self.current_token()

            if paren_depth == 0 and token.token_type in ['logical_op', 'punctuation'] and token.lexeme in ['==', '!=', '<', '>', '<=', '>=', ';', ')']:
                break

            if paren_depth == 0 and token.token_type == 'parenthesis' and token.lexeme in [')', '}']:
                break

            if token.token_type == 'parenthesis':
                if token.lexeme == '(':
                    paren_depth += 1
                    tokens.append(token.lexeme)
                    self.advance_token()
                    continue
                elif token.lexeme == ')':
                    if paren_depth > 0:
                        paren_depth -= 1
                        tokens.append(token.lexeme)
                        self.advance_token()
                        continue
                    else:
                        break

            if token.token_type in ['identifier', 'constant', 'arithmetic_op']:
                tokens.append(token.lexeme)
                self.advance_token()
            else:
                break

        self._validate_expression_syntax(tokens, line)

        return ExpressionNode(line=line, tokens=tokens)

    def _validate_expression_syntax(self, tokens: list, line: int) -> None:
        # Check expression for syntax errors
        if not tokens:
            self.errors.append(f"Line {line}: Empty expression")
            return

        paren_count = 0
        for tok in tokens:
            if tok == '(':
                paren_count += 1
            elif tok == ')':
                paren_count -= 1
        if paren_count != 0:
            self.errors.append(f"Line {line}: Unmatched parentheses in expression")
            return

        for i in range(len(tokens)):
            tok = tokens[i]

            if i > 0 and tok not in ['(', ')', '+', '-', '*', '/', '%']:
                prev_tok = tokens[i-1]
                if prev_tok not in ['(', ')', '+', '-', '*', '/', '%']:
                    self.errors.append(f"Line {line}: Missing operator between '{prev_tok}' and '{tok}'")
                    return

            if tok in ['+', '-', '*', '/', '%'] and i > 0:
                prev_tok = tokens[i-1]
                if prev_tok in ['+', '-', '*', '/', '%']:
                    self.errors.append(f"Line {line}: Invalid double operator '{prev_tok}{tok}'")
                    return

            if i == 0 and tok in ['+', '-', '*', '/', '%']:
                if tok not in ['+', '-']:
                    self.errors.append(f"Line {line}: Expression cannot start with operator '{tok}'")
                    return

            if i == len(tokens) - 1 and tok in ['+', '-', '*', '/', '%']:
                self.errors.append(f"Line {line}: Incomplete expression, operator at end")
                return

    def _parse_expression(self) -> ExpressionNode:
        # Parse full expression including function calls
        line = self.current_token().line if self.current_token() else 0
        tokens = []
        paren_depth = 0

        while self.current_token():
            token = self.current_token()

            # Stop at semicolons
            if token.token_type == 'punctuation' and token.lexeme == ';':
                break

            # Handle parentheses - track depth
            if token.token_type == 'parenthesis':
                if token.lexeme == '(':
                    paren_depth += 1
                    tokens.append(token.lexeme)
                    self.advance_token()
                    continue
                elif token.lexeme == ')':
                    if paren_depth > 0:
                        # This closes a paren within the expression
                        paren_depth -= 1
                        tokens.append(token.lexeme)
                        self.advance_token()
                        continue
                    else:
                        # This is a closing paren for for-loop or condition
                        break

            # Allow commas inside function calls
            if token.token_type == 'punctuation' and token.lexeme == ',' and paren_depth > 0:
                tokens.append(token.lexeme)
                self.advance_token()
                continue

            # Collect expression tokens
            if token.token_type in ['identifier', 'constant', 'arithmetic_op']:
                # Check if identifier is a function call
                if token.token_type == 'identifier' and self.peek_token() and self.peek_token().token_type == 'parenthesis' and self.peek_token().lexeme == '(':
                    # It's a function call - add as a special marker
                    func_name = token.lexeme
                    tokens.append(f"__FUNC__{func_name}")
                    self.advance_token()  # skip identifier

                    # Skip '('
                    self.advance_token()
                    paren_depth += 1
                    tokens.append('(')

                    # Now continue parsing arguments (will be captured normally)
                    continue
                else:
                    tokens.append(token.lexeme)
                    self.advance_token()
            else:
                break

        # Validate expression (skip validation if it contains function calls)
        has_func_call = any('__FUNC__' in str(t) for t in tokens)
        if not has_func_call:
            self._validate_expression_syntax(tokens, line)

        return ExpressionNode(line=line, tokens=tokens)

    def _is_function_definition(self) -> bool:
        # Check if current tokens form a function definition
        if self.peek_token(1) and self.peek_token(1).token_type == 'identifier':
            if self.peek_token(2) and self.peek_token(2).token_type == 'parenthesis' and self.peek_token(2).lexeme == '(':
                return True
        return False

    def _parse_function_definition(self) -> Optional[FunctionDefNode]:
        # Parse function definition with parameters and body
        return_type = self.current_token().lexeme
        line = self.current_token().line
        self.advance_token()

        # Get function name
        if not self.current_token() or self.current_token().token_type != 'identifier':
            self.errors.append(f"Line {line}: Expected function name")
            return None

        func_name = self.current_token().lexeme
        self.advance_token()

        # Expect '('
        if not self.expect_token('parenthesis', '('):
            self.errors.append(f"Line {line}: Expected '(' after function name")
            return None

        # Parse parameters
        parameters = self._parse_parameter_list()

        # Expect ')'
        if not self.expect_token('parenthesis', ')'):
            self.errors.append(f"Line {line}: Expected ')' after parameters")

        # Expect '{'
        if not self.expect_token('parenthesis', '{'):
            self.errors.append(f"Line {line}: Expected '{{' after function header")

        # Parse function body (declarations and statements)
        declarations = []
        statements = []

        while self.current_token() and not (self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == '}'):
            token = self.current_token()

            # Skip comments
            if token.token_type == 'comment':
                self.advance_token()
                continue

            # Check if it's a declaration
            if token.token_type == 'keyword' and token.lexeme in ['int', 'float', 'void']:
                decl = self._parse_variable_declaration()
                if decl:
                    declarations.append(decl)
            else:
                # Parse statement
                stmt = self._parse_statement()
                if stmt:
                    statements.append(stmt)

        # Expect '}'
        if not self.expect_token('parenthesis', '}'):
            self.errors.append(f"Line {line}: Expected '}}' after function body")

        return FunctionDefNode(
            line=line,
            return_type=return_type,
            name=func_name,
            parameters=parameters,
            declarations=declarations,
            statements=statements
        )

    def _parse_parameter_list(self) -> List[Tuple[str, str]]:
        # Parse function parameter list
        parameters = []

        if self.current_token() and self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == ')':
            return parameters

        while True:
            if not self.current_token() or self.current_token().token_type != 'keyword':
                break

            param_type = self.current_token().lexeme
            if param_type not in ['int', 'float', 'void']:
                break

            self.advance_token()

            if not self.current_token() or self.current_token().token_type != 'identifier':
                self.errors.append(f"Line {self.current_token().line if self.current_token() else 0}: Expected parameter name")
                break

            param_name = self.current_token().lexeme
            parameters.append((param_type, param_name))
            self.advance_token()

            # Check for comma (more parameters)
            if self.current_token() and self.current_token().token_type == 'punctuation' and self.current_token().lexeme == ',':
                self.advance_token()
                continue
            else:
                break

        return parameters

    def _parse_function_call(self) -> Optional[FunctionCallNode]:
        # Parse function call statement
        func_name = self.current_token().lexeme
        line = self.current_token().line
        self.advance_token()

        # Expect '('
        if not self.expect_token('parenthesis', '('):
            self.errors.append(f"Line {line}: Expected '(' after function name")
            return None

        # Parse arguments
        arguments = self._parse_argument_list()

        # Expect ')'
        if not self.expect_token('parenthesis', ')'):
            self.errors.append(f"Line {line}: Expected ')' after arguments")

        # Expect ';'
        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after function call")

        return FunctionCallNode(line=line, name=func_name, arguments=arguments)

    def _parse_argument_list(self) -> List[ExpressionNode]:
        # Parse function argument list
        arguments = []

        if self.current_token() and self.current_token().token_type == 'parenthesis' and self.current_token().lexeme == ')':
            return arguments

        while True:
            arg_expr = self._parse_simple_expression()
            arguments.append(arg_expr)

            if self.current_token() and self.current_token().token_type == 'punctuation' and self.current_token().lexeme == ',':
                self.advance_token()
                continue
            else:
                break

        return arguments

    def _parse_return_statement(self) -> Optional[ReturnNode]:
        # Parse return statement
        line = self.current_token().line
        self.advance_token()

        expression = None
        if self.current_token() and self.current_token().token_type != 'punctuation':
            expression = self._parse_expression()

        if not self.expect_token('punctuation', ';'):
            self.errors.append(f"Line {line}: Expected ';' after return statement")

        return ReturnNode(line=line, expression=expression)


if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from components.lexer import Lexer
    from components import symbols

    if len(sys.argv) < 2:
        print("Usage: python parser.py <source_file>")
        print("\nExample: python parser.py ../input.txt")
        sys.exit(1)

    source_file = sys.argv[1]

    print("\n>> PARSER")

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

        print(f"\n>> PARSER RESULT\n")
        if parser.errors:
            print(f"Errors detected: {len(parser.errors)}")
            for i, error in enumerate(parser.errors, 1):
                print(f"  {i}. {error}")
        else:
            print(f"SUCCESS - No syntax errors")
            print(f"  Declarations: {len(ast.declarations)}")
            print(f"  Statements: {len(ast.statements)}")

        print("\n>> SYMBOL TABLE")
        sym_table.display_table()

    except FileNotFoundError:
        print(f"Error: File '{source_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
