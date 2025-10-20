class SymbolInfo:
    def __init__(self, name, type_val, size, dimension, line_of_code, address):
        # Initialize symbol with all attributes
        self.name = name
        self.type = type_val
        self.size = size
        self.dimension = dimension
        self.line_of_code = line_of_code
        self.address = address

    def __str__(self):
        return f"({self.name}, {self.type}, {self.size}, {self.dimension}, {self.line_of_code}, {self.address})"


class SymbolTable:
    def __init__(self, max_size=10):
        # Initialize empty symbol table
        self.symbols = {}
        self.functions = {}
        self.total_symbols = 0

    def add_symbol(self, name, type_val, size, dimension, line_of_code, address):
        # Add new symbol to table
        if name in self.symbols:
            return False, f"Symbol '{name}' already exists. Use update() to modify."

        new_symbol = SymbolInfo(name, type_val, size, dimension, line_of_code, address)
        self.symbols[name] = new_symbol
        self.total_symbols += 1
        return True, f"Symbol '{name}' inserted successfully"

    def find_symbol(self, name):
        # Find symbol by name
        return self.symbols.get(name)

    def remove_symbol(self, name):
        # Remove symbol from table
        if name in self.symbols:
            del self.symbols[name]
            self.total_symbols -= 1
            return True, f"Symbol '{name}' deleted successfully"
        return False, f"Symbol '{name}' not found"

    def update_symbol(self, name, new_type=None, new_size=None, new_dimension=None,
               new_line_of_code=None, new_address=None):
        # Update existing symbol attributes
        symbol = self.find_symbol(name)
        if not symbol:
            return False, f"Symbol '{name}' not found"

        if new_type is not None and new_type.strip():
            symbol.type = new_type
        if new_size is not None and new_size.strip():
            symbol.size = new_size
        if new_dimension is not None and new_dimension.strip():
            symbol.dimension = new_dimension
        if new_line_of_code is not None and new_line_of_code.strip():
            symbol.line_of_code = new_line_of_code
        if new_address is not None and new_address.strip():
            symbol.address = new_address

        return True, f"Symbol '{name}' updated successfully"

    def display_table(self):
        # Display all symbols in table
        print(f"   Total Symbols: {self.total_symbols}\n")

        if self.total_symbols == 0:
            print("   (empty)\n")
            return

        print(f"  {'Name':<12} | {'Type':<8} | {'Size':<6} | {'Dim':<5} | {'Line':<6} | {'Address':<8}")
        print("  " + "-"*66)

        for symbol in self.symbols.values():
            print(f"  {symbol.name:<12} | {symbol.type:<8} | {symbol.size:<6} | "
                  f"{symbol.dimension:<5} | {symbol.line_of_code:<6} | {symbol.address:<8}")
        print()

    def get_all_symbols(self):
        # Return all symbols as list
        return [(0, symbol) for symbol in self.symbols.values()]

    def add_function(self, name, return_type, parameters, line):
        # Add function definition to table
        if name in self.functions:
            return False, f"Function '{name}' already defined"

        self.functions[name] = {
            'return_type': return_type,
            'parameters': parameters,
            'line': line
        }
        return True, f"Function '{name}' added successfully"

    def has_function(self, name):
        # Check if function exists
        return name in self.functions

    def find_function(self, name):
        # Retrieve function info
        return self.functions.get(name)


symbol_table = SymbolTable(10)
def add_symbol(name, type_val, size, dimension, line_of_code, address):
    return symbol_table.add_symbol(name, type_val, size, dimension, line_of_code, address)

def find_symbol(name):
    return symbol_table.find_symbol(name)

def remove_symbol(name):
    return symbol_table.remove_symbol(name)

def display_table():
    symbol_table.display_table()

def update_symbol(name, new_type=None, new_size=None, new_dimension=None,
           new_line_of_code=None, new_address=None):
    return symbol_table.update_symbol(name, new_type, new_size, new_dimension,
                              new_line_of_code, new_address)
