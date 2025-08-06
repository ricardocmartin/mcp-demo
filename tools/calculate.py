from .base_tool import BaseTool
from typing import Dict, Any
import json
import math
from datetime import datetime

class CalculateTool(BaseTool):
    """
    Ferramenta para realizar cálculos matemáticos.
    """
    
    @property
    def name(self) -> str:
        return "calculate"
    
    @property
    def description(self) -> str:
        return "Realiza cálculos matemáticos a partir de expressões"
    
    @property
    def input_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Expressão matemática para calcular (ex: '2 + 2', 'sqrt(16)')"
                }
            },
            "required": ["expression"]
        }
    
    def execute(self, arguments: Dict[str, Any]) -> str:
        """
        Executa o cálculo da expressão matemática.
        """
        if not self.validate_arguments(arguments):
            return json.dumps({
                "error": "Argumentos inválidos. É necessário fornecer o parâmetro 'expression'."
            })
        
        expression = arguments.get("expression", "")
        
        try:
            # Define funções matemáticas seguras
            safe_dict = {
                "abs": abs, "round": round, "min": min, "max": max,
                "pow": pow, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
                "tan": math.tan, "log": math.log, "log10": math.log10,
                "exp": math.exp, "pi": math.pi, "e": math.e, "ceil": math.ceil,
                "floor": math.floor
            }
            
            # Avalia a expressão de forma segura
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            
            return json.dumps({
                "expression": expression,
                "result": result,
                "timestamp": datetime.now().isoformat()
            }, indent=2)
            
        except Exception as e:
            return json.dumps({
                "error": f"Erro ao calcular '{expression}': {str(e)}",
                "expression": expression,
                "timestamp": datetime.now().isoformat()
            }, indent=2)

# Instância global da ferramenta para ser descoberta automaticamente
tool_instance = CalculateTool()
