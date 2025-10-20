from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class ASTNode:
    line: int = 0


@dataclass
class ProgramNode(ASTNode):
    functions: List['FunctionDefNode'] = field(default_factory=list)
    declarations: List['DeclarationNode'] = field(default_factory=list)
    statements: List['StatementNode'] = field(default_factory=list)
    line: int = 0


@dataclass
class DeclarationNode(ASTNode):
    var_type: str = ""
    identifiers: List[str] = field(default_factory=list)
    line: int = 0


@dataclass
class AssignmentNode(ASTNode):
    identifier: str = ""
    expression: 'ExpressionNode' = None
    line: int = 0


@dataclass
class IfNode(ASTNode):
    condition: 'ConditionNode' = None
    if_body: List['StatementNode'] = field(default_factory=list)
    else_body: Optional[List['StatementNode']] = None
    line: int = 0


@dataclass
class WhileNode(ASTNode):
    condition: 'ConditionNode' = None
    body: List['StatementNode'] = field(default_factory=list)
    line: int = 0


@dataclass
class ForNode(ASTNode):
    init: 'AssignmentNode' = None
    condition: 'ConditionNode' = None
    increment: 'AssignmentNode' = None
    body: List['StatementNode'] = field(default_factory=list)
    line: int = 0


@dataclass
class ConditionNode(ASTNode):
    left: 'ExpressionNode' = None
    operator: str = ""
    right: 'ExpressionNode' = None
    line: int = 0


@dataclass
class ExpressionNode(ASTNode):
    tokens: List[str] = field(default_factory=list)
    line: int = 0


@dataclass
class FunctionDefNode(ASTNode):
    return_type: str = ""
    name: str = ""
    parameters: List[tuple] = field(default_factory=list)
    declarations: List['DeclarationNode'] = field(default_factory=list)
    statements: List['StatementNode'] = field(default_factory=list)
    line: int = 0


@dataclass
class ReturnNode(ASTNode):
    expression: Optional['ExpressionNode'] = None
    line: int = 0


@dataclass
class FunctionCallNode(ASTNode):
    name: str = ""
    arguments: List['ExpressionNode'] = field(default_factory=list)
    line: int = 0


@dataclass
class Token:
    line: int = 0
    lexeme: str = ""
    token_type: str = ""

    def __repr__(self):
        return f"Token({self.line}, '{self.lexeme}', {self.token_type})"
